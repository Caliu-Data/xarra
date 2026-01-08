"""
Generate synthetic SAP Business One data using Faker.

Creates realistic sample data for:
- OCRD (Customers)
- OINV (Invoice Headers)
- INV1 (Invoice Lines)
- OITM (Products)
"""

import duckdb
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from faker import Faker
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


class SAPDataGenerator:
    """Generate synthetic SAP B1 data."""

    def __init__(self, db_path: str = "data/sap_b1.duckdb", seed: int = 42):
        """
        Initialize data generator.

        Args:
            db_path: Path to DuckDB database file
            seed: Random seed for reproducibility
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.fake = Faker()
        Faker.seed(seed)
        random.seed(seed)
        self.conn = duckdb.connect(str(self.db_path))

    def generate_all(
        self,
        num_customers: int = 100,
        num_products: int = 50,
        num_invoices: int = 500,
    ) -> None:
        """
        Generate all SAP B1 tables.

        Args:
            num_customers: Number of customers to generate
            num_products: Number of products to generate
            num_invoices: Number of invoices to generate
        """
        console.print("\n[bold cyan]🚀 Generating SAP Business One Sample Data[/bold cyan]\n")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Creating database schema...", total=4)

            self._create_schema()
            progress.update(task, advance=1, description="✓ Schema created")

            self._generate_customers(num_customers)
            progress.update(task, advance=1, description="✓ Customers generated")

            self._generate_products(num_products)
            progress.update(task, advance=1, description="✓ Products generated")

            self._generate_invoices(num_invoices, num_customers, num_products)
            progress.update(task, advance=1, description="✓ Invoices generated")

        self._print_summary()

    def _create_schema(self) -> None:
        """Create SAP B1 database schema."""
        # OCRD - Business Partners (Customers)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS OCRD (
                CardCode VARCHAR(15) PRIMARY KEY,
                CardName VARCHAR(100) NOT NULL,
                CardType VARCHAR(1) NOT NULL DEFAULT 'C',
                GroupCode INTEGER,
                Currency VARCHAR(3) DEFAULT 'EUR',
                Country VARCHAR(3),
                MailCity VARCHAR(100),
                MailZipCode VARCHAR(20),
                Phone1 VARCHAR(20),
                EmailAddress VARCHAR(100),
                CmpPrivate VARCHAR(1) DEFAULT 'C',
                ValidFor VARCHAR(1) DEFAULT 'Y',
                CreateDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UpdateDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # OITM - Item Master Data (Products)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS OITM (
                ItemCode VARCHAR(20) PRIMARY KEY,
                ItemName VARCHAR(100) NOT NULL,
                FrgnName VARCHAR(100),
                ItmsGrpCod INTEGER,
                PrchseItem VARCHAR(1) DEFAULT 'Y',
                SellItem VARCHAR(1) DEFAULT 'Y',
                InvntItem VARCHAR(1) DEFAULT 'Y',
                OnHand DECIMAL(19,6) DEFAULT 0,
                validFor VARCHAR(1) DEFAULT 'Y',
                CreateDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UpdateDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # OINV - Sales Invoice Header
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS OINV (
                DocEntry INTEGER PRIMARY KEY,
                DocNum INTEGER UNIQUE NOT NULL,
                CardCode VARCHAR(15) NOT NULL,
                DocDate DATE NOT NULL,
                DocDueDate DATE NOT NULL,
                TaxDate DATE NOT NULL,
                DocTotal DECIMAL(19,6) NOT NULL,
                DocCur VARCHAR(3) DEFAULT 'EUR',
                DocRate DECIMAL(19,6) DEFAULT 1.0,
                Comments VARCHAR(254),
                Cancelled VARCHAR(1) DEFAULT 'N',
                DocStatus VARCHAR(1) DEFAULT 'C',
                CreateDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UpdateDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (CardCode) REFERENCES OCRD(CardCode)
            )
        """)

        # INV1 - Sales Invoice Lines
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS INV1 (
                DocEntry INTEGER NOT NULL,
                LineNum INTEGER NOT NULL,
                ItemCode VARCHAR(20),
                Dscription VARCHAR(200),
                Quantity DECIMAL(19,6) NOT NULL,
                Price DECIMAL(19,6) NOT NULL,
                LineTotal DECIMAL(19,6) NOT NULL,
                Currency VARCHAR(3) DEFAULT 'EUR',
                Rate DECIMAL(19,6) DEFAULT 1.0,
                TaxCode VARCHAR(10) DEFAULT 'VAT19',
                VatSum DECIMAL(19,6),
                WhsCode VARCHAR(10) DEFAULT 'WH01',
                PRIMARY KEY (DocEntry, LineNum),
                FOREIGN KEY (DocEntry) REFERENCES OINV(DocEntry),
                FOREIGN KEY (ItemCode) REFERENCES OITM(ItemCode)
            )
        """)

    def _generate_customers(self, num_customers: int) -> None:
        """Generate customer data."""
        customers = []
        countries = ["DE", "FR", "UK", "IT", "ES", "NL", "BE", "AT", "CH", "PL"]
        customer_groups = [100, 101, 102, 200, 201, 300]  # Enterprise, SMB, Other

        for i in range(num_customers):
            card_code = f"C{i+1:05d}"
            country = random.choice(countries)
            self.fake = Faker(self._get_locale(country))

            customers.append({
                "CardCode": card_code,
                "CardName": self.fake.company(),
                "CardType": "C",
                "GroupCode": random.choice(customer_groups),
                "Currency": "EUR",
                "Country": country,
                "MailCity": self.fake.city(),
                "MailZipCode": self.fake.postcode(),
                "Phone1": self.fake.phone_number(),
                "EmailAddress": self.fake.company_email(),
                "CmpPrivate": "C",
                "ValidFor": "Y",
                "CreateDate": self.fake.date_time_between(start_date="-2y", end_date="-1y"),
                "UpdateDate": self.fake.date_time_between(start_date="-1y", end_date="now"),
            })

        self.conn.executemany(
            """
            INSERT INTO OCRD VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [tuple(c.values()) for c in customers]
        )

    def _generate_products(self, num_products: int) -> None:
        """Generate product data."""
        products = []
        product_groups = [100, 101, 102, 103, 104]  # Different product categories
        product_categories = [
            "Software License",
            "Hardware Device",
            "Cloud Service",
            "Consulting Hour",
            "Support Package",
            "Training Module",
        ]

        for i in range(num_products):
            item_code = f"P{i+1:05d}"
            category = random.choice(product_categories)

            products.append({
                "ItemCode": item_code,
                "ItemName": f"{category} - {self.fake.catch_phrase()}",
                "FrgnName": self.fake.catch_phrase(),
                "ItmsGrpCod": random.choice(product_groups),
                "PrchseItem": "Y",
                "SellItem": "Y",
                "InvntItem": random.choice(["Y", "N"]),
                "OnHand": random.uniform(0, 1000) if random.choice([True, False]) else 0,
                "validFor": "Y",
                "CreateDate": self.fake.date_time_between(start_date="-2y", end_date="-1y"),
                "UpdateDate": self.fake.date_time_between(start_date="-1y", end_date="now"),
            })

        self.conn.executemany(
            """
            INSERT INTO OITM VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [tuple(p.values()) for p in products]
        )

    def _generate_invoices(
        self, num_invoices: int, num_customers: int, num_products: int
    ) -> None:
        """Generate invoice headers and lines."""
        customers = [f"C{i+1:05d}" for i in range(num_customers)]
        products = [f"P{i+1:05d}" for i in range(num_products)]

        for doc_entry in range(1, num_invoices + 1):
            # Generate invoice header
            card_code = random.choice(customers)
            doc_date = self.fake.date_between(start_date="-1y", end_date="today")
            doc_due_date = doc_date + timedelta(days=random.choice([30, 60, 90]))

            # Generate 1-5 line items per invoice
            num_lines = random.randint(1, 5)
            invoice_total = 0
            lines = []

            for line_num in range(num_lines):
                item_code = random.choice(products)
                quantity = random.uniform(1, 100)
                price = random.uniform(10, 1000)
                line_total = quantity * price
                vat_sum = line_total * 0.19  # 19% VAT
                invoice_total += line_total

                lines.append({
                    "DocEntry": doc_entry,
                    "LineNum": line_num,
                    "ItemCode": item_code,
                    "Dscription": self.fake.sentence(nb_words=6),
                    "Quantity": quantity,
                    "Price": price,
                    "LineTotal": line_total,
                    "Currency": "EUR",
                    "Rate": 1.0,
                    "TaxCode": "VAT19",
                    "VatSum": vat_sum,
                    "WhsCode": random.choice(["WH01", "WH02", "WH03"]),
                })

            # Insert invoice header
            self.conn.execute(
                """
                INSERT INTO OINV VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc_entry,
                    doc_entry,  # DocNum = DocEntry for simplicity
                    card_code,
                    doc_date,
                    doc_due_date,
                    doc_date,  # TaxDate = DocDate
                    invoice_total,
                    "EUR",
                    1.0,
                    self.fake.sentence() if random.random() > 0.7 else None,
                    random.choice(["N", "N", "N", "N", "Y"]),  # 20% cancelled
                    "C",
                    self.fake.date_time_between(start_date=doc_date, end_date="now"),
                    self.fake.date_time_between(start_date=doc_date, end_date="now"),
                ),
            )

            # Insert invoice lines
            self.conn.executemany(
                """
                INSERT INTO INV1 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [tuple(line.values()) for line in lines]
            )

    def _get_locale(self, country: str) -> str:
        """Get Faker locale for country code."""
        locale_map = {
            "DE": "de_DE",
            "FR": "fr_FR",
            "UK": "en_GB",
            "IT": "it_IT",
            "ES": "es_ES",
            "NL": "nl_NL",
            "BE": "nl_BE",
            "AT": "de_AT",
            "CH": "de_CH",
            "PL": "pl_PL",
        }
        return locale_map.get(country, "en_US")

    def _print_summary(self) -> None:
        """Print data generation summary."""
        stats = {
            "Customers": self.conn.execute("SELECT COUNT(*) FROM OCRD").fetchone()[0],
            "Products": self.conn.execute("SELECT COUNT(*) FROM OITM").fetchone()[0],
            "Invoices": self.conn.execute("SELECT COUNT(*) FROM OINV").fetchone()[0],
            "Invoice Lines": self.conn.execute("SELECT COUNT(*) FROM INV1").fetchone()[0],
        }

        console.print("\n[bold green]✓ Data Generation Complete![/bold green]\n")
        console.print("[bold]Summary:[/bold]")
        for entity, count in stats.items():
            console.print(f"  • {entity}: [cyan]{count:,}[/cyan]")

        total_revenue = self.conn.execute(
            "SELECT SUM(DocTotal) FROM OINV WHERE Cancelled = 'N'"
        ).fetchone()[0]
        console.print(f"  • Total Revenue: [green]€{total_revenue:,.2f}[/green]\n")

    def close(self) -> None:
        """Close database connection."""
        self.conn.close()


def generate_sample_data(
    db_path: str = "data/sap_b1.duckdb",
    num_customers: int = 100,
    num_products: int = 50,
    num_invoices: int = 500,
) -> None:
    """
    Generate sample SAP B1 data.

    Args:
        db_path: Path to DuckDB database
        num_customers: Number of customers
        num_products: Number of products
        num_invoices: Number of invoices
    """
    generator = SAPDataGenerator(db_path=db_path)
    try:
        generator.generate_all(
            num_customers=num_customers,
            num_products=num_products,
            num_invoices=num_invoices,
        )
    finally:
        generator.close()
