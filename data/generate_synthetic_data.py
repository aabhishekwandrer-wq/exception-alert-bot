"""
Synthetic Shipment/PO Data Generator
-------------------------------------
Generates a realistic purchase-order / shipment dataset that mimics an ERP
export, with a controlled percentage of rows containing exceptions:
  - Delivery delays
  - Quantity mismatches (received vs. ordered)
  - Price variances (invoiced vs. agreed unit price)

This gives the n8n exception-alert workflow real anomalies to detect,
and doubles as evidence in your portfolio that you can produce
defensible test data for a rules-based automation.

Usage:
    python generate_synthetic_data.py --rows 800 --anomaly-rate 0.18
"""

import argparse
import random
from datetime import timedelta

import pandas as pd
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)

SUPPLIERS = [
    "Nordwind Logistik GmbH", "BlueHarbor Freight", "Rheinland Components AG",
    "Pacific Textiles Ltd", "Anatolia Trading Co", "Nordic Parts Supply",
    "Ostsee Maritime Services", "Alpine Precision Manufacturing",
    "Danube Packaging Solutions", "Baltic Steel Works",
]

PRODUCT_CATEGORIES = [
    "Vehicle ID Tags", "RFID Modules", "Sensor Units", "Cable Assemblies",
    "Mounting Hardware", "Control Boards", "Housing Components", "Connectors",
]

CURRENCY = "EUR"


def generate_row(po_index: int, anomaly_rate: float) -> dict:
    order_date = fake.date_between(start_date="-120d", end_date="-30d")
    expected_delivery = order_date + timedelta(days=random.randint(10, 25))

    ordered_qty = random.randint(50, 2000)
    agreed_unit_price = round(random.uniform(2.5, 85.0), 2)

    # defaults: everything matches
    actual_delivery = expected_delivery
    received_qty = ordered_qty
    invoiced_unit_price = agreed_unit_price
    exception_type = "No Exception"

    is_anomaly = random.random() < anomaly_rate
    if is_anomaly:
        exception_type = random.choice(
            ["Delay", "Quantity Mismatch", "Price Variance", "Multiple"]
        )

        if exception_type in ("Delay", "Multiple"):
            actual_delivery = expected_delivery + timedelta(days=random.randint(3, 21))

        if exception_type in ("Quantity Mismatch", "Multiple"):
            variance_pct = random.choice([-0.25, -0.15, -0.08, 0.08, 0.15])
            received_qty = max(0, int(ordered_qty * (1 + variance_pct)))

        if exception_type in ("Price Variance", "Multiple"):
            variance_pct = random.choice([-0.12, -0.06, 0.06, 0.12, 0.20])
            invoiced_unit_price = round(agreed_unit_price * (1 + variance_pct), 2)

    return {
        "po_number": f"PO-{2026}{po_index:05d}",
        "supplier": random.choice(SUPPLIERS),
        "product_category": random.choice(PRODUCT_CATEGORIES),
        "order_date": order_date.isoformat(),
        "expected_delivery_date": expected_delivery.isoformat(),
        "actual_delivery_date": actual_delivery.isoformat(),
        "ordered_qty": ordered_qty,
        "received_qty": received_qty,
        "agreed_unit_price": agreed_unit_price,
        "invoiced_unit_price": invoiced_unit_price,
        "currency": CURRENCY,
        "injected_exception_type": exception_type,  # ground truth, for validating your n8n rules
    }


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic shipment/PO data")
    parser.add_argument("--rows", type=int, default=800, help="Number of PO/shipment rows")
    parser.add_argument("--anomaly-rate", type=float, default=0.18, help="Fraction of rows with an exception (0-1)")
    parser.add_argument("--out", type=str, default="sample_shipments.csv", help="Output CSV filename")
    args = parser.parse_args()

    rows = [generate_row(i + 1, args.anomaly_rate) for i in range(args.rows)]
    df = pd.DataFrame(rows)

    out_path = args.out
    df.to_csv(out_path, index=False)

    n_anomalies = (df["injected_exception_type"] != "No Exception").sum()
    print(f"Generated {len(df)} rows -> {out_path}")
    print(f"Injected exceptions: {n_anomalies} ({n_anomalies / len(df):.1%})")
    print(df["injected_exception_type"].value_counts())


if __name__ == "__main__":
    main()
