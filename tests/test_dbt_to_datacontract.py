"""
Test dbt to Data Contract conversion.
"""

import json
import pytest
import yaml
from pathlib import Path
from src.dbt_to_datacontract import DBTToDataContract


@pytest.fixture
def sample_manifest(tmp_path):
    """Create a sample dbt manifest for testing."""
    manifest = {
        "nodes": {
            "model.sap_b1.fct_invoices": {
                "resource_type": "model",
                "name": "fct_invoices",
                "description": "Fact table for invoices",
                "config": {
                    "contract": {
                        "enforced": True
                    }
                },
                "meta": {
                    "sap_source_tables": ["OINV"],
                    "business_entity": "Invoice",
                    "domain": "Finance"
                },
                "columns": {
                    "invoice_id": {
                        "name": "invoice_id",
                        "data_type": "integer",
                        "description": "Invoice ID",
                        "meta": {
                            "businessTerm": "Invoice ID",
                            "sap_field": "DocEntry"
                        }
                    },
                    "invoice_total": {
                        "name": "invoice_total",
                        "data_type": "decimal(19,6)",
                        "description": "Invoice total amount",
                        "meta": {
                            "businessTerm": "Revenue",
                            "sap_field": "DocTotal",
                            "business_rule": "Excludes cancelled"
                        }
                    }
                }
            }
        }
    }

    manifest_path = tmp_path / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f)

    return manifest_path


def test_load_manifest(sample_manifest):
    """Test loading dbt manifest."""
    converter = DBTToDataContract(manifest_path=str(sample_manifest))
    assert converter.manifest is not None
    assert "nodes" in converter.manifest


def test_extract_models_with_contracts(sample_manifest):
    """Test extraction of models with enforced contracts."""
    converter = DBTToDataContract(manifest_path=str(sample_manifest))
    models = converter.extract_models_with_contracts()

    assert len(models) == 1
    assert models[0]["name"] == "fct_invoices"


def test_convert_dbt_type(sample_manifest):
    """Test dbt type conversion to data contract types."""
    converter = DBTToDataContract(manifest_path=str(sample_manifest))

    assert converter.convert_dbt_type_to_datacontract("varchar") == "string"
    assert converter.convert_dbt_type_to_datacontract("integer") == "integer"
    assert converter.convert_dbt_type_to_datacontract("decimal(19,6)") == "decimal"
    assert converter.convert_dbt_type_to_datacontract("timestamp") == "timestamp"


def test_generate_data_contract(sample_manifest):
    """Test data contract generation from dbt model."""
    converter = DBTToDataContract(manifest_path=str(sample_manifest))
    models = converter.extract_models_with_contracts()
    contract = converter.generate_data_contract(models[0])

    # Check contract structure
    assert contract["dataContractSpecification"] == "0.9.3"
    assert contract["id"] == "sap-b1-fct_invoices"
    assert "info" in contract
    assert "models" in contract

    # Check model fields
    model = contract["models"]["fct_invoices"]
    assert model["type"] == "table"
    assert len(model["fields"]) == 2

    # Check field metadata
    invoice_total_field = next(
        f for f in model["fields"] if f["name"] == "invoice_total"
    )
    assert invoice_total_field["type"] == "decimal"
    assert "businessTerm:Revenue" in invoice_total_field["tags"]
    assert "sap_field:DocTotal" in invoice_total_field["tags"]
    assert invoice_total_field["businessRule"] == "Excludes cancelled"

    # Check SAP metadata
    assert contract["info"]["custom"]["business_entity"] == "Invoice"
    assert contract["info"]["custom"]["domain"] == "Finance"
    assert "OINV" in contract["info"]["custom"]["sap_source_tables"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
