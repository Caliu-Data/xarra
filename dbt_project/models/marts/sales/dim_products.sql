{{
  config(
    materialized='table'
  )
}}

with products as (
    select * from {{ ref('stg_sap_b1__products') }}
)

select
    product_code,
    product_name,
    foreign_name,
    product_group,
    is_purchased,
    is_sold,
    is_inventory,
    on_hand_quantity,
    is_active,
    created_at,
    updated_at
from products
where is_active = 'Y'
  and is_sold = 'Y'  -- Only products that can be sold
