{{
  config(
    materialized='view'
  )
}}

-- SAP B1 OITM (Item Master Data)
select
    ItemCode as product_code,
    ItemName as product_name,
    FrgnName as foreign_name,
    ItmsGrpCod as product_group,
    PrchseItem as is_purchased,
    SellItem as is_sold,
    InvntItem as is_inventory,
    OnHand as on_hand_quantity,
    validFor as is_active,
    CreateDate as created_at,
    UpdateDate as updated_at
from {{ source('sap_b1', 'OITM') }}
