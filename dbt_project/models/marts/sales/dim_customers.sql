{{
  config(
    materialized='table'
  )
}}

with customers as (
    select * from {{ ref('stg_sap_b1__customers') }}
)

select
    customer_code,
    customer_name,
    card_type,
    customer_group,
    currency_code,
    country,
    city,
    postal_code,
    phone,
    email,
    company_type,
    is_active,
    created_at,
    updated_at,
    -- Derived fields
    CASE
        WHEN customer_group IN (100, 101, 102) THEN 'Enterprise'
        WHEN customer_group IN (200, 201) THEN 'SMB'
        ELSE 'Other'
    END as customer_segment
from customers
where is_active = 'Y'
