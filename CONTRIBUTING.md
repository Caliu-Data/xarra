# Contributing to SAP B1 Semantic Layer

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/sap-b1-semantic-layer.git`
3. Create a virtual environment: `python -m venv venv`
4. Activate it: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
5. Install dependencies: `pip install -r requirements.txt`
6. Create a branch: `git checkout -b feature/your-feature-name`

## Development Setup

### Configure dbt
```bash
cd dbt_project
cp profiles.yml.example profiles.yml
# Edit profiles.yml with your warehouse credentials
```

### Set up environment variables
```bash
cp .env.example .env
# Edit .env with your API keys
```

### Run tests
```bash
pytest tests/
```

## Areas for Contribution

We especially welcome contributions in these areas:

### 1. Additional SAP B1 Tables
Add support for more SAP B1 tables:
- Create staging models in `dbt_project/models/staging/`
- Add mart models with contracts in `dbt_project/models/marts/`
- Document tables in `docs/sap-b1-tables.md`

**Example**: Add support for OQUT (Sales Quotations)

### 2. LLM Provider Support
Add support for additional LLM providers:
- Azure OpenAI
- AWS Bedrock
- Google Vertex AI
- Local models (Ollama, LM Studio)

### 3. Vector Store Integrations
Add vector store support for faster semantic search:
- Pinecone
- Weaviate
- Qdrant
- Chroma

### 4. Visualization Tools
Create tools to visualize the ontology:
- Graph visualization (NetworkX, D3.js)
- Schema explorer web UI
- Relationship diagrams

### 5. Data Quality Tests
Add dbt tests for SAP B1 data quality:
- Referential integrity tests
- Business rule validations
- Data freshness checks

## Coding Standards

### Python
- Follow PEP 8 style guide
- Use type hints where appropriate
- Format code with Black: `black src tests`
- Lint with Ruff: `ruff check src tests`
- Maximum line length: 88 characters

### dbt
- Use snake_case for model names
- Add descriptions to all models and columns
- Use meta fields for semantic enrichment
- Follow the staging → intermediate → marts pattern

### Git Commits
- Use conventional commits format:
  - `feat:` - New features
  - `fix:` - Bug fixes
  - `docs:` - Documentation changes
  - `test:` - Test additions/changes
  - `refactor:` - Code refactoring
  - `chore:` - Build/tooling changes

**Examples**:
```
feat: add support for OQUT sales quotations table
fix: correct currency conversion in invoice lines
docs: add architecture diagram
test: add tests for RDF generation
```

## Pull Request Process

1. Update documentation if you've changed functionality
2. Add tests for new features
3. Ensure all tests pass: `pytest tests/`
4. Update the README if needed
5. Submit a pull request with a clear description

### PR Template
```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Refactoring

## Testing
- [ ] All existing tests pass
- [ ] Added new tests for new features
- [ ] Tested manually

## Checklist
- [ ] Code follows style guidelines
- [ ] Documentation updated
- [ ] No breaking changes (or clearly documented)
```

## Testing Guidelines

### Unit Tests
Test individual functions in isolation:
```python
def test_convert_dbt_type():
    converter = DBTToDataContract()
    assert converter.convert_dbt_type_to_datacontract("varchar") == "string"
```

### Integration Tests
Test the full pipeline:
```python
def test_full_pipeline():
    # dbt compile → data contracts → RDF → LLM query
    ...
```

### LLM Accuracy Tests
Verify SQL generation accuracy:
```python
@skip_if_no_api_key
def test_revenue_query():
    result = llm.query_with_context("Show Q4 revenue")
    assert "revenue_amount" in result["sql"]
```

## Documentation

### Code Documentation
- Add docstrings to all public functions and classes
- Use Google-style docstrings:
```python
def function(arg1: str, arg2: int) -> bool:
    """Brief description.

    Longer description if needed.

    Args:
        arg1: Description of arg1
        arg2: Description of arg2

    Returns:
        Description of return value

    Raises:
        ValueError: When something is wrong
    """
```

### README Updates
- Keep the README current with new features
- Update usage examples
- Add new use cases

### Architecture Docs
Update `docs/architecture.md` for:
- New components
- Changed data flows
- Design decisions

## Adding SAP B1 Tables

Step-by-step guide:

1. **Create staging model**:
```sql
-- dbt_project/models/staging/stg_sap_b1__quotations.sql
select
    DocEntry as quotation_id,
    CardCode as customer_code,
    ...
from {{ source('sap_b1', 'OQUT') }}
```

2. **Add source definition**:
```yaml
# dbt_project/models/staging/sources.yml
- name: OQUT
  description: Sales Quotations
  identifier: OQUT
```

3. **Create mart model with contract**:
```sql
-- dbt_project/models/marts/sales/fct_quotations.sql
...
```

4. **Add schema with contract**:
```yaml
# dbt_project/models/marts/sales/schema.yml
- name: fct_quotations
  config:
    contract:
      enforced: true
  meta:
    sap_source_tables: ["OQUT"]
    business_entity: "Quotation"
  columns:
    ...
```

5. **Document the table**:
Add to `docs/sap-b1-tables.md`

6. **Test**:
```bash
dbt compile
python src/dbt_to_datacontract.py
python src/generate_rdf.py
```

## Questions?

- Open an issue for bugs or feature requests
- Start a discussion for questions or ideas
- Tag maintainers if you need help

## Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Focus on the problem, not the person
- Welcome newcomers

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
