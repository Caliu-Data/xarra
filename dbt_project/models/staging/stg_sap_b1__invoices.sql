{{
  config(
    materialized='view'
  )
}}

-- SAP B1 OINV (Sales Invoices)
select
    DocEntry as invoice_id,
    DocNum as invoice_number,
    CardCode as customer_code,
    DocDate as invoice_date,
    DocDueDate as due_date,
    TaxDate as tax_date,
    DocTotal as invoice_total,
    DocCur as currency_code,
    DocRate as exchange_rate,
    Comments as comments,
    Cancelled as is_cancelled,
    DocStatus as status,
    CreateDate as created_at,
    UpdateDate as updated_at,
    CASE
        WHEN DocCur != '{{ var("base_currency") }}'
        THEN DocTotal * DocRate
        ELSE DocTotal
    END as invoice_total_base_currency
from {{ source('sap_b1', 'OINV') }}
