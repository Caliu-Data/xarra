# SAP Business One Tables Reference

This document provides a comprehensive reference for SAP B1 tables mapped in this semantic layer.

## Core Tables

### Customer & Vendor Master Data

#### OCRD - Business Partners
**Purpose**: Master data for customers and vendors

| Field | Type | Description | Business Term |
|-------|------|-------------|---------------|
| CardCode | varchar(15) | Unique business partner code | Customer ID |
| CardName | varchar(100) | Business partner name | Customer Name |
| CardType | varchar(1) | C=Customer, S=Supplier, L=Lead | Partner Type |
| GroupCode | integer | Customer/vendor group | Customer Segment |
| Currency | varchar(3) | Default currency | Currency |
| Country | varchar(3) | Country code | Country |
| Phone1 | varchar(20) | Primary phone | Phone |
| EmailAddress | varchar(100) | Email address | Email |
| ValidFor | varchar(1) | Active flag (Y/N) | Is Active |

**Use Cases**:
- Customer segmentation analysis
- Contact information lookup
- Geography-based reporting

---

### Sales Documents

#### OINV - Sales Invoice Header
**Purpose**: Header information for sales invoices

| Field | Type | Description | Business Term |
|-------|------|-------------|---------------|
| DocEntry | integer | Internal document ID | Invoice ID |
| DocNum | integer | User-facing document number | Invoice Number |
| CardCode | varchar(15) | Customer code | Customer ID |
| DocDate | date | Invoice posting date | Invoice Date |
| DocDueDate | date | Payment due date | Due Date |
| DocTotal | decimal(19,6) | Total invoice amount | Invoice Amount |
| DocCur | varchar(3) | Transaction currency | Currency |
| DocRate | decimal(19,6) | Exchange rate | Exchange Rate |
| DocStatus | varchar(1) | O=Open, C=Closed | Status |
| Cancelled | varchar(1) | Cancellation flag (Y/N) | Is Cancelled |

**Use Cases**:
- Revenue reporting
- Accounts receivable aging
- Customer payment analysis

**Business Rules**:
- Cancelled invoices (Cancelled='Y') should be excluded from revenue calculations
- Use DocRate to convert to base currency
- DocStatus='C' indicates fully paid invoices

---

#### INV1 - Sales Invoice Lines
**Purpose**: Line items for sales invoices

| Field | Type | Description | Business Term |
|-------|------|-------------|---------------|
| DocEntry | integer | Invoice ID (FK to OINV) | Invoice ID |
| LineNum | integer | Line number | Line Number |
| ItemCode | varchar(20) | Product code | Product ID |
| Dscription | varchar(200) | Product description | Description |
| Quantity | decimal(19,6) | Quantity sold | Quantity |
| Price | decimal(19,6) | Unit price | Unit Price |
| LineTotal | decimal(19,6) | Line total amount | Line Amount |
| Currency | varchar(3) | Transaction currency | Currency |
| TaxCode | varchar(10) | Tax code | Tax Code |
| VatSum | decimal(19,6) | Tax amount | Tax Amount |
| WhsCode | varchar(10) | Warehouse code | Warehouse |

**Use Cases**:
- Product sales analysis
- Price optimization
- Warehouse performance

**Relationships**:
- INV1.DocEntry → OINV.DocEntry (many-to-one)
- INV1.ItemCode → OITM.ItemCode (many-to-one)

---

#### ORDR - Sales Order Header
**Purpose**: Header information for sales orders

| Field | Type | Description | Business Term |
|-------|------|-------------|---------------|
| DocEntry | integer | Internal document ID | Order ID |
| DocNum | integer | User-facing document number | Order Number |
| CardCode | varchar(15) | Customer code | Customer ID |
| DocDate | date | Order date | Order Date |
| DocDueDate | date | Delivery due date | Due Date |
| DocTotal | decimal(19,6) | Total order amount | Order Amount |
| DocStatus | varchar(1) | O=Open, C=Closed | Status |

**Use Cases**:
- Order backlog analysis
- Sales pipeline reporting
- Delivery performance

---

#### RDR1 - Sales Order Lines
**Purpose**: Line items for sales orders

| Field | Type | Description | Business Term |
|-------|------|-------------|---------------|
| DocEntry | integer | Order ID (FK to ORDR) | Order ID |
| LineNum | integer | Line number | Line Number |
| ItemCode | varchar(20) | Product code | Product ID |
| Quantity | decimal(19,6) | Quantity ordered | Quantity |
| Price | decimal(19,6) | Unit price | Unit Price |
| LineTotal | decimal(19,6) | Line total amount | Line Amount |
| LineStatus | varchar(1) | O=Open, C=Closed | Line Status |

**Use Cases**:
- Order fulfillment tracking
- Product demand forecasting
- Pricing analysis

---

### Product Master Data

#### OITM - Item Master Data
**Purpose**: Master data for products/items

| Field | Type | Description | Business Term |
|-------|------|-------------|---------------|
| ItemCode | varchar(20) | Unique item code | Product ID |
| ItemName | varchar(100) | Item name | Product Name |
| FrgnName | varchar(100) | Foreign language name | Foreign Name |
| ItmsGrpCod | integer | Item group code | Product Group |
| PrchseItem | varchar(1) | Purchase item flag | Is Purchased |
| SellItem | varchar(1) | Sales item flag | Is Sold |
| InvntItem | varchar(1) | Inventory item flag | Is Inventory |
| OnHand | decimal(19,6) | On-hand quantity | On Hand Quantity |
| validFor | varchar(1) | Active flag (Y/N) | Is Active |

**Use Cases**:
- Product catalog management
- Inventory analysis
- Product lifecycle management

---

## Additional Tables

### OQUT - Sales Quotations
Header information for sales quotations (not yet implemented)

### ODLN - Deliveries
Delivery notes for shipped goods (not yet implemented)

### ORCT - Incoming Payments
Customer payment receipts (not yet implemented)

### OCPR - Contact Persons
Contact information for business partners (not yet implemented)

---

## Table Relationships

```
OCRD (Customers)
  ├─→ OINV (Invoices)
  │    └─→ INV1 (Invoice Lines)
  │         └─→ OITM (Products)
  │
  └─→ ORDR (Orders)
       └─→ RDR1 (Order Lines)
            └─→ OITM (Products)
```

---

## Common Patterns

### Revenue Calculation
```sql
-- Correct revenue calculation
SELECT
    SUM(CASE
        WHEN Cancelled = 'Y' THEN 0
        ELSE DocTotal
    END) as revenue
FROM OINV
WHERE DocStatus IN ('O', 'C')
```

### Currency Conversion
```sql
-- Convert to base currency
SELECT
    DocTotal * DocRate as amount_in_base_currency
FROM OINV
WHERE DocCur != 'EUR'
```

### Active Records Only
```sql
-- Filter for active business partners
SELECT *
FROM OCRD
WHERE ValidFor = 'Y'
```

---

## Data Quality Notes

1. **Cancelled Documents**: Always exclude cancelled documents (Cancelled='Y') from financial calculations
2. **Currency Handling**: Use exchange rate (DocRate) for multi-currency reporting
3. **Status Codes**: Document status codes vary by document type; refer to SAP documentation
4. **Date Fields**: Tax date (TaxDate) may differ from document date (DocDate) for compliance reasons

---

## References

- [SAP Business One Table Schema](https://help.sap.com/docs/SAP_BUSINESS_ONE)
- [dbt Models](../dbt_project/models/)
- [Data Contracts](../ontology/data_contracts/)
