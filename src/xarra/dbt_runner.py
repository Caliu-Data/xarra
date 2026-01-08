"""
dbt runner for DuckDB backend.

Compiles and runs dbt models against DuckDB database.
"""

import subprocess
import os
from pathlib import Path
from rich.console import Console

console = Console()


def run_dbt_pipeline(db_path: str = "data/sap_b1.duckdb") -> None:
    """
    Run dbt pipeline.

    Args:
        db_path: Path to DuckDB database
    """
    dbt_dir = Path("dbt_project")

    if not dbt_dir.exists():
        raise FileNotFoundError(f"dbt project directory not found: {dbt_dir}")

    # Set environment variable for dbt profile
    env = os.environ.copy()
    env["DBT_DB_PATH"] = str(Path(db_path).absolute())

    # Create profiles.yml for DuckDB
    profiles_content = f"""
sap_b1:
  outputs:
    dev:
      type: duckdb
      path: {Path(db_path).absolute()}
      schema: main
      threads: 4
  target: dev
"""

    profiles_path = dbt_dir / "profiles.yml"
    with open(profiles_path, "w") as f:
        f.write(profiles_content)

    console.print(f"  • Created dbt profile for DuckDB: [cyan]{db_path}[/cyan]")

    # Run dbt deps (if needed)
    try:
        subprocess.run(
            ["dbt", "deps"],
            cwd=dbt_dir,
            check=False,
            capture_output=True,
            env=env,
        )
    except:
        pass  # deps might not be needed

    # Run dbt compile
    console.print("  • Compiling dbt models...")
    result = subprocess.run(
        ["dbt", "compile", "--profiles-dir", "."],
        cwd=dbt_dir,
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )

    if result.returncode != 0:
        console.print(f"[yellow]Warning: dbt compile had issues[/yellow]")
        console.print(f"[dim]{result.stderr}[/dim]")

    # Run dbt build (run + test)
    console.print("  • Building dbt models...")
    result = subprocess.run(
        ["dbt", "build", "--profiles-dir", "."],
        cwd=dbt_dir,
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )

    if result.returncode == 0:
        console.print("  • [green]✓ dbt models built successfully[/green]")
    else:
        console.print(f"[yellow]Warning: dbt build had issues[/yellow]")
        if "ERROR" in result.stdout or "ERROR" in result.stderr:
            console.print(f"[dim]{result.stderr}[/dim]")
        # Continue anyway - manifest should still be generated
