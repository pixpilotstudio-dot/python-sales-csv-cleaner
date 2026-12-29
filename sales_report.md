# Sales Summary Report (raw_sales.csv)

- **Valid Orders Processed:** 5
- **Total Units Sold:** 11
- **Total Revenue:** $1,413.48
- **Flagged Rows Skipped:** 3

## Revenue by Category

| Category | Revenue | Share |
| :--- | ---: | ---: |
| Furniture | $705.00 | 49.9% |
| Electronics | $408.48 | 28.9% |
| Accessories | $300.00 | 21.2% |

## Top Products

| Product | Revenue |
| :--- | ---: |
| Standing Desk | $599.00 |
| Desk Lamp | $300.00 |
| Wireless Headphones | $259.98 |
| Usb Hub | $148.50 |
| Monitor Stand | $106.00 |

## Flagged Data Anomalies

- Line 7: Duplicate order_id 'ORD-101' (skipped)
- Line 8 (ORD-106): Invalid date 'bad-date' (skipped)
- Line 9 (ORD-107): Invalid quantity '-1' (skipped)
