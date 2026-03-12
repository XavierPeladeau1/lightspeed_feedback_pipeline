import streamlit as st
from google.cloud import bigquery
from google import genai
import pandas as pd
import re
import json
import datetime

st.set_page_config(layout="wide")

# Initialize API clients (Ensure your GCP credentials and API key are in Streamlit secrets)
genai_client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
@st.cache_resource
def get_bq_client():
    return bigquery.Client(project=st.secrets["GCP_PROJECT"])

bq_client = get_bq_client()

st.title("Merchant Feedback Intelligence 🧠")

# --- Filters ---
filter_col1, filter_col2 = st.columns(2)

with filter_col1:
    date_range = st.date_input(
        "Filter by date range",
        value=(pd.Timestamp("2025-09-01"), pd.Timestamp("2025-12-31")),
        min_value=pd.Timestamp("2025-01-01"),
        max_value=pd.Timestamp.today(),
    )

def load_dashboard_data(_client):
    
    return _client.query(
        f"SELECT * FROM `{st.secrets['GCP_PROJECT']}.lightspeed_takehome.fct_unified_customer_feedback_enriched`"
    ).to_dataframe()

df_raw = load_dashboard_data(bq_client)
df_raw["created_date"] = pd.to_datetime(df_raw["created_date"])

merchant_df = (
    df_raw[["merchant_id", "monthly_recurring_revenue", "subscription_tier"]]
    .drop_duplicates(subset="merchant_id")
    .sort_values("monthly_recurring_revenue", ascending=False)
)
merchant_labels = ["All"] + [
    f"Merchant #{row.merchant_id} (MRR: ${row.monthly_recurring_revenue:,.0f}k) (Subscription tier: {row.subscription_tier})"
    for _, row in merchant_df.iterrows()
]
merchant_id_map = {label: row.merchant_id for label, (_, row) in zip(merchant_labels[1:], merchant_df.iterrows())}

with filter_col2:
    selected_merchant_label = st.selectbox("Filter by Merchant", options=merchant_labels)

# Sidebar navigation
with st.sidebar:
    page = st.radio("Navigation", ["📊 Executive Dashboard", "💬 Text-to-SQL"])

