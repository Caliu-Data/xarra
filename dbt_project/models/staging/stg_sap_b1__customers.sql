{{
  config(
    materialized='view'
  )
}}

-- SAP B1 OCRD (Business Partners / Customers)
select
    CardCode as customer_code,
    CardName as customer_name,
    CardType as card_type,
    GroupCode as customer_group,
    Currency as currency_code,
    Country as country,
    MailCity as city,
    MailZipCode as postal_code,
    Phone1 as phone,
    EmailAddress as email,
    CmpPrivate as company_type,
    ValidFor as is_active,
    CreateDate as created_at,
    UpdateDate as updated_at
from {{ source('sap_b1', 'OCRD') }}
where CardType = 'C'  -- Customers only
