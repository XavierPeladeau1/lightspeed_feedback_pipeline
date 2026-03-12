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
)


select * from joined_merchants