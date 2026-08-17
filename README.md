# Supply Chain Exception & Delay Alert Bot

## Problem
Operations and procurement teams often catch shipment delays, quantity
mismatches, and price variances too late — after invoices are paid or a
production line is already waiting on parts. This project automates that
detection: it continuously evaluates incoming PO/shipment records against
business rules and routes exceptions to the right channel by severity.

## What it does
1. Reads shipment/PO records (simulating an ERP export)
2. Evaluates each record against three rule types:
   - **Delivery delay** — actual vs. expected delivery date
   - **Quantity mismatch** — received vs. ordered quantity
   - **Price variance** — invoiced vs. agreed unit price
3. Assigns a severity score (Low / Medium / High) based on how far outside
   tolerance the exception is
4. Routes high-severity exceptions to an immediate Slack/email alert;
   logs everything else to a daily digest
5. Writes every processed record to an audit log

## Tech stack
- **n8n** — workflow orchestration, branching, notifications
- **Python (pandas, faker)** — synthetic test data generation
- **Google Sheets / Airtable** — data source + audit log
- **Slack / Gmail API** — alerting

## Repo structure
```
exception-alert-bot/
├── README.md
├── data/
│   ├── generate_synthetic_data.py   # synthetic PO/shipment generator
│   └── sample_shipments.csv         # 800 rows, ~18% with injected exceptions
├── workflows/
│   ├── exception_alert_workflow.json  # n8n workflow export
│   └── exception_rules.js             # standalone copy of the Code node logic
├── docs/
│   ├── architecture_diagram.png
│   └── demo.gif
└── requirements.txt
```

> **Note:** the Slack webhook URL in `exception_alert_workflow.json` has been
> replaced with a placeholder (`YOUR/WEBHOOK/URL`). Swap in your own Slack
> Incoming Webhook URL before running this workflow.

## Data
`data/sample_shipments.csv` contains 800 synthetic PO/shipment records with
a controlled ~18% exception rate across Delay, Quantity Mismatch, Price
Variance, and combined (Multiple) cases. The `injected_exception_type`
column is ground truth — used to validate that the n8n rule logic correctly
flags every anomaly with no false negatives.

Regenerate with different parameters:
```bash
python3 data/generate_synthetic_data.py --rows 800 --anomaly-rate 0.18 --out data/sample_shipments.csv
```

## Status
- [x] Synthetic dataset generated
- [x] n8n workflow built (Schedule Trigger → Google Sheets → Code node → IF → Slack + Audit Log)
- [x] Slack notification wired up (via Incoming Webhook + HTTP Request node)
- [x] Rule logic validated: 148/148 injected exceptions correctly detected, 0 false positives, 0 false negatives
- [x] Architecture diagram
- [x] n8n workflow exported (webhook redacted for public repo safety)
- [ ] Demo recording

## Known issue I solved
The HTTP Request node that posts to Slack replaces the item's `$json` with Slack's
API response once it runs — so chaining the audit-log node directly after it caused
every High-severity row to log as blank. Fixed by branching the IF node's True output
in parallel to both the Slack node *and* the audit-log node directly, so the log
always receives the original record data regardless of path.

## Why this project
Built to demonstrate rules-based process automation applied to a real
operational pain point from supply chain/procurement — connecting domain
expertise with n8n-based workflow automation as part of a pivot toward
digital transformation roles.
