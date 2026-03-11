{{ config(materialized='table') }}

with unioned as (
    select 
        app_reviews.*,
        "App Review" as feedback_source
    from {{ ref('stg_app_reviews')}} as app_reviews
    union all
    select
        support_tickets.*,
        "Support Ticket" as feedback_source
    from {{ ref('stg_support_tickets')}} as support_tickets
)


select * from unioned
left join {{ ref('stg_merchants')}} using (merchant_id)


