# Monetary Rounding Evidence Lab

**A cent is not a rounding explanation.** Independent AI-assisted synthetic technical demonstration for forensic financial data assurance, not a client deployment.

A reconciliation difference can be legitimate if each line is rounded separately while the batch rounds an unrounded total. Conversely, exact equality or a fixed tolerance can hide offsetting reporting discrepancies. This workbench distinguishes mathematical possibility from support by supplied reference evidence. It does not approve an invoice, detect intent or authorize posting.

## Run locally

Python 3.12; no external API, database, client data or hosted model required. Install the three pinned packages into a virtual environment (pre-download wheels if fully offline).

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Unix: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python rounding.py > benchmark.json
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Select a scenario, seed and case; load synthetic evidence, edit the batch and line values, recompute and export a CSV review. Source endpoints may be blank (both) or inclusive integers. Expected inventory keys are a separate input. The API documentation is at `/docs`. No network access beyond the local browser/API is needed at runtime.

## Design and method

```
Fictional source ledger -> independent Decimal oracle -> displayed cents and reference bounds
  -> FastAPI request validation -> integer evidence intersection / inventory check
  -> candidate sum interval + explicit witness + decision -> browser review / CSV
Separate repeated simulation -> benchmark.json -> benchmark dashboard
```

All values are nonnegative and represent one declared two-decimal currency. One tick is 1/100 cent (1/10,000 currency unit). For nonnegative half-up rounding, a displayed integer cent c corresponds to integer ticks [max(0, 100c−50), 100c+49]. The upper bound uses 49, not 50: the positive half-cent rounds up. For a line with independent inclusive source range [l,h], intersect its rounding cell with [l,h]. Without a source range use the rounding cell but mark independent support absent.

Since each remaining interval contains contiguous integers and lines are assumed independent, the Minkowski sum is exactly [sum of lows, sum of highs]. Intersect this sum with the reported batch cell. A nonempty intersection is a feasible integer witness. For a target sum T choose all line lows, then allocate T−sum(lows) across available interval widths; the returned witness is reproducible but is **not** an observation of actual amounts.

- HOLD_INVENTORY: declared keys missing or unexpected; no feasibility claim.
- CONTRADICTION: a line intersection is empty or the candidate sum cannot round to the reported total.
- HOLD_REFERENCE: possibility exists but some reference is absent or some allowed source assignments do not support the reported values.
- SUPPORTED: all supplied independent reference intervals lie inside their line cells AND the entire reference sum interval lies inside the batch cell. Conditional on complete, accurate inventory, rounding rule, grid and independent honest source evidence. Not an authorization.

Duplicate keys, missing endpoint pairs, reversed intervals, fractional values, negative amounts and overly large input are rejected. The independent Decimal oracle generates ground truth, and a brute-force enumeration checks feasibility and universal support on small random problems. CSV quotes formula-like keys. No files uploaded or stored by the app.

### Example
Two lines of 50 ticks each independently round to one cent; the batch of 100 ticks rounds to one cent, not two.

```sh
curl -X POST http://127.0.0.1:8000/api/reconcile -H 'Content-Type: application/json' -d '{"batch_cents":1,"expected_keys":["A","B"],"lines":[{"key":"A","cents":1,"low":50,"high":50},{"key":"B","cents":1,"low":50,"high":50}]}'
```

Expected: SUPPORTED, displayed sum 2 cents, batch delta −1 cent, feasible witness [50,50]. The exact sum rule fails; the evidence supports the declared rounding semantics.

## Reproducible benchmark

40 paired random seeds × 100 base batches × 7 evidence scenarios = **28,000 scenario-batches**, 345,601 submitted scenario-line rows (not independent invoice observations). Each scenario reuses the same base batch within seed/case. Three to 22 line amounts per batch. Truth is explicit Decimal half-up before injection, not inferred from the tested gate. A pass for the fixed tolerance rule means absolute displayed-sum delta at most one cent; a pass for the evidence rule means SUPPORTED. HOLD is referral, not a conclusion of error.

| Scenario (4,000 each) | Correct ground truth | Exact pass | ±1 cent pass | Feasible | Supported |
|---|---:|---:|---:|---:|---:|
| Valid rounding | 4,000 | 1,536 | 3,441 | 4,000 | 4,000 |
| Batch cent discrepancy | 0 | 1,044 | 2,837 | 0 | 0 |
| Offsetting line discrepancies | 0 | 1,536 | 3,441 | 0 | 0 |
| No independent reference | 4,000 | 1,536 | 3,441 | 4,000 | 0 |
| Uncertain source intervals | 4,000 | 1,536 | 3,441 | 4,000 | 0 |
| Shared inaccurate reference | 0 | 1,536 | 3,441 | 4,000 | 4,000 |
| Missing line inventory | 0 | 0 | 0 | unknown (4,000 holds) | 0 |

With valid independent exact sources, evidence rejects all injected cent/offset errors and supports all valid batches. Fixed tolerance held 559 valid batches and missed 2,837 shifted-batch and 3,441 offsetting-line discrepancies. **The evidence gate supports all 4,000 shared-error cases**: trusted source accuracy cannot be established by arithmetic alone. An absence of independent exact source values leads to appropriately conservative referral for these ranges. Rates are conditional on the deliberately constructed synthetic scenarios, not estimates of incidence, fraud or expected real-world error. Machine learning is unnecessary here; the deterministic proof is exact for the declared model.

## Validation and limitations

33 unit/API tests (including independent decimal boundary checks and 300 exhaustive small interval problems), benchmark regeneration, JS syntax check and static/API integration checks. Interactive browser/device rendering was not independently tested. Source-key provenance, input completeness and independence are assumptions; a common-mode erroneous source can pass. Do not use for negative/credit amounts, different minor units, ties-to-even, currency conversion, correlated amounts, split tax rules, FX valuation or real-world statutory/accounting policy without adapting and independently validating the model. No auth/persistence/workflow approval, source signatures, invoicing or banking integration. This is a local demonstrator, not production audit assurance. Add independent source acquisition, reconciliation-policy ownership, role-based access, audit history, security review and a human evidence review before considering operational use.

Public portfolio demonstration. No license grant or commercial reuse permission is asserted.
