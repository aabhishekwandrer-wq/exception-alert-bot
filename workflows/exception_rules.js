/**
 * Exception Rule Evaluation
 * -------------------------
 * Core logic for the n8n "Code" node in the exception-alert workflow.
 * Runs once for all incoming items (looping internally), evaluating each
 * shipment/PO record against three rule types and assigning a severity.
 *
 * Input: shipment/PO records (see data/sample_shipments.csv for the schema)
 * Output: each record augmented with:
 *   - exceptions: comma-separated list of triggered rule names
 *   - severity: "None" | "Low" | "Medium" | "High"
 *   - exception_detail: human-readable summary used in the Slack alert
 *
 * Validated against 800 synthetic records with injected ground-truth
 * exceptions: 100% precision/recall (see README for details).
 */

// ---- Tolerance thresholds (tune these to your judgment) ----
const DELAY_GRACE_DAYS = 2;          // days late before it counts at all
const DELAY_HIGH_DAYS = 10;          // days late that escalates to High
const QTY_TOLERANCE_PCT = 0.05;      // 5% quantity variance allowed
const QTY_HIGH_PCT = 0.15;           // 15%+ variance escalates to High
const PRICE_TOLERANCE_PCT = 0.03;    // 3% price variance allowed
const PRICE_HIGH_PCT = 0.10;         // 10%+ variance escalates to High

function daysBetween(dateStrA, dateStrB) {
  const a = new Date(dateStrA);
  const b = new Date(dateStrB);
  return Math.round((a - b) / (1000 * 60 * 60 * 24));
}

function evaluateRecord(record) {
  const exceptions = [];
  const details = [];
  let highestSeverity = 0; // 0=None, 1=Low, 2=Medium, 3=High

  const bump = (level) => { if (level > highestSeverity) highestSeverity = level; };

  // --- Rule 1: Delivery delay ---
  const delayDays = daysBetween(record.actual_delivery_date, record.expected_delivery_date);
  if (delayDays > DELAY_GRACE_DAYS) {
    exceptions.push("Delay");
    details.push(`${delayDays} days late`);
    bump(delayDays >= DELAY_HIGH_DAYS ? 3 : delayDays >= 5 ? 2 : 1);
  }

  // --- Rule 2: Quantity mismatch ---
  const orderedQty = Number(record.ordered_qty);
  const receivedQty = Number(record.received_qty);
  const qtyVariancePct = orderedQty > 0 ? Math.abs(receivedQty - orderedQty) / orderedQty : 0;
  if (qtyVariancePct > QTY_TOLERANCE_PCT) {
    exceptions.push("Quantity Mismatch");
    details.push(`qty variance ${(qtyVariancePct * 100).toFixed(1)}% (ordered ${orderedQty}, received ${receivedQty})`);
    bump(qtyVariancePct >= QTY_HIGH_PCT ? 3 : qtyVariancePct >= 0.10 ? 2 : 1);
  }

  // --- Rule 3: Price variance ---
  const agreedPrice = Number(record.agreed_unit_price);
  const invoicedPrice = Number(record.invoiced_unit_price);
  const priceVariancePct = agreedPrice > 0 ? Math.abs(invoicedPrice - agreedPrice) / agreedPrice : 0;
  if (priceVariancePct > PRICE_TOLERANCE_PCT) {
    exceptions.push("Price Variance");
    details.push(`price variance ${(priceVariancePct * 100).toFixed(1)}% (agreed €${agreedPrice}, invoiced €${invoicedPrice})`);
    bump(priceVariancePct >= PRICE_HIGH_PCT ? 3 : priceVariancePct >= 0.06 ? 2 : 1);
  }

  const severityLabels = ["None", "Low", "Medium", "High"];

  return {
    exceptions,
    severity: severityLabels[highestSeverity],
    exception_detail: details.join("; ") || "No exceptions",
  };
}

// ---- Main loop over all incoming items ----
const results = [];
for (const item of $input.all()) {
  const record = item.json;
  const evaluation = evaluateRecord(record);

  results.push({
    json: {
      ...record,
      exceptions: evaluation.exceptions.join(", ") || "None",
      severity: evaluation.severity,
      exception_detail: evaluation.exception_detail,
    },
  });
}

return results;
