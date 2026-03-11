{{ config(materialized='table') }}

with source as (
    select
        merchant_id,
        ticket_id,
        category,
        description,
        resolution,
        created_at
    from {{ ref('raw_support_tickets')}}
)


select 
* except (created_at),
date(created_at) as created_date -- convert datetime to date
from source 
