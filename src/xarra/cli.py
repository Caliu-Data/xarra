"""
Xarra CLI - SAP Business One Semantic Layer for AI.

Commands:
- xarra init: Generate sample data and build semantic layer
- xarra sapb1 "question": Query SAP B1 data with natural language
"""

import os
import sys
from pathlib import Path
import click
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

console = Console()


@click.group()
@click.version_option(version="0.1.0")
def main():
    """
    Xarra - SAP Business One Semantic Layer for AI

    Stop LLM hallucinations on SAP B1 data with semantic context.
    """
    pass


@main.command()
@click.option(
    "--customers",
    default=100,
    help="Number of customers to generate",
    show_default=True,
)
@click.option(
    "--products",
    default=50,
    help="Number of products to generate",
    show_default=True,
)
@click.option(
    "--invoices",
    default=500,
    help="Number of invoices to generate",
    show_default=True,
)
@click.option(
    "--db-path",
    default="data/sap_b1.duckdb",
    help="Path to DuckDB database",
    show_default=True,
)
def init(customers: int, products: int, invoices: int, db_path: str):
    """
    Initialize Xarra: Generate sample data and build semantic layer.

    This command will:
    1. Generate synthetic SAP B1 data (OCRD, OINV, INV1, OITM)
    2. Run dbt to build analytics models
    3. Generate data contracts from dbt models
    4. Create RDF ontology for semantic context
    """
    from xarra.data_generator import generate_sample_data
    from xarra.dbt_runner import run_dbt_pipeline
    from xarra.dbt_to_datacontract import DBTToDataContract
    from xarra.generate_rdf import RDFGenerator

    console.print(
        Panel.fit(
            "[bold cyan]Xarra Initialization[/bold cyan]\n"
            "Generating SAP B1 sample data and semantic layer",
            border_style="cyan",
        )
    )

    try:
        # Step 1: Generate sample data
        console.print("\n[bold]Step 1/4:[/bold] Generating sample SAP B1 data...")
        generate_sample_data(
            db_path=db_path,
            num_customers=customers,
            num_products=products,
            num_invoices=invoices,
        )

        # Step 2: Run dbt pipeline
        console.print("\n[bold]Step 2/4:[/bold] Building dbt analytics models...")
        run_dbt_pipeline(db_path=db_path)

        # Step 3: Generate data contracts
        console.print("\n[bold]Step 3/4:[/bold] Generating data contracts...")
        converter = DBTToDataContract()
        converter.generate_all_contracts()

        # Step 4: Generate RDF ontology
        console.print("\n[bold]Step 4/4:[/bold] Creating RDF ontology...")
        generator = RDFGenerator()
        generator.generate_ontology()

        console.print(
            "\n[bold green]✓ Initialization complete![/bold green]\n"
        )
        console.print("[bold]Next steps:[/bold]")
        console.print('  1. Set your OpenAI API key: [cyan]export OPENAI_API_KEY="sk-..."[/cyan]')
        console.print('  2. Ask questions: [cyan]xarra sapb1 "Show Q4 2024 revenue"[/cyan]\n')

    except Exception as e:
        console.print(f"\n[bold red]✗ Error:[/bold red] {e}\n", style="red")
        sys.exit(1)


