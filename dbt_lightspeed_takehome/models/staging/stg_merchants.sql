select
    cast(replace(merchant_id, 'M-', '') as int) as merchant_id, -- Normalize merchant_id by removing 'M-' prefix
    business_type,
    subscription_tier,
    monthly_recurring_revenue,
    tenure_years
from {{ ref('src_merchants')}}
