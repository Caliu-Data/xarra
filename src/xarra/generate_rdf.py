"""
Generate RDF ontology from Data Contracts.

Converts YAML data contracts to RDF Turtle format with:
- Classes for each entity
- Properties for each field
- Relationships between entities
- SAP Business One semantic mappings
"""

import yaml
from pathlib import Path
from typing import Dict, List
from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, XSD, OWL


class RDFGenerator:
    """Generate RDF ontology from data contracts."""

    def __init__(self, contracts_dir: str = "ontology/data_contracts"):
        """
        Initialize RDF generator.

        Args:
            contracts_dir: Directory containing YAML data contracts
        """
        self.contracts_dir = Path(contracts_dir)
        self.graph = Graph()

        # Define namespaces
        self.SAPB1 = Namespace("http://ontology.sap-b1.com/")
        self.SCHEMA = Namespace("http://schema.org/")
        self.DCAT = Namespace("http://www.w3.org/ns/dcat#")

        # Bind namespaces
        self.graph.bind("sapb1", self.SAPB1)
        self.graph.bind("schema", self.SCHEMA)
        self.graph.bind("dcat", self.DCAT)
        self.graph.bind("owl", OWL)

    def load_contracts(self) -> List[Dict]:
        """Load all data contract YAML files."""
        contracts = []

        if not self.contracts_dir.exists():
            raise FileNotFoundError(
                f"Contracts directory not found: {self.contracts_dir}\n"
                "Run 'python src/dbt_to_datacontract.py' first."
            )

        for contract_file in self.contracts_dir.glob("*.yaml"):
            with open(contract_file, "r") as f:
                contract = yaml.safe_load(f)
                contracts.append(contract)

        return contracts

    def get_xsd_type(self, datacontract_type: str) -> URIRef:
        """
        Map data contract types to XSD types.

        Args:
            datacontract_type: Data contract type

        Returns:
            XSD type URI
        """
        type_mapping = {
            "string": XSD.string,
            "integer": XSD.integer,
            "long": XSD.long,
            "decimal": XSD.decimal,
            "float": XSD.float,
            "double": XSD.double,
            "boolean": XSD.boolean,
            "date": XSD.date,
            "timestamp": XSD.dateTime,
        }
        return type_mapping.get(datacontract_type, XSD.string)

    def create_class_from_model(self, contract: Dict) -> None:
        """
        Create OWL class from data contract model.

        Args:
            contract: Data contract dictionary
        """
        model_id = contract.get("id")
        info = contract.get("info", {})
        models = contract.get("models", {})

        for model_name, model_def in models.items():
            # Create class for entity
            class_uri = self.SAPB1[model_name]
            self.graph.add((class_uri, RDF.type, OWL.Class))
            self.graph.add(
                (
                    class_uri,
                    RDFS.label,
                    Literal(model_name.replace("_", " ").title()),
                )
            )

            if model_def.get("description"):
                self.graph.add(
                    (class_uri, RDFS.comment, Literal(model_def["description"]))
                )

            # Add SAP metadata
            custom = info.get("custom", {})
            if custom.get("business_entity"):
                self.graph.add(
                    (
                        class_uri,
                        self.SAPB1.businessEntity,
                        Literal(custom["business_entity"]),
                    )
                )

            if custom.get("domain"):
                self.graph.add(
                    (class_uri, self.SAPB1.domain, Literal(custom["domain"]))
                )

            if custom.get("sap_source_tables"):
                for sap_table in custom["sap_source_tables"]:
                    self.graph.add(
                        (class_uri, self.SAPB1.sapSourceTable, Literal(sap_table))
                    )

            # Create properties for fields
            self.create_properties_from_fields(
                class_uri, model_name, model_def.get("fields", [])
            )

    def create_properties_from_fields(
        self, class_uri: URIRef, model_name: str, fields: List[Dict]
    ) -> None:
        """
        Create OWL properties from model fields.

        Args:
            class_uri: URI of the OWL class
            model_name: Name of the model
            fields: List of field definitions
        """
        for field in fields:
            field_name = field.get("name")
            property_uri = self.SAPB1[f"{model_name}_{field_name}"]

            # Create datatype property
            self.graph.add((property_uri, RDF.type, OWL.DatatypeProperty))
            self.graph.add(
                (
                    property_uri,
                    RDFS.label,
                    Literal(field_name.replace("_", " ").title()),
                )
            )

            if field.get("description"):
                self.graph.add(
                    (property_uri, RDFS.comment, Literal(field["description"]))
                )

            # Domain and range
            self.graph.add((property_uri, RDFS.domain, class_uri))
            xsd_type = self.get_xsd_type(field.get("type", "string"))
            self.graph.add((property_uri, RDFS.range, xsd_type))

            # Required constraint
            if field.get("required"):
                self.graph.add(
                    (property_uri, self.SAPB1.required, Literal(True, datatype=XSD.boolean))
                )

            # Tags and metadata
            tags = field.get("tags", [])
            for tag in tags:
                if tag.startswith("businessTerm:"):
                    term = tag.split(":", 1)[1]
                    self.graph.add(
                        (property_uri, self.SAPB1.businessTerm, Literal(term))
                    )
                elif tag.startswith("sap_field:"):
                    sap_field = tag.split(":", 1)[1]
                    self.graph.add(
                        (property_uri, self.SAPB1.sapField, Literal(sap_field))
                    )
                elif tag == "pii":
                    self.graph.add(
                        (property_uri, self.SAPB1.isPII, Literal(True, datatype=XSD.boolean))
                    )

            # Business rules
            if field.get("businessRule"):
                self.graph.add(
                    (
                        property_uri,
                        self.SAPB1.businessRule,
                        Literal(field["businessRule"]),
                    )
                )

    def add_common_relationships(self) -> None:
        """Add common SAP B1 relationships between entities."""
        # Invoice to Customer relationship
        has_customer = self.SAPB1.hasCustomer
        self.graph.add((has_customer, RDF.type, OWL.ObjectProperty))
        self.graph.add((has_customer, RDFS.label, Literal("Has Customer")))
        self.graph.add((has_customer, RDFS.domain, self.SAPB1.fct_invoices))
        self.graph.add((has_customer, RDFS.range, self.SAPB1.dim_customers))

        # Invoice to Line Items relationship
        has_line_item = self.SAPB1.hasLineItem
        self.graph.add((has_line_item, RDF.type, OWL.ObjectProperty))
        self.graph.add((has_line_item, RDFS.label, Literal("Has Line Item")))
        self.graph.add((has_line_item, RDFS.domain, self.SAPB1.fct_invoices))
        self.graph.add((has_line_item, RDFS.range, self.SAPB1.fct_invoice_lines))

        # Line Item to Product relationship
        has_product = self.SAPB1.hasProduct
        self.graph.add((has_product, RDF.type, OWL.ObjectProperty))
        self.graph.add((has_product, RDFS.label, Literal("Has Product")))
        self.graph.add((has_product, RDFS.domain, self.SAPB1.fct_invoice_lines))
        self.graph.add((has_product, RDFS.range, self.SAPB1.dim_products))

    def generate_ontology(self, output_path: str = "ontology/sap_b1_ontology.ttl") -> None:
        """
        Generate complete RDF ontology.

        Args:
            output_path: Path to save the Turtle file
        """
        contracts = self.load_contracts()

        if not contracts:
            print("⚠️  No data contracts found.")
            return

        print(f"📄 Processing {len(contracts)} data contracts")

        # Create classes and properties from contracts
        for contract in contracts:
            self.create_class_from_model(contract)

        # Add common relationships
        self.add_common_relationships()

        # Add ontology metadata
        ontology_uri = self.SAPB1.Ontology
        self.graph.add((ontology_uri, RDF.type, OWL.Ontology))
        self.graph.add(
            (
                ontology_uri,
                RDFS.label,
                Literal("SAP Business One Semantic Ontology"),
            )
        )
        self.graph.add(
            (
                ontology_uri,
                RDFS.comment,
                Literal(
                    "RDF ontology for SAP Business One data models with semantic enrichment"
                ),
            )
        )

        # Serialize to Turtle format
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        self.graph.serialize(destination=str(output_file), format="turtle")

        print(f"✅ Generated RDF ontology: {output_file}")
        print(f"📊 Triples: {len(self.graph)}")


def main():
    """Main entry point."""
    generator = RDFGenerator()
    generator.generate_ontology()


if __name__ == "__main__":
    main()
