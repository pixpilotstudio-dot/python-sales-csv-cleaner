# Sales CSV Cleaner & Automated Reporter

A standard-library Python 3 utility that turns messy sales CSV exports into clean, deduplicated data and a Markdown summary report.

## What It Fixes Automatically

- Strips whitespace and normalizes product and category capitalization.
- Skips duplicate order IDs and logs each skipped row.
- Converts ISO, `MM/DD/YYYY`, `YYYY/MM/DD`, and English month-name dates to `YYYY-MM-DD`.
- Parses nonnegative USD prices with optional dollar signs and thousands separators.
- Flags missing or invalid row data in the report.

## Quick Start

Requires Python 3.10+ and no third-party packages.

```bash
python3 sales_csv_cleaner.py raw_sales.csv --out-csv cleaned_sales.csv --out-report sales_report.md
```

On Windows, use `python` in place of `python3` if needed.

The included `raw_sales.csv` contains fictional sample data. The generated `cleaned_sales.csv` and `sales_report.md` show the result.

## Input Format

The CSV must have these headers, in any order

```csv
order_id,date,product,category,quantity,unit_price
```

Each row represents one order with one product. Order IDs are case-insensitive and the first valid row for an ID is retained. Quantities must be positive integers. Prices are interpreted as USD and rounded to cents. Slash dates use month/day/year unless the year is first. An empty category becomes `Uncategorized`.

The clean CSV adds a `line_total` column. The report includes revenue by category, top products, and the source line numbers of skipped rows. Existing output files at the specified paths are overwritten.

## Verified Sample Output

| Metric | Sample result |
| :--- | ---: |
| Valid Orders Processed | 5 |
| Total Units Sold | 11 |
| Total Revenue | $1,413.48 |
| Flagged Rows Skipped | 3 |

The sample flags duplicate `ORD-101`, invalid date `bad-date`, and invalid quantity `-1`.

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## Scope

This is a local CSV command-line tool. Excel workbooks can be exported to CSV first. Multi-line orders, multiple currencies, refunds, and locale-specific decimal separators require additional rules.
