# Architecture Overview

This document describes the architecture of the SAP Business One Semantic Layer for AI.

## Overview

The semantic layer transforms SAP B1 data models into a machine-readable ontology that enables LLMs to generate accurate SQL queries without hallucinations.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        SAP Business One                         │
│                     (Source Tables: OCRD, OINV, INV1...)       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ Data replication
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Warehouse                             │
│                  (Databricks / Snowflake)                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ dbt models
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                        dbt Project                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Staging    │  │ Intermediate │  │    Marts     │          │
│  │   Models     │─→│    Models    │─→│  + Contracts │          │
│  └──────────────┘  └──────────────┘  └──────┬───────┘          │
│                                              │                   │
│                                        Contract metadata         │
│                                        enforced: true            │
└──────────────────────────────────────────────┬──────────────────┘
                                               │
                                               │ dbt compile
                                               ▼
                                    ┌──────────────────┐
                                    │  manifest.json   │
                                    └────────┬─────────┘
                                             │
                                             │ dbt_to_datacontract.py
                                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Contracts (YAML)                      │
│  ┌──────────────────┐  ┌──────────────────┐                    │
│  │ fct_invoices     │  │  dim_customers   │  ...               │
│  │ - Schema         │  │  - Schema        │                    │
│  │ - Metadata       │  │  - Metadata      │                    │
│  │ - Business rules │  │  - SAP mappings  │                    │
│  └──────────────────┘  └──────────────────┘                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ generate_rdf.py
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    RDF Ontology (Turtle)                        │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  @prefix sapb1: <http://ontology.sap-b1.com/> .          │  │
│  │                                                            │  │
│  │  sapb1:fct_invoices a owl:Class ;                        │  │
│  │      rdfs:label "Invoice" ;                               │  │
│  │      sapb1:sapSourceTable "OINV" ;                       │  │
│  │      sapb1:businessEntity "Invoice" .                    │  │
│  │                                                            │  │
│  │  sapb1:fct_invoices_revenue_amount a owl:DatatypeProperty│  │
│  │      rdfs:domain sapb1:fct_invoices ;                    │  │
│  │      sapb1:businessTerm "Revenue" ;                      │  │
│  │      sapb1:businessRule "Excludes cancelled invoices" .  │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ semantic_llm_query.py
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      LLM Context Injection                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  System Prompt:                                           │  │
│  │  "You are a SQL expert for SAP B1 data.                  │  │
│  │                                                            │  │
│  │   Schema:                                                 │  │
│  │   - fct_invoices: Invoice fact table                     │  │
│  │     - revenue_amount (decimal): Revenue excluding         │  │
│  │       cancelled invoices                                  │  │
│  │     - SAP field: DocTotal                                 │  │
│  │     - Business rule: Excludes cancelled                   │  │
│  │   ..."                                                    │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ OpenAI / Anthropic API
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                           LLM                                   │
│                    (GPT-4 / Claude)                             │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ Generated SQL
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Accurate SQL Query                         │
│  SELECT                                                         │
│      SUM(revenue_amount) as total_revenue                       │
│  FROM fct_invoices                                              │
│  WHERE invoice_year = 2024                                      │
│    AND invoice_quarter = 4                                      │
│    AND country = 'DE'                                           │
└─────────────────────────────────────────────────────────────────┘
```

## Components

### 1. dbt Project

**Purpose**: Data modeling layer with enforced contracts

**Key Features**:
- Staging models: Clean raw SAP B1 tables
- Intermediate models: Business logic transformations
- Mart models: Analytics-ready fact and dimension tables
- Contract enforcement: Schema validation and metadata

**Example**:
```yaml
models:
  - name: fct_invoices
    config:
      contract:
        enforced: true
    meta:
      sap_source_tables: ["OINV", "OCRD"]
      business_entity: "Invoice"
