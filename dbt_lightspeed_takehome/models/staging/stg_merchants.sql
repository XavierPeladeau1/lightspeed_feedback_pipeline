{{ config(materialized='table') }}

select
    merchant_id,
    business_type,
    subscription_tier,
    monthly_recurring_revenue,
    tenure_years
from {{ ref('raw_merchants')}}