if page == "📊 Executive Dashboard":
    st.header("Executive Dashboard")

    df_dashboard = df_raw.copy()

    # Apply date filter and compute previous period for % change
    df_prev = pd.DataFrame(columns=df_raw.columns)
    if len(date_range) == 2:
        start_date, end_date = date_range
        df_dashboard = df_dashboard[
            (df_dashboard["created_date"].dt.date >= start_date)
            & (df_dashboard["created_date"].dt.date <= end_date)
        ]
        period_days = (end_date - start_date).days
        if period_days > 0:
            prev_start = start_date - pd.Timedelta(days=period_days)
            prev_end = start_date - pd.Timedelta(days=1)
            df_prev = df_raw[
                (df_raw["created_date"].dt.date >= prev_start)
                & (df_raw["created_date"].dt.date <= prev_end)
            ]

    # Apply merchant filter
    if selected_merchant_label != "All":
        selected_merchant_id = merchant_id_map[selected_merchant_label]
        df_dashboard = df_dashboard[df_dashboard["merchant_id"] == selected_merchant_id]
        df_prev = df_prev[df_prev["merchant_id"] == selected_merchant_id]

    # ── Section 1: Global Counts (2×2) ──────────────────────────────
    st.subheader("Global Counts")

    def _count(df, sentiment, source_type):
        return int(
            ((df["sentiment"] == sentiment) & (df["source_type"] == source_type)).sum()
        )

    def _delta(cur, prev):
        if prev == 0:
            return None
        return f"{((cur - prev) / prev) * 100:+.1f}%"

    pos_reviews = _count(df_dashboard, "Positive", "App Review")
    neg_reviews = _count(df_dashboard, "Negative", "App Review")
    pos_tickets = _count(df_dashboard, "Positive", "Support Ticket")
    neg_tickets = _count(df_dashboard, "Negative", "Support Ticket")

    prev_pos_reviews = _count(df_prev, "Positive", "App Review")
    prev_neg_reviews = _count(df_prev, "Negative", "App Review")
    prev_pos_tickets = _count(df_prev, "Positive", "Support Ticket")
    prev_neg_tickets = _count(df_prev, "Negative", "Support Ticket")

    r1c1, r1c2 = st.columns(2)
    r2c1, r2c2 = st.columns(2)

    r1c1.metric(
        "✅ Positive App Reviews", pos_reviews,
        delta=_delta(pos_reviews, prev_pos_reviews),
    )
    r1c2.metric(
        "❌ Negative App Reviews", neg_reviews,
        delta=_delta(neg_reviews, prev_neg_reviews),
        delta_color="inverse",
    )
    r2c1.metric(
        "✅ Positive Support Tickets", pos_tickets,
        delta=_delta(pos_tickets, prev_pos_tickets),
    )
    r2c2.metric(
        "❌ Negative Support Tickets", neg_tickets,
        delta=_delta(neg_tickets, prev_neg_tickets),
        delta_color="inverse",
    )

    st.divider()

    # ── Section 1b: Charts ──────────────────────────────────────────
    st.subheader("Visual Breakdown")

    if not df_dashboard.empty:
        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            # Sentiment distribution by source type
            sentiment_counts = (
                df_dashboard.groupby(["source_type", "sentiment"])
                .size()
                .reset_index(name="count")
            )
            st.markdown("**Sentiment by Source Type**")
            st.bar_chart(
                sentiment_counts.pivot(index="source_type", columns="sentiment", values="count").fillna(0),
            )

        with chart_col2:
            # Product area breakdown by sentiment
            product_sentiment = (
                df_dashboard.groupby(["product_area", "sentiment"])
                .size()
                .reset_index(name="count")
            )
            st.markdown("**Feedback by Product Area**")
            st.bar_chart(
                product_sentiment.pivot(index="product_area", columns="sentiment", values="count").fillna(0),
            )

        # Feedback volume over time
        volume_over_time = (
            df_dashboard.set_index("created_date")
            .resample("W")["feedback_text"]
            .count()
            .rename("volume")
        )
        st.markdown("**Feedback Volume Over Time (weekly)**")
        st.line_chart(volume_over_time)
    else:
        st.info("No data available for charts.")

    st.divider()

    # ── Section 2: Breakdown by Feedback Type ───────────────────────
    st.subheader("Breakdown by Feedback Type")

    if not df_dashboard.empty:
        feedback_type_counts = df_dashboard["feedback_type"].value_counts().to_dict()

        # LLM-based trend extraction per feedback type
        themes_by_type = {}
        for ftype in df_dashboard["feedback_type"].dropna().unique():
            themes = (
                df_dashboard[df_dashboard["feedback_type"] == ftype]["core_theme"]
                .dropna()
                .tolist()
            )
            if themes:
                themes_by_type[ftype] = themes

        @st.cache_data(show_spinner="Extracting major trends…")
        def extract_trends(themes_json: str) -> dict:
            themes_dict = json.loads(themes_json)
            results = {}
            for ftype, themes in themes_dict.items():
                prompt = (
                    "You are analyzing customer feedback themes for a SaaS company (Lightspeed). "
                    f"Below are the core themes extracted from '{ftype.replace('_', ' ')}' feedback entries:\n\n"
                    + "\n".join(f"- {t}" for t in themes)
                    + "\n\nIdentify the 3-5 major trends from these themes. "
                    "For each trend, give a concise one-sentence description, and an estimate of the percentage of entries that are related to the trend. "
                    "Return a numbered list only."
                )
                response = genai_client.models.generate_content(
                    model="gemini-2.5-flash-lite", contents=prompt
                )
                results[ftype] = response.text.strip()
            return results

        if themes_by_type:
            trends = extract_trends(json.dumps(themes_by_type, sort_keys=True))
            for ftype, trend_text in trends.items():
                count = feedback_type_counts.get(ftype, 0)
                st.markdown(f"**{ftype.replace('_', ' ')} — {count} entries**")
                st.markdown(trend_text)
    else:
        st.info("No feedback data for the selected filters.")

    st.divider()

    # ── Section 3: Churn Risks ──────────────────────────────────────
    st.subheader("⚠️ Churn Risks")
    df_churn = df_dashboard[df_dashboard["feedback_type"] == "Churn_Risk"]
    if df_churn.empty:
        st.success("No churn risks identified for the selected filters.")
    else:
        high_urgency = df_churn[df_churn["urgency_score"] >= 4]
        churn_merchants = (
            df_churn[["merchant_id", "subscription_tier", "monthly_recurring_revenue"]]
            .drop_duplicates(subset="merchant_id")
            .sort_values("monthly_recurring_revenue", ascending=False)
        )
        for _, merchant in churn_merchants.iterrows():
            mid = merchant["merchant_id"]
            mrr = merchant["monthly_recurring_revenue"]
            tier = merchant["subscription_tier"]
            m_entries = high_urgency[high_urgency["merchant_id"] == mid]
            hi_reviews = int((m_entries["source_type"] == "App Review").sum())
            hi_tickets = int((m_entries["source_type"] == "Support Ticket").sum())

            with st.expander(
                f"Merchant {mid}  ·  {tier}  ·  MRR: ${mrr:,.0f}  ·  "
                f"🔴 {hi_tickets} high-priority tickets  ·  🔴 {hi_reviews} high-priority reviews"
            ):
                merchant_churn = df_churn[df_churn["merchant_id"] == mid]
                for _, row in merchant_churn.iterrows():
                    created_date = datetime.date.strftime(row['created_date'], '%Y-%m-%d')
                    st.markdown(
                        f"- **[{row['source_type']}]** (urgency {row['urgency_score']}) "
                        f"_{row['core_theme']}_ — {created_date} - {row['feedback_text']}"
                    )

    # ── Section 4: Required Human Review ────────────────────────────
    st.subheader("Required Human Review")
    st.markdown("##### Entries processed with low confidence")
    df_human_review = df_dashboard[df_dashboard["requires_human_review"] == True]
    if df_human_review.empty:
        st.info("No items currently flagged for human review.")
    else:
        st.dataframe(
            df_human_review[
                ["merchant_id", "source_type", "created_date", "feedback_text",
                 "core_theme", "product_area", "feedback_type", "sentiment",
                 "urgency_score", "confidence_score"]
            ],
            use_container_width=True,
        )

    st.divider()


