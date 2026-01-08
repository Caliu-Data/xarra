"""
Convert dbt manifest with contracts to Data Contract CLI format.

Reads dbt manifest.json and generates YAML data contracts that include:
- Schema definitions from dbt contracts
- SAP Business One metadata
- Business rules and semantic mappings
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any
import yaml


class DBTToDataContract:
    """Converter from dbt manifest to Data Contract format."""

    def __init__(self, manifest_path: str = "dbt_project/target/manifest.json"):
        """
        Initialize converter.

        Args:
            manifest_path: Path to dbt manifest.json file
        """
        self.manifest_path = Path(manifest_path)
        self.manifest = self._load_manifest()
        self.output_dir = Path("ontology/data_contracts")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _load_manifest(self) -> Dict:
        """Load dbt manifest file."""
        if not self.manifest_path.exists():
            raise FileNotFoundError(
                f"dbt manifest not found at {self.manifest_path}. "
                "Run 'dbt compile' first."
            )

        with open(self.manifest_path, "r") as f:
            return json.load(f)

    def extract_models_with_contracts(self) -> List[Dict]:
        """Extract models that have contracts enforced."""
        models_with_contracts = []

        for node_id, node in self.manifest.get("nodes", {}).items():
            if node.get("resource_type") == "model":
                contract_config = node.get("config", {}).get("contract", {})
                if contract_config.get("enforced"):
                    models_with_contracts.append(node)

        return models_with_contracts

    def convert_dbt_type_to_datacontract(self, dbt_type: str) -> str:
        """
        Convert dbt data types to Data Contract types.

        Args:
            dbt_type: dbt data type (e.g., 'varchar', 'decimal(19,6)')

        Returns:
            Data Contract type (e.g., 'string', 'decimal')
        """
        type_mapping = {
            "varchar": "string",
            "string": "string",
            "text": "string",
            "int": "integer",
            "integer": "integer",
            "bigint": "long",
            "decimal": "decimal",
            "numeric": "decimal",
            "float": "float",
            "double": "double",
            "boolean": "boolean",
            "date": "date",
            "timestamp": "timestamp",
            "datetime": "timestamp",
        }

        # Extract base type (e.g., 'decimal' from 'decimal(19,6)')
        base_type = dbt_type.split("(")[0].lower().strip()
        return type_mapping.get(base_type, "string")

    def generate_data_contract(self, model: Dict) -> Dict:
        """
        Generate Data Contract from dbt model.

        Args:
            model: dbt model node from manifest

        Returns:
            Data Contract as dictionary
        """
        model_name = model.get("name")
        description = model.get("description", "")
        meta = model.get("meta", {})

        # Build schema fields
        fields = []
        for column in model.get("columns", {}).values():
            field = {
                "name": column.get("name"),
                "type": self.convert_dbt_type_to_datacontract(
                    column.get("data_type", "string")
                ),
                "description": column.get("description", ""),
                "required": not column.get("meta", {}).get("nullable", True),
            }

            # Add metadata from column meta
            column_meta = column.get("meta", {})
            if column_meta:
                field["tags"] = []
                if column_meta.get("businessTerm"):
                    field["tags"].append(f"businessTerm:{column_meta['businessTerm']}")
                if column_meta.get("sap_field"):
                    field["tags"].append(f"sap_field:{column_meta['sap_field']}")
                if column_meta.get("pii"):
                    field["tags"].append("pii")
                if column_meta.get("business_rule"):
                    field["businessRule"] = column_meta["business_rule"]

            fields.append(field)

        # Build data contract
        contract = {
            "dataContractSpecification": "0.9.3",
            "id": f"sap-b1-{model_name}",
            "info": {
                "title": model_name,
                "version": "1.0.0",
                "description": description,
                "owner": meta.get("owner", "Data Team"),
                "contact": {
                    "name": meta.get("contact_name", "Data Team"),
                    "email": meta.get("contact_email", "data@company.com"),
                },
            },
            "schema": {
                "type": "dbt-model",
                "specification": "dbt",
            },
            "models": {
                model_name: {
                    "type": "table",
                    "description": description,
                    "fields": fields,
                }
            },
        }

        # Add SAP-specific metadata
        if meta:
            contract["info"]["custom"] = {
                "sap_source_tables": meta.get("sap_source_tables", []),
                "business_entity": meta.get("business_entity", ""),
                "domain": meta.get("domain", ""),
            }

        return contract

    def generate_all_contracts(self) -> None:
        """Generate data contracts for all models with enforced contracts."""
        models = self.extract_models_with_contracts()

        if not models:
            print("⚠️  No models with enforced contracts found.")
            print("   Add contract.enforced: true to your dbt models.")
            return

        print(f"📄 Found {len(models)} models with contracts")

        for model in models:
            model_name = model.get("name")
            contract = self.generate_data_contract(model)

            # Write contract to file
            output_path = self.output_dir / f"{model_name}_contract.yaml"
            with open(output_path, "w") as f:
                yaml.dump(contract, f, default_flow_style=False, sort_keys=False)

            print(f"✅ Generated: {output_path}")

        print(f"\n🎉 Generated {len(models)} data contracts in {self.output_dir}")


def main():
    """Main entry point."""
    converter = DBTToDataContract()
    converter.generate_all_contracts()


if __name__ == "__main__":
    main()
