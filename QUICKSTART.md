# Xarra Quick Start

Get running in 2 minutes.

## 1. Docker (Easiest)

```bash
# Clone repo
git clone https://github.com/yourusername/sap-b1-semantic-layer.git
cd sap-b1-semantic-layer

# Add API key
echo 'OPENAI_API_KEY=sk-your-key-here' > .env

# Build and initialize
make build && make init

# Ask questions!
docker-compose run --rm xarra xarra sapb1 "Show total revenue" --execute
```

That's it!

## 2. Local Install

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone and install
git clone https://github.com/yourusername/sap-b1-semantic-layer.git
cd sap-b1-semantic-layer
uv pip install -e .

# Set API key
export OPENAI_API_KEY="sk-your-key-here"

# Initialize
xarra init

# Ask questions!
xarra sapb1 "Show total revenue" --execute
xarra sapb1 "Top 10 customers" --execute
xarra sapb1 "Q4 2024 revenue from Germany" --execute
```

---

## What Just Happened?

`xarra init` generated:
- ✅ 100 fake customers
- ✅ 50 fake products
- ✅ 500 fake invoices
- ✅ dbt analytics models
- ✅ RDF semantic ontology
- ✅ LLM context ready

Now your LLM knows:
- Real SAP B1 table names (OCRD, OINV, INV1, OITM)
- Real column names and types
- Business rules ("revenue excludes cancelled invoices")
- Table relationships (invoice → customer → product)

Result: **No more hallucinations!**

---

## Try These Queries

```bash
# Simple
xarra sapb1 "Show all customers" --execute
xarra sapb1 "Count invoices" --execute

# Analytical
xarra sapb1 "Top 10 customers by revenue" --execute
xarra sapb1 "Revenue by country" --execute
xarra sapb1 "Monthly revenue trend" --execute

# Complex
xarra sapb1 "Q4 2024 revenue from German enterprise customers" --execute
xarra sapb1 "Customers with no purchases in last 90 days" --execute
```

---

## Next Steps

### Use Your Own Data

Replace fake data with real SAP B1:

```bash
# Export SAP B1 to CSV, then:
duckdb data/sap_b1.duckdb <<SQL
CREATE TABLE OCRD AS SELECT * FROM read_csv_auto('your_data/OCRD.csv');
-- ... repeat for OINV, INV1, OITM
SQL

# Rebuild semantic layer
cd dbt_project && dbt build --profiles-dir .
python src/xarra/dbt_to_datacontract.py
python src/xarra/generate_rdf.py
```

### Add More Tables

1. Create `dbt_project/models/staging/stg_sap_b1__newtable.sql`
2. Create `dbt_project/models/marts/your_mart.yml` with contract
3. Run `xarra init`

### Customize

- Change data size: `xarra init --customers 1000 --invoices 10000`
- Use Claude: `xarra sapb1 "question" --provider anthropic`
- Different model: `xarra sapb1 "question" --model gpt-4`

---

## Troubleshooting

**Command not found: xarra**
```bash
# Docker: Use docker-compose run --rm xarra xarra ...
# Local: Check PATH or use: python -m xarra.cli
```

**"OPENAI_API_KEY not set"**
```bash
export OPENAI_API_KEY="sk-your-key"
```

**"Semantic layer not initialized"**
```bash
xarra init
```

---

## More Help

- Full docs: [README.md](README.md)
- Architecture: [docs/architecture.md](docs/architecture.md)
- SAP tables: [docs/sap-b1-tables.md](docs/sap-b1-tables.md)
- Issues: [GitHub Issues](https://github.com/yourusername/sap-b1-semantic-layer/issues)

---

**Ready? Run `xarra init` now!**