@main.command()
@click.argument("question")
@click.option(
    "--model",
    default="gpt-4",
    help="LLM model to use",
    show_default=True,
)
@click.option(
    "--provider",
    type=click.Choice(["openai", "anthropic"]),
    default="openai",
    help="LLM provider",
    show_default=True,
)
@click.option(
    "--execute",
    is_flag=True,
    help="Execute the generated SQL and show results",
)
@click.option(
    "--db-path",
    default="data/sap_b1.duckdb",
    help="Path to DuckDB database",
    show_default=True,
)
def sapb1(question: str, model: str, provider: str, execute: bool, db_path: str):
    """
    Query SAP B1 data with natural language.

    Example:
        xarra sapb1 "Show total revenue from German customers in Q4 2024"
    """
    from xarra.semantic_llm_query import SemanticLLMQuery
    import duckdb

    # Check for API key
    api_key_var = "OPENAI_API_KEY" if provider == "openai" else "ANTHROPIC_API_KEY"
    if not os.getenv(api_key_var):
        console.print(
            f"[bold red]✗ Error:[/bold red] {api_key_var} not set\n",
            style="red"
        )
        console.print(f'Set it with: [cyan]export {api_key_var}="your-key-here"[/cyan]\n')
        sys.exit(1)

    # Check if ontology exists
    ontology_path = Path("ontology/sap_b1_ontology.ttl")
    if not ontology_path.exists():
        console.print(
            "[bold red]✗ Error:[/bold red] Semantic layer not initialized\n",
            style="red"
        )
        console.print('Run: [cyan]xarra init[/cyan] first\n')
        sys.exit(1)

    console.print(
        Panel.fit(
            f"[bold cyan]Question:[/bold cyan] {question}",
            border_style="cyan",
        )
    )

    try:
        # Generate SQL with semantic context
        console.print("\n[dim]🤖 Generating SQL with semantic context...[/dim]\n")

        llm = SemanticLLMQuery(ontology_path=str(ontology_path), model=model)

        if provider == "anthropic":
            result = llm.query_with_anthropic(question)
        else:
            result = llm.query_with_context(question)

        # Display generated SQL
        console.print("[bold]Generated SQL:[/bold]")
        console.print(Panel(result["sql"], border_style="green"))

        # Execute SQL if requested
        if execute:
            console.print("\n[bold]Query Results:[/bold]")

            if not Path(db_path).exists():
                console.print(
                    "[bold red]✗ Error:[/bold red] Database not found\n",
                    style="red"
                )
                console.print('Run: [cyan]xarra init[/cyan] first\n')
                sys.exit(1)

            conn = duckdb.connect(str(db_path), read_only=True)
            try:
                # Execute against dbt models (they should be in the database)
                df = conn.execute(result["sql"]).df()

                if df.empty:
                    console.print("[yellow]No results found[/yellow]\n")
                else:
                    console.print(df.to_string(index=False))
                    console.print(f"\n[dim]{len(df)} rows returned[/dim]\n")
            except Exception as e:
                console.print(f"[bold red]✗ SQL Execution Error:[/bold red] {e}\n", style="red")
            finally:
                conn.close()
        else:
            console.print(
                "\n[dim]💡 Add --execute to run the query and see results[/dim]\n"
            )

    except Exception as e:
        console.print(f"\n[bold red]✗ Error:[/bold red] {e}\n", style="red")
        sys.exit(1)


@main.command()
def info():
    """Show information about the semantic layer."""
    from xarra.data_generator import SAPDataGenerator
    from pathlib import Path
    import duckdb

    db_path = Path("data/sap_b1.duckdb")
    ontology_path = Path("ontology/sap_b1_ontology.ttl")

    info_text = "# Xarra Information\n\n"

    # Check database
    if db_path.exists():
        conn = duckdb.connect(str(db_path), read_only=True)
        try:
            customers = conn.execute("SELECT COUNT(*) FROM OCRD").fetchone()[0]
            products = conn.execute("SELECT COUNT(*) FROM OITM").fetchone()[0]
            invoices = conn.execute("SELECT COUNT(*) FROM OINV").fetchone()[0]
            total_revenue = conn.execute(
                "SELECT SUM(DocTotal) FROM OINV WHERE Cancelled = 'N'"
            ).fetchone()[0]

            info_text += "## Database Status: ✓\n\n"
            info_text += f"- **Customers**: {customers:,}\n"
            info_text += f"- **Products**: {products:,}\n"
            info_text += f"- **Invoices**: {invoices:,}\n"
            info_text += f"- **Total Revenue**: €{total_revenue:,.2f}\n\n"
        except:
            info_text += "## Database Status: ⚠️ Corrupted\n\n"
        finally:
            conn.close()
    else:
        info_text += "## Database Status: ✗ Not initialized\n\n"
        info_text += "Run `xarra init` to generate sample data\n\n"

    # Check ontology
    if ontology_path.exists():
        info_text += "## Semantic Layer: ✓\n\n"
        info_text += f"Ontology: `{ontology_path}`\n\n"
    else:
        info_text += "## Semantic Layer: ✗ Not built\n\n"

    # Check API keys
    info_text += "## API Keys\n\n"
    if os.getenv("OPENAI_API_KEY"):
        info_text += "- OpenAI: ✓ Configured\n"
    else:
        info_text += "- OpenAI: ✗ Not set\n"

    if os.getenv("ANTHROPIC_API_KEY"):
        info_text += "- Anthropic: ✓ Configured\n"
    else:
        info_text += "- Anthropic: ✗ Not set\n"

    console.print(Panel(Markdown(info_text), title="Xarra Status", border_style="cyan"))


if __name__ == "__main__":
    main()
