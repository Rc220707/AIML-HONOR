# Multi-Gateway Payment Orchestration, Risk Scoring & Distributed Fraud Pipeline

A runnable educational implementation of **Assignment 01** from the Advanced Python for Machine Learning project compendium.

It demonstrates:
- Abstract Factory + Strategy payment routing for Stripe/Razorpay-style gateways and Card/UPI methods (mock/simulated; no real money is moved).
- Custom `PaymentGatewayError`, `__slots__` transaction ledger records, JSON/CSV context-manager audit writers.
- Pandas reconciliation using `.pipe()`, `.assign()`, and `.merge()` with merchant chargeback ratios.
- Patsy formula design matrices, statsmodels Logit inference, and a leak-free scikit-learn `ColumnTransformer` pipeline.
- NumPy sliding-window z-scores, irregular volume bars via `np.add.reduceat`, and optional Numba acceleration.
- Structured NumPy records, `np.memmap`, compressed HDF5 persistence, Numba timestamp range lookup.
- Optional PySpark window aggregation and optional PyTorch/Keras model examples.

> **Important:** This is a simulation for coursework. Gateway adapters are mock adapters. Never put real card numbers, CVVs, UPI PINs, API keys, or personal payment data in this repository.

## 1. Setup

Python 3.10–3.12 recommended.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Optional components:
```bash
pip install -r requirements-optional.txt
```
PySpark, TensorFlow, and PyTorch can be large; install only what you need. The core workflow does not require them.

## 2. Run the complete demo

```bash
python main.py --rows 5000 --output artifacts
```

This creates synthetic payments, routes payments, writes audit files, trains/evaluates fraud models, computes NumPy features, persists memmap/HDF5 data, and saves plots/metrics in `artifacts/`.

To run tests:
```bash
pytest -q
```

## 3. Project structure

```text
payment_fraud_pipeline/
├── main.py
├── requirements.txt
├── requirements-optional.txt
├── src/payment_fraud/
│   ├── __init__.py
│   ├── gateways.py
│   ├── ledger.py
│   ├── data.py
│   ├── reconciliation.py
│   ├── modeling.py
│   ├── numerical.py
│   ├── storage.py
│   ├── visualization.py
│   └── distributed.py
├── tests/
│   ├── test_gateways.py
│   └── test_reconciliation.py
└── artifacts/  # generated when you run the demo
```

## 4. Expected output

The script prints transaction counts, reconciliation results, model metrics, and storage status. The `artifacts/` directory contains:
- `payments.csv`, `audit.jsonl`, `reconciliation.csv`
- `fraud_metrics.json`, `roc_pr_curves.png`, `processing_fees.png`
- `transactions.dat`, `transactions.h5`, `volume_bars.csv`

## 5. Notes for your viva

- The gateway factory chooses a gateway adapter; a strategy chooses the payment method.
- A transaction is marked as simulated success/failure. No external gateway is contacted.
- Model features are split before preprocessing; the `ColumnTransformer` is inside an sklearn `Pipeline` to avoid preprocessing leakage.
- Statsmodels Logit is used for interpretable coefficient/p-value inference. sklearn is used for predictive evaluation.
- The dataset is synthetic, and its metrics are not evidence of real-world fraud performance.
- The PySpark module is optional and designed to run on a Parquet export; the core demo runs locally with Pandas.
