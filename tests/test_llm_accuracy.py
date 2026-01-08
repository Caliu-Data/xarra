"""
Test LLM accuracy for SQL generation.

Tests that the semantic layer improves SQL generation accuracy
by providing SAP B1 schema context to LLMs.
"""

import os
import pytest
from src.semantic_llm_query import SemanticLLMQuery


# Skip tests if no API key is available
skip_if_no_api_key = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set"
)


@pytest.fixture
def llm_query():
    """Initialize SemanticLLMQuery instance."""
    ontology_path = "ontology/sap_b1_ontology.ttl"
    if not os.path.exists(ontology_path):
        pytest.skip("Ontology file not found. Run generate_rdf.py first.")
    return SemanticLLMQuery(ontology_path=ontology_path)


@skip_if_no_api_key
def test_customer_query_accuracy(llm_query):
    """Test accuracy of customer-related queries."""
    test_cases = [
        {
            "query": "List all customers from Germany",
            "expected_tables": ["dim_customers"],
            "expected_columns": ["customer_name", "country"],
        },
        {
            "query": "Show top 10 customers by name",
            "expected_tables": ["dim_customers"],
            "expected_columns": ["customer_name"],
        },
    ]

    for case in test_cases:
        result = llm_query.query_with_context(case["query"])
        sql = result["sql"].lower()

        # Check that expected tables are referenced
        for table in case["expected_tables"]:
            assert table.lower() in sql, f"Expected table '{table}' not found in: {sql}"

        # Check that expected columns are referenced
        for column in case["expected_columns"]:
            assert column.lower() in sql, f"Expected column '{column}' not found in: {sql}"

        print(f"✓ Query: {case['query']}")
        print(f"  Generated SQL: {result['sql']}\n")


@skip_if_no_api_key
def test_revenue_query_accuracy(llm_query):
    """Test accuracy of revenue-related queries."""
    test_cases = [
        {
            "query": "Show total revenue from all invoices",
            "expected_tables": ["fct_invoices"],
            "expected_columns": ["revenue_amount"],
        },
        {
            "query": "Calculate Q4 2024 revenue",
            "expected_tables": ["fct_invoices"],
            "expected_columns": ["revenue_amount", "invoice_quarter"],
        },
    ]

    for case in test_cases:
        result = llm_query.query_with_context(case["query"])
        sql = result["sql"].lower()

        # Check that expected tables are referenced
        for table in case["expected_tables"]:
            assert table.lower() in sql, f"Expected table '{table}' not found in: {sql}"

        # Check that business logic is respected
        assert "revenue_amount" in sql, "Should use revenue_amount (excludes cancelled)"

        print(f"✓ Query: {case['query']}")
        print(f"  Generated SQL: {result['sql']}\n")


@skip_if_no_api_key
def test_complex_join_accuracy(llm_query):
    """Test accuracy of complex queries with joins."""
    query = "Show revenue by customer and product for Q4 2024"
    result = llm_query.query_with_context(query)
    sql = result["sql"].lower()

    # Should involve multiple tables
    expected_tables = ["fct_invoice_lines", "dim_customers", "dim_products"]
    for table in expected_tables:
        # Check if table or reasonable alias is present
        assert any(
            t in sql for t in [table.lower(), table.split("_")[0]]
        ), f"Expected reference to '{table}' in: {sql}"

    # Should use proper revenue field
    assert "revenue_amount" in sql

    print(f"✓ Query: {query}")
    print(f"  Generated SQL: {result['sql']}\n")


@skip_if_no_api_key
def test_no_hallucination(llm_query):
    """Test that LLM doesn't hallucinate non-existent tables/columns."""
    query = "Show sales by region"
    result = llm_query.query_with_context(query)
    sql = result["sql"].lower()

    # These tables should NOT appear (they don't exist in our schema)
    forbidden_tables = ["sales", "regions", "transactions"]
    for table in forbidden_tables:
        # Allow them as part of longer table names, but not standalone
        assert f" {table} " not in sql and f" {table}." not in sql, \
            f"Hallucinated table '{table}' found in: {sql}"

    print(f"✓ Query: {query}")
    print(f"  Generated SQL (no hallucinations): {result['sql']}\n")


def test_schema_context_loading(llm_query):
    """Test that schema context is properly loaded."""
    context = llm_query.get_schema_context()

    # Check that key entities are in context
    assert "fct_invoices" in context
    assert "dim_customers" in context
    assert "dim_products" in context

    # Check that SAP fields are mentioned
    assert "DocEntry" in context or "DocTotal" in context

    # Check that business terms are mentioned
    assert "Revenue" in context or "Invoice" in context

    print(f"✓ Schema context loaded successfully ({len(context)} characters)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
