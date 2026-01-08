"""
Semantic LLM Query - Use RDF ontology to generate accurate SQL.

Injects semantic context from the ontology into LLM prompts to prevent
hallucinations and generate accurate SQL queries for SAP B1 data.
"""

import os
from pathlib import Path
from typing import Dict, List, Optional
from rdflib import Graph, Namespace
from rdflib.namespace import RDF, RDFS, OWL
import openai


class SemanticLLMQuery:
    """LLM query interface with semantic context injection."""

    def __init__(
        self,
        ontology_path: str = "ontology/sap_b1_ontology.ttl",
        api_key: Optional[str] = None,
        model: str = "gpt-4",
    ):
        """
        Initialize semantic query engine.

        Args:
            ontology_path: Path to RDF ontology file
            api_key: OpenAI API key (defaults to env var)
            model: OpenAI model to use
        """
        self.ontology_path = Path(ontology_path)
        self.model = model
        self.graph = self._load_ontology()
        self.SAPB1 = Namespace("http://ontology.sap-b1.com/")

        # Configure OpenAI
        openai.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not openai.api_key:
            raise ValueError("OpenAI API key required (set OPENAI_API_KEY env var)")

    def _load_ontology(self) -> Graph:
        """Load RDF ontology from Turtle file."""
        if not self.ontology_path.exists():
            raise FileNotFoundError(
                f"Ontology not found: {self.ontology_path}\n"
                "Run 'python src/generate_rdf.py' first."
            )

        graph = Graph()
        graph.parse(str(self.ontology_path), format="turtle")
        print(f"✅ Loaded ontology with {len(graph)} triples")
        return graph

    def get_schema_context(self) -> str:
        """
        Extract schema context from ontology.

        Returns:
            Formatted schema context for LLM
        """
        context_parts = ["# SAP Business One Schema Context\n"]

        # Get all classes (entities)
        classes = list(self.graph.subjects(RDF.type, OWL.Class))

        for cls in classes:
            # Get class name
            class_name = str(cls).split("/")[-1]
            context_parts.append(f"\n## {class_name}")

            # Get class description
            for comment in self.graph.objects(cls, RDFS.comment):
                context_parts.append(f"Description: {comment}")

            # Get SAP source tables
            for sap_table in self.graph.objects(cls, self.SAPB1.sapSourceTable):
                context_parts.append(f"SAP Source: {sap_table}")

            # Get business entity
            for entity in self.graph.objects(cls, self.SAPB1.businessEntity):
                context_parts.append(f"Business Entity: {entity}")

            # Get properties for this class
            properties = list(self.graph.subjects(RDFS.domain, cls))
            if properties:
                context_parts.append("\nColumns:")

                for prop in properties:
                    prop_name = str(prop).split("/")[-1]
                    # Remove model prefix if present
                    if "_" in prop_name:
                        parts = prop_name.split("_", 1)
                        if len(parts) > 1:
                            prop_name = parts[1]

                    prop_info = [f"  - {prop_name}"]

                    # Get description
                    for comment in self.graph.objects(prop, RDFS.comment):
                        prop_info.append(f": {comment}")

                    # Get data type
                    for range_val in self.graph.objects(prop, RDFS.range):
                        type_name = str(range_val).split("#")[-1]
                        prop_info.append(f" ({type_name})")

                    # Get business term
                    for term in self.graph.objects(prop, self.SAPB1.businessTerm):
                        prop_info.append(f" [Business: {term}]")

                    # Get SAP field
                    for sap_field in self.graph.objects(prop, self.SAPB1.sapField):
                        prop_info.append(f" [SAP: {sap_field}]")

                    # Get business rule
                    for rule in self.graph.objects(prop, self.SAPB1.businessRule):
                        prop_info.append(f"\n    Business Rule: {rule}")

                    context_parts.append("".join(prop_info))

        # Add relationships
        context_parts.append("\n## Relationships")
        object_properties = list(self.graph.subjects(RDF.type, OWL.ObjectProperty))

        for obj_prop in object_properties:
            prop_name = str(obj_prop).split("/")[-1]
            domain = list(self.graph.objects(obj_prop, RDFS.domain))
            range_val = list(self.graph.objects(obj_prop, RDFS.range))

            if domain and range_val:
                domain_name = str(domain[0]).split("/")[-1]
                range_name = str(range_val[0]).split("/")[-1]
                context_parts.append(
                    f"  - {domain_name} → {prop_name} → {range_name}"
                )

        return "\n".join(context_parts)

    def build_prompt(self, user_query: str, schema_context: str) -> str:
        """
        Build LLM prompt with semantic context.

        Args:
            user_query: User's natural language query
            schema_context: Schema context from ontology

        Returns:
            Complete prompt for LLM
        """
        prompt = f"""You are a SQL expert for SAP Business One data.

{schema_context}

## Important Rules:
1. Only use tables and columns defined in the schema above
2. Pay attention to business rules for each column
3. Use the correct SAP field mappings
4. Join tables using the defined relationships
5. Follow data type constraints
6. Never hallucinate table or column names

## User Query:
{user_query}

Generate a SQL query that accurately answers this question using the schema provided.
Return ONLY the SQL query, no explanations.
"""
        return prompt

    def query_with_context(
        self, user_query: str, temperature: float = 0.1
    ) -> Dict[str, str]:
        """
        Generate SQL using semantic context.

        Args:
            user_query: Natural language query
            temperature: LLM temperature (lower = more deterministic)

        Returns:
            Dictionary with generated SQL and metadata
        """
        # Get schema context from ontology
        schema_context = self.get_schema_context()

        # Build prompt
        prompt = self.build_prompt(user_query, schema_context)

        # Call OpenAI
        print(f"🤖 Generating SQL for: {user_query}")

        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a SQL expert specializing in SAP Business One data.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=500,
        )

        sql = response.choices[0].message.content.strip()

        # Clean up SQL (remove markdown code blocks if present)
        if sql.startswith("```sql"):
            sql = sql.replace("```sql", "").replace("```", "").strip()
        elif sql.startswith("```"):
            sql = sql.replace("```", "").strip()

        return {
            "sql": sql,
            "query": user_query,
            "model": self.model,
            "schema_context_length": len(schema_context),
        }

    def query_with_anthropic(
        self, user_query: str, temperature: float = 0.1
    ) -> Dict[str, str]:
        """
        Generate SQL using Anthropic Claude (alternative to OpenAI).

        Args:
            user_query: Natural language query
            temperature: LLM temperature

        Returns:
            Dictionary with generated SQL and metadata
        """
        try:
            import anthropic
        except ImportError:
            raise ImportError(
                "Anthropic library not installed. Run: pip install anthropic"
            )

        client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

        schema_context = self.get_schema_context()
        prompt = self.build_prompt(user_query, schema_context)

        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
        )

        sql = message.content[0].text.strip()

        # Clean up SQL
        if sql.startswith("```sql"):
            sql = sql.replace("```sql", "").replace("```", "").strip()
        elif sql.startswith("```"):
            sql = sql.replace("```", "").strip()

        return {
            "sql": sql,
            "query": user_query,
            "model": "claude-3-5-sonnet-20241022",
            "schema_context_length": len(schema_context),
        }


def main():
    """Example usage."""
    llm = SemanticLLMQuery()

    # Example queries
    queries = [
        "Show total revenue from all invoices",
        "List top 10 customers by revenue",
        "Show Q4 2024 revenue from German enterprise customers",
    ]

    for query in queries:
        print(f"\n{'='*60}")
        result = llm.query_with_context(query)
        print(f"Query: {result['query']}")
        print(f"\nGenerated SQL:\n{result['sql']}")


if __name__ == "__main__":
    main()
