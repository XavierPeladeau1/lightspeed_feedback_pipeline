
/*
    Welcome to your first dbt model!
    Did you know that you can also configure models directly within SQL files?
    This will override configurations stated in dbt_project.yml

    Try changing "table" to "view" below
*/

{{ config(materialized='table') }}

select
    merchant_id,
    rating,
    review_text,
    date,
    platform
from {{ ref('raw_app_reviews')}}
-- Drop unauthenticated reviews since we can't link them to merchants :
where merchant_id is not null