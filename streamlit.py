import streamlit as st
from google.cloud import bigquery
from google import genai
import pandas as pd
import re

st.set_page_config(layout="wide")

# Initialize API clients (Ensure your GCP credentials and API key are in Streamlit secrets)
genai_client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
bq_client = bigquery.Client(project=st.secrets["GCP_PROJECT"])
@st.cache_resource
def get_bq_client():
    return bigquery.Client()

bq_client = get_bq_client()

st.title("Merchant Feedback Intelligence 🧠")

# --- Filters ---
filter_col1, filter_col2 = st.columns(2)

with filter_col1:
    date_range = st.date_input(
        "Filter by date range",
        value=(pd.Timestamp("2024-01-01"), pd.Timestamp.today()),
        min_value=pd.Timestamp("2020-01-01"),
        max_value=pd.Timestamp.today(),
    )

@st.cache_data
def load_dashboard_data(_client):
    return _client.query(
        "SELECT * FROM `lightspeed-takehome.lightspeed_takehome.fct_unified_customer_feedback_enriched`"
    ).to_dataframe()

df_raw = load_dashboard_data(bq_client)
df_raw["created_date"] = pd.to_datetime(df_raw["created_date"])

merchant_df = (
    df_raw[["merchant_id", "monthly_recurring_revenue"]]
    .drop_duplicates(subset="merchant_id")
    .sort_values("monthly_recurring_revenue", ascending=False)
)
merchant_labels = ["All"] + [
    f"{row.merchant_id} (MRR: ${row.monthly_recurring_revenue:,.0f})"
    for _, row in merchant_df.iterrows()
]
merchant_id_map = {label: row.merchant_id for label, (_, row) in zip(merchant_labels[1:], merchant_df.iterrows())}

with filter_col2:
    selected_merchant_label = st.selectbox("Filter by Merchant", options=merchant_labels)

# Create two tabs
tab1, tab2 = st.tabs(["📊 Executive Dashboard", "💬 Ask the AI"])

with tab1:
    st.header("High-Level Insights")

    df_dashboard = df_raw.copy()

    # Apply date filter
    if len(date_range) == 2:
        start_date, end_date = date_range
        df_dashboard = df_dashboard[
            (df_dashboard["created_date"].dt.date >= start_date) &
            (df_dashboard["created_date"].dt.date <= end_date)
        ]

    # Apply merchant filter
    if selected_merchant_label != "All":
        selected_merchant_id = merchant_id_map[selected_merchant_label]
        df_dashboard = df_dashboard[df_dashboard["merchant_id"] == selected_merchant_id]
    
    # 1. KPI Scorecards using st.columns
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Feedback Items", df_dashboard.shape[0]) # Replace with dynamic df counts
    col2.metric("Avg Urgency Score", round(df_dashboard["urgency_score"].mean(), 2))
    revenue_at_risk = df_dashboard[df_dashboard["feedback_type"] == 'Churn_Risk']["monthly_recurring_revenue"].sum()
    col3.metric("Revenue at Risk", revenue_at_risk) 
    

    # 2. Charts
    st.subheader("Feedback by Product Area")
    st.bar_chart(df_dashboard['product_area'].value_counts())
    
    st.subheader("High Urgency / High MRR Customers")
    # Display a filtered dataframe showing only the most critical issues
    st.dataframe(df_dashboard[(df_dashboard.urgency_score == 5) & (df_dashboard.subscription_tier == 'Enterprise')])


with tab2:
    # Mocking the client initialization for the sake of the template

    # 2. Define the Schema Context for the LLM
    # The LLM needs to know your table structure to write valid SQL
    TABLE_ID = f"{st.secrets["GCP_PROJECT"]}.lightspeed_takehome.fct_unified_customer_feedback"
    SCHEMA_CONTEXT = f"""
    You are an expert Data Analyst at Lightspeed. Write BigQuery Standard SQL to answer the user's question.
    You are querying a single table named `{TABLE_ID}`.
    Here is the schema:
    - merchant_id (STRING): Unique identifier for the merchant
    - source_type (STRING): Either 'App Review' or 'Support Ticket'
    - created_at (TIMESTAMP): When the feedback was submitted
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