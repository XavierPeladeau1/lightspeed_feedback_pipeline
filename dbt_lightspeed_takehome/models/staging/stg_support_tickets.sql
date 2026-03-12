-- Standardize field names and data types across sources in the staging layer.
select
    cast(merchantId as int) as merchant_id, -- Ensure merchant_id is an integer for consistent joins
    ticketId as ticket_id,
    category,
    description,
    resolution,
    date(createdAt) as created_date
from {{ ref('src_support_tickets')}}