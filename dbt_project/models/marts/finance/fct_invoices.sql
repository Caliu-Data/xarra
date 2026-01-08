{{
  config(
    materialized='table'
  )
}}

with invoices as (
    select * from {{ ref('stg_sap_b1__invoices') }}
),

customers as (
    select * from {{ ref('stg_sap_b1__customers') }}
)

select
    inv.invoice_id,
    inv.invoice_number,
    inv.customer_code,
    cust.customer_name,
    cust.country,
    cust.customer_group,
    inv.invoice_date,
    inv.due_date,
    inv.tax_date,
    inv.invoice_total,
    inv.invoice_total_base_currency,
    inv.currency_code,
    inv.exchange_rate,
    inv.status,
    inv.is_cancelled,
    inv.created_at,
    inv.updated_at,
    -- Derived fields
    EXTRACT(YEAR FROM inv.invoice_date) as invoice_year,
    EXTRACT(QUARTER FROM inv.invoice_date) as invoice_quarter,
    EXTRACT(MONTH FROM inv.invoice_date) as invoice_month,
    DATE_TRUNC('month', inv.invoice_date) as invoice_month_start,
    -- Business logic
    CASE
        WHEN inv.is_cancelled = 'Y' THEN 0
        ELSE inv.invoice_total_base_currency
    END as revenue_amount
from invoices inv
left join customers cust
    on inv.customer_code = cust.customer_code
where inv.status in ('O', 'C')  -- Open or Closed
