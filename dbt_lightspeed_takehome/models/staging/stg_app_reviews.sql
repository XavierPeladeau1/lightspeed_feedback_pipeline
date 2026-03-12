select
    cast(merchant_id as int) as merchant_id, -- Ensure merchant_id is an integer for consistent joins
    cast(rating as int) as rating, -- Ensure rating is an integer
    review_text,
    date,
    platform
from {{ ref('src_app_reviews')}}
-- Drop unauthenticated reviews since we can't link them to merchants :
where merchant_id is not null