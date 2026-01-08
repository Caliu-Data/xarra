{{
  config(
    materialized='table'
  )
}}

with invoice_lines as (
    select * from {{ ref('stg_sap_b1__invoice_lines') }}
),

invoices as (
    select * from {{ ref('fct_invoices') }}
),

products as (
    select * from {{ ref('dim_products') }}
)

select
    lines.invoice_id,
    lines.line_number,
    inv.invoice_number,
    inv.customer_code,
    inv.customer_name,
    inv.invoice_date,
    lines.product_code,
    prod.product_name,
    prod.product_group,
    lines.product_description,
    lines.quantity,
    lines.unit_price,
    lines.line_total,
    lines.line_total_base_currency,
    lines.currency_code,
    lines.exchange_rate,
    lines.tax_code,
    lines.tax_amount,
    lines.warehouse_code,
    inv.invoice_year,
    inv.invoice_quarter,
    inv.invoice_month,
    -- Business logic
    CASE
        WHEN inv.is_cancelled = 'Y' THEN 0
        ELSE lines.line_total_base_currency
    END as revenue_amount
from invoice_lines lines
inner join invoices inv
    on lines.invoice_id = inv.invoice_id
left join products prod
    on lines.product_code = prod.product_code
where inv.status in ('O', 'C')  -- Open or Closed
