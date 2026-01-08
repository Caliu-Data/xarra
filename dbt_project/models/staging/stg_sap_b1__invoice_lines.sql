{{
  config(
    materialized='view'
  )
}}

-- SAP B1 INV1 (Invoice Line Items)
select
    DocEntry as invoice_id,
    LineNum as line_number,
    ItemCode as product_code,
    Dscription as product_description,
    Quantity as quantity,
    Price as unit_price,
    LineTotal as line_total,
    Currency as currency_code,
    Rate as exchange_rate,
    TaxCode as tax_code,
    VatSum as tax_amount,
    WhsCode as warehouse_code,
    CASE
        WHEN Currency != '{{ var("base_currency") }}'
        THEN LineTotal * Rate
        ELSE LineTotal
    END as line_total_base_currency
from {{ source('sap_b1', 'INV1') }}
