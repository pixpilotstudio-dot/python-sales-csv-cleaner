#!/usr/bin/env python3
"""Clean messy sales CSV exports and generate a summary report.

Zero external dependencies (Python 3 standard library only).
Handles:
- Leading/trailing whitespace and inconsistent casing
- Duplicate order IDs
- Mixed date formats (YYYY-MM-DD, MM/DD/YYYY, YYYY/MM/DD, Mon DD, YYYY)
- Currency symbols, commas, and stray spaces in numeric fields
- Missing, invalid, or malformed rows (flagged in an anomalies section)

Usage:
    python3 sales_csv_cleaner.py input.csv --out-csv cleaned.csv --out-report report.md
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import re

DATE_FORMATS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%Y/%m/%d",
    "%m-%d-%Y",
    "%b %d, %Y",
    "%B %d, %Y",
)


def parse_date(raw: str) -> str | None:
    """Normalize supported date strings to ISO YYYY-MM-DD."""
    text = raw.strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def parse_money(raw: str) -> Decimal | None:
    """Parse nonnegative USD amounts into exact cents."""
    cleaned = raw.strip().replace(" ", "")
    if not re.fullmatch(r"\$?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", cleaned):
        return None
    try:
        return Decimal(cleaned.replace("$", "").replace(",", "")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    except InvalidOperation:
        return None


def parse_int(raw: str) -> int | None:
    """Parse positive integer quantities."""
    cleaned = raw.strip().replace(",", "")
    if not cleaned:
        return None
    try:
        value = int(cleaned)
        return value if value > 0 else None
    except ValueError:
        return None


def clean_sales_csv(input_path: Path) -> tuple[list[dict[str, str]], list[str]]:
    """Read, deduplicate, and normalize rows from a messy sales CSV."""
    cleaned_rows: list[dict[str, str]] = []
    anomalies: list[str] = []
    seen_orders: set[str] = set()

    with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"order_id", "date", "product", "category", "quantity", "unit_price"}
        headers = [h.strip().lower() for h in (reader.fieldnames or [])]
        if len(set(headers)) != len(headers):
            raise ValueError("CSV contains duplicate column names.")
        if missing := required - set(headers):
            raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))
        for raw_row in reader:
            line_num = reader.line_num
            if None in raw_row:
                anomalies.append(f"Line {line_num}: Extra unaligned columns (skipped)")
                continue

            row = {
                k.strip().lower(): (v.strip() if isinstance(v, str) else "")
                for k, v in raw_row.items()
                if k is not None
            }

            order_id = row.get("order_id", "").upper()
            if not order_id:
                anomalies.append(f"Line {line_num}: Missing order_id (skipped)")
                continue

            if order_id in seen_orders:
                anomalies.append(f"Line {line_num}: Duplicate order_id '{order_id}' (skipped)")
                continue

            iso_date = parse_date(row.get("date", ""))
            if not iso_date:
                anomalies.append(
                    f"Line {line_num} ({order_id}): Invalid date '{row.get('date', '')}' (skipped)"
                )
                continue

            product = " ".join(row.get("product", "").split()).title()
            category = " ".join(row.get("category", "").split()).title() or "Uncategorized"
            quantity = parse_int(row.get("quantity", ""))
            unit_price = parse_money(row.get("unit_price", ""))

            if not product:
                anomalies.append(f"Line {line_num} ({order_id}): Missing product (skipped)")
                continue
            if quantity is None:
                anomalies.append(
                    f"Line {line_num} ({order_id}): Invalid quantity '{row.get('quantity', '')}' (skipped)"
                )
                continue
            if unit_price is None:
                anomalies.append(
                    f"Line {line_num} ({order_id}): Invalid unit_price '{row.get('unit_price', '')}' (skipped)"
                )
                continue

            line_total = quantity * unit_price
            seen_orders.add(order_id)
            cleaned_rows.append(
                {
                    "order_id": order_id,
                    "date": iso_date,
                    "product": product,
                    "category": category,
                    "quantity": str(quantity),
                    "unit_price": f"{unit_price:.2f}",
                    "line_total": f"{line_total:.2f}",
                }
            )

    cleaned_rows.sort(key=lambda r: (r["date"], r["order_id"]))
    return cleaned_rows, anomalies


def write_cleaned_csv(rows: list[dict[str, str]], output_path: Path) -> None:
    """Write normalized rows to a clean UTF-8 CSV."""
    fieldnames = ["order_id", "date", "product", "category", "quantity", "unit_price", "line_total"]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_markdown_report(rows: list[dict[str, str]], anomalies: list[str], source_name: str) -> str:
    """Generate a concise Markdown summary report from cleaned sales rows."""
    total_revenue = sum((Decimal(r["line_total"]) for r in rows), Decimal(0))
    total_units = sum(int(r["quantity"]) for r in rows)

    revenue_by_category: dict[str, Decimal] = defaultdict(Decimal)
    revenue_by_product: dict[str, Decimal] = defaultdict(Decimal)
    for r in rows:
        amount = Decimal(r["line_total"])
        revenue_by_category[r["category"]] += amount
        revenue_by_product[r["product"]] += amount

    top_categories = sorted(revenue_by_category.items(), key=lambda x: x[1], reverse=True)
    top_products = sorted(revenue_by_product.items(), key=lambda x: x[1], reverse=True)[:5]

    lines = [
        f"# Sales Summary Report ({source_name})",
        "",
        f"- **Valid Orders Processed:** {len(rows)}",
        f"- **Total Units Sold:** {total_units:,}",
        f"- **Total Revenue:** ${total_revenue:,.2f}",
        f"- **Flagged Rows Skipped:** {len(anomalies)}",
        "",
        "## Revenue by Category",
        "",
        "| Category | Revenue | Share |",
        "| :--- | ---: | ---: |",
    ]

    for category, amount in top_categories:
        share = (amount / total_revenue * 100) if total_revenue else Decimal(0)
        lines.append(f"| {category} | ${amount:,.2f} | {share:.1f}% |")

    lines.extend(
        [
            "",
            "## Top Products",
            "",
            "| Product | Revenue |",
            "| :--- | ---: |",
        ]
    )
    for product, amount in top_products:
        lines.append(f"| {product} | ${amount:,.2f} |")

    if anomalies:
        lines.extend(["", "## Flagged Data Anomalies", ""])
        for item in anomalies:
            lines.append(f"- {item}")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean messy sales CSVs and output a summary report.")
    parser.add_argument("input_csv", type=Path, help="Path to the raw messy CSV file.")
    parser.add_argument(
        "--out-csv",
        type=Path,
        default=Path("cleaned_sales.csv"),
        help="Destination path for the cleaned CSV (default: cleaned_sales.csv).",
    )
    parser.add_argument(
        "--out-report",
        type=Path,
        default=Path("sales_report.md"),
        help="Destination path for the Markdown summary report (default: sales_report.md).",
    )
    args = parser.parse_args()

    paths = [args.input_csv.resolve(), args.out_csv.resolve(), args.out_report.resolve()]
    if len(set(paths)) != len(paths):
        parser.error("Input, cleaned CSV, and report must be distinct paths.")
    try:
        cleaned_rows, anomalies = clean_sales_csv(args.input_csv)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
    write_cleaned_csv(cleaned_rows, args.out_csv)

    report_text = build_markdown_report(cleaned_rows, anomalies, args.input_csv.name)
    args.out_report.parent.mkdir(parents=True, exist_ok=True)
    args.out_report.write_text(report_text, encoding="utf-8")

    print(f"Cleaned {len(cleaned_rows)} orders -> {args.out_csv}")
    print(f"Flagged {len(anomalies)} anomalies -> {args.out_report}")


if __name__ == "__main__":
    main()
