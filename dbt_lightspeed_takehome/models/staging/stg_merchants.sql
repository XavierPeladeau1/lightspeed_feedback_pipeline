{{ config(materialized='table') }}

select
    replace(merchant_id, 'M-', '') as merchant_id, -- Normalize merchant_id by removing 'M-' prefix
    business_type,
    subscription_tier,
    monthly_recurring_revenue,
    tenure_years
from {{ ref('raw_merchants')}}