if page == "💬 Text-to-SQL":
    # Mocking the client initialization for the sake of the template

    # 2. Define the Schema Context for the LLM
    # The LLM needs to know your table structure to write valid SQL
    TABLE_ID = f"{st.secrets['GCP_PROJECT']}.lightspeed_takehome.fct_unified_customer_feedback_enriched"
    SCHEMA_CONTEXT = f"""
    You are an expert Data Analyst at Lightspeed. Write BigQuery Standard SQL to answer the user's question.
    You are querying a single table named `{TABLE_ID}`.
    Here is the schema:
    - merchant_id (STRING): Unique identifier for the merchant
    - source_type (STRING): Either 'App Review' or 'Support Ticket'
    - created_date (DATE): When the feedback was submitted
    - feedback_text (STRING): The raw text of the review or ticket
    - business_type (STRING): e.g., 'Apparel', 'Restaurant'
    - subscription_tier (STRING): 'Basic', 'Pro', or 'Enterprise'
    - monthly_recurring_revenue (FLOAT64): The MRR of the merchant
    - core_theme (STRING): AI-extracted summary of the issue
    - product_area (STRING): e.g., 'POS', 'eCom', 'Payments'
    - feedback_type (STRING): e.g., 'Bug_Report', 'Churn_Risk'
    - sentiment (STRING): 'Positive', 'Neutral', 'Negative'
    - urgency_score (INT64): 1 to 5 (5 is highest urgency)
    - confidence_score (FLOAT64): AI confidence in extraction (0.0 to 1.0)
    - requires_human_review (BOOLEAN): TRUE if confidence is < 0.8

    RULES:
    1. ONLY return the SQL query. Do not include markdown formatting like ```sql.
    2. ONLY write SELECT statements. Do not modify data.
    3. Always use safe aliases and CAST where appropriate.
    """

    # 3. Initialize Chat History
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display previous chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "dataframe" in message:
                st.dataframe(message["dataframe"])

    # 4. Handle User Input
    if prompt := st.chat_input("Ask a question (e.g., 'Which product area has the highest average urgency for Enterprise tier?')"):
        
        # Show user message
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Translating question to SQL..."):
                
                try:
                    # Call the LLM to generate SQL
                    llm_prompt = f"{SCHEMA_CONTEXT}\n\nUser Question: {prompt}"
                    response = genai_client.models.generate_content(
                        model='gemini-2.5-flash-lite',
                        contents=llm_prompt
                    )
                    
                    # Clean the LLM output to ensure it's raw SQL
                    raw_sql = response.text.strip()
                    clean_sql = re.sub(r"```sql|```", "", raw_sql).strip()
                    
                    st.code(clean_sql, language="sql")
                    
                except Exception as e:
                    st.error(f"Failed to generate SQL: {e}")
                    st.stop()
                    
            with st.spinner("Executing query in BigQuery..."):
                try:
                    # Execute the query and load into a Pandas DataFrame
                    df = bq_client.query(clean_sql).to_dataframe()
                    
                    if df.empty:
                        st.info("The query executed successfully, but returned no results.")
                        st.session_state.messages.append({"role": "assistant", "content": "No results found."})
                    else:
                        st.dataframe(df)
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": f"Here are the results for: *{prompt}*", 
                            "dataframe": df
                        })
                        
                except Exception as e:
                    st.error(f"Failed to execute query: {e}")