```

### 2. dbt to Data Contract Converter

**Purpose**: Extract dbt contracts and convert to standardized format

**Input**: `dbt_project/target/manifest.json`

**Output**: `ontology/data_contracts/*.yaml`

**Transformation**:
- Extracts models with `contract.enforced: true`
- Maps dbt types to Data Contract types
- Preserves metadata (SAP fields, business terms, rules)
- Generates standard Data Contract YAML

### 3. RDF Ontology Generator

**Purpose**: Convert Data Contracts to semantic RDF

**Input**: `ontology/data_contracts/*.yaml`

**Output**: `ontology/sap_b1_ontology.ttl`

**Ontology Structure**:
- **Classes**: Entities (fct_invoices, dim_customers)
- **Properties**: Fields with datatypes and constraints
- **Relationships**: Foreign key mappings (hasCustomer, hasProduct)
- **Annotations**: Business terms, SAP fields, business rules

**Example Triple**:
```turtle
sapb1:fct_invoices_revenue_amount
    a owl:DatatypeProperty ;
    rdfs:domain sapb1:fct_invoices ;
    rdfs:range xsd:decimal ;
    sapb1:businessTerm "Revenue" ;
    sapb1:sapField "DocTotal" ;
    sapb1:businessRule "Excludes cancelled invoices" .
```

### 4. Semantic LLM Query

**Purpose**: Inject semantic context into LLM prompts

**Process**:
1. Load RDF ontology
2. Extract schema context (classes, properties, relationships)
3. Format as human-readable schema documentation
4. Inject into LLM system prompt
5. Send user query + context to LLM
6. Return generated SQL

**Context Format**:
```
# SAP Business One Schema Context

## fct_invoices
Description: Fact table for SAP B1 sales invoices
SAP Source: OINV, OCRD
Business Entity: Invoice

Columns:
  - revenue_amount: Revenue amount in EUR (decimal)
    [Business: Revenue] [SAP: DocTotal]
    Business Rule: Excludes cancelled invoices
```

## Data Flow

1. **Data Replication**: SAP B1 → Data Warehouse (via ODBC, API, or CDC)
2. **Data Modeling**: Raw tables → dbt staging → marts
3. **Contract Generation**: dbt compile → manifest.json
4. **Data Contract**: manifest.json → YAML contracts
5. **Ontology**: YAML contracts → RDF Turtle
6. **Query Time**: User query → Context injection → LLM → SQL

## Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Data Warehouse | Databricks / Snowflake | Store SAP B1 data |
| Data Modeling | dbt | Transform data with contracts |
| Contract Format | Data Contract CLI | Standardized schema format |
| Ontology | RDF/OWL (Turtle) | Semantic representation |
| RDF Library | rdflib | Parse and query RDF |
| LLM | OpenAI / Anthropic | SQL generation |
| Testing | pytest | Accuracy validation |

## Design Decisions

### Why dbt Contracts?
- Enforced schema validation at build time
- Rich metadata support (meta fields)
- Version control for schema changes
- Integration with data quality tools

### Why Data Contract CLI?
- Vendor-neutral standard
- YAML format (human-readable)
- Supports multiple schema types
- Growing ecosystem

### Why RDF/OWL?
- Standard semantic web format
- Expressive (classes, properties, relationships)
- SPARQL query support (future)
- Tool ecosystem (Protégé, graph databases)

### Why Not Alternatives?

**GraphQL Schema**:
- Designed for APIs, not analytics
- Limited semantic expressiveness
- No standard for business rules

**JSON Schema**:
- Less expressive than OWL
- No standard relationship modeling
- Weaker tooling for reasoning

**dbt docs directly**:
- Not machine-readable enough
- No standardized semantic annotations
- Limited to dbt ecosystem

## Extending the Architecture

### Add Vector Store (Recommended)
```
RDF Ontology → Embeddings → Vector DB → Semantic search
```
Benefits: Faster context retrieval for large schemas

### Add SPARQL Endpoint
```
RDF Ontology → Triplestore → SPARQL API
```
Benefits: Query ontology directly, federated queries

### Add Fine-tuned Model
```
RDF Ontology → Training data → Fine-tuned LLM
```
Benefits: Even higher accuracy, lower inference cost

### Add Validation Layer
```
LLM Output → SQL Parser → Validate against ontology → Execute
```
Benefits: Catch hallucinations before execution

## Security & Privacy

### Data Access
- Ontology contains schema metadata only, no actual data
- LLM sees schema context, not sensitive values
- Generated SQL still subject to warehouse access controls

### PII Handling
- PII fields marked in contracts (`pii: true`)
- Can be filtered from LLM context if needed
- Consider data masking in staging layer

### API Keys
- Store in environment variables
- Use secrets management (AWS Secrets Manager, etc.)
- Rotate regularly

## Performance Considerations

### Context Size
- Full schema context ~10-50KB
- Fits well within LLM context windows
- For large schemas, use semantic search to filter relevant tables

### Latency
- dbt compile: 10-60 seconds (run once per deployment)
- Data contract generation: < 1 second
- RDF generation: < 5 seconds
- LLM inference: 2-10 seconds (depends on model)

### Cost
- LLM API calls: $0.01 - $0.10 per query (GPT-4)
- Lower with Claude Haiku or fine-tuned models
- Cache ontology context to reduce tokens

## Future Enhancements

1. **Auto-generate dbt models** from SAP B1 schema
2. **Visual ontology editor** (Protégé integration)
3. **Multi-language support** (localized business terms)
4. **Real-time schema updates** (watch dbt manifest)
5. **Query validation** (dry-run against ontology)
6. **Feedback loop** (learn from SQL corrections)
