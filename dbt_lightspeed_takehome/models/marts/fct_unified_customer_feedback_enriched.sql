WITH unioned_feedback AS (
    -- 1. Standardize and combine the two feedback streams
    SELECT 
        merchant_id,
        CONCAT('Review - ', platform) AS source_detail,
        'App Review' AS source_type,
        date AS created_date,
        review_text AS feedback_text
    FROM {{ ref('stg_app_reviews') }}
    WHERE review_text IS NOT NULL

    UNION ALL

    SELECT 
        merchant_id,
        CONCAT('Ticket - ', category) AS source_detail,
        'Support Ticket' AS source_type,
        created_date,
        description AS feedback_text
    FROM {{ ref('stg_support_tickets') }}
    WHERE description IS NOT NULL
),

joined_merchants AS (
    -- 2. Attach the MRR and tier data for business prioritization
    SELECT 
        f.merchant_id,
        f.source_detail,
        f.source_type,
        f.created_date,
        f.feedback_text,
        m.business_type,
        m.subscription_tier,
        m.monthly_recurring_revenue,
        m.tenure_years
    FROM unioned_feedback f
    LEFT JOIN {{ ref('stg_merchants') }} m 
        ON f.merchant_id = m.merchant_id
),

prompt_prep AS (
    -- 3. Dynamically inject the text into your strict prompt
    SELECT 
        *,
        CONCAT(
            'You are an expert technical product manager at Lightspeed. Your task is to analyze feedback from our merchants.\n',
            'You must return ONLY a valid JSON object with no markdown formatting. Use the exact keys specified below:\n',
            '1. "core_theme": A concise, 3-to-5 word summary of the specific issue.\n',
            '2. "product_area": Must be exactly one of: [POS, eCom, Payments, Hardware, Account_Admin, General_Support].\n',
            '3. "feedback_type": Must be exactly one of: [Bug_Report, Feature_Request, General_Praise, Churn_Risk, User_Error].\n',
            '4. "sentiment": Must be exactly one of: [Positive, Neutral, Negative].\n',
            '5. "urgency_score": An integer from 1 to 5.\n',
            '6. "confidence_score": A float from 0.0 to 1.0 indicating how confident you are in this extraction.\n\n',
            'Feedback Text to Analyze: "', feedback_text, '"'
        ) AS prompt
    FROM joined_merchants
),

llm_processing AS (
    -- 4. Execute the LLM call using BigQuery ML
    -- Note: This requires a remote model created in your BQ environment
    SELECT *
    FROM ML.GENERATE_TEXT(
        MODEL `lightspeed_takehome.gemini_model`,
        (SELECT * FROM prompt_prep),
        STRUCT(
            0.0 AS temperature, -- Strict determinism to prevent hallucinations
            800 AS max_output_tokens,
            TRUE AS flatten_json_output
        )
    )
),

sanitized AS (
    -- 5. Strip markdown code fences (```json ... ```) if the LLM wrapped its output
    SELECT 
        * EXCEPT(ml_generate_text_llm_result),
        REGEXP_REPLACE(ml_generate_text_llm_result, r'```(?:json)?\s*|\s*```', '') AS ml_generate_text_llm_result
    FROM llm_processing
),

final AS (
    -- 6. Parse the JSON response into distinct columns and handle hallucinations
    SELECT 
        merchant_id,
        source_type,
        source_detail,
        created_date,
        feedback_text,
        business_type,
        subscription_tier,
        monthly_recurring_revenue,
        -- Safely extract the structured data from the LLM output string
        JSON_VALUE(ml_generate_text_llm_result, '$.core_theme') AS core_theme,
        JSON_VALUE(ml_generate_text_llm_result, '$.product_area') AS product_area,
        JSON_VALUE(ml_generate_text_llm_result, '$.feedback_type') AS feedback_type,
        JSON_VALUE(ml_generate_text_llm_result, '$.sentiment') AS sentiment,
        CAST(JSON_VALUE(ml_generate_text_llm_result, '$.urgency_score') AS INT64) AS urgency_score,
        CAST(JSON_VALUE(ml_generate_text_llm_result, '$.confidence_score') AS FLOAT64) AS confidence_score,
        -- Flag low-confidence outputs for human review (handles the hallucination requirement)
        CASE 
            WHEN CAST(JSON_VALUE(ml_generate_text_llm_result, '$.confidence_score') AS FLOAT64) < 0.8 THEN TRUE
            WHEN CAST(JSON_VALUE(ml_generate_text_llm_result, '$.urgency_score') AS INT64) >= 4 THEN TRUE -- Automatically flag high-urgency items for review
            ELSE FALSE 
        END AS requires_human_review
    FROM sanitized
)

select * from final
