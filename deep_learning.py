import numpy as np
import pandas as pd
from datetime import datetime, timedelta, timezone
from .gateways import route_payment, PaymentGatewayError
from .ledger import LedgerRecord

COLUMNS = [
    "transaction_id", "timestamp", "merchant_id", "customer_id", "amount",
    "gateway", "method", "status", "is_fraud", "chargeback", "tx_velocity",
    "processing_fee"
]


def generate_synthetic_payments(n=5000, seed=42):
    """Create reproducible synthetic transactions with a learnable fraud signal."""
    if n < 100:
        raise ValueError("Use at least 100 rows for a meaningful demo.")
    rng = np.random.default_rng(seed)
    base = datetime.now(timezone.utc) - timedelta(days=30)
    amounts = np.round(rng.lognormal(mean=3.5, sigma=0.9, size=n), 2)
    gateways = rng.choice(["stripe", "razorpay"], size=n)
    methods = rng.choice(["card", "upi"], size=n, p=[0.58, 0.42])
    merchants = rng.choice([f"M{i:03d}" for i in range(1, 31)], size=n)
    customers = rng.choice([f"C{i:05d}" for i in range(1, 801)], size=n)
    velocity = rng.poisson(1.8, size=n) + (amounts > 150).astype(int)
    # Synthetic target: deliberately correlated with large amount and high velocity.
    logits = -4.1 + 0.012 * amounts + 0.55 * velocity + (methods == "card") * 0.25
    probs = 1 / (1 + np.exp(-logits))
    fraud = rng.binomial(1, probs)
    chargeback = rng.binomial(1, np.clip(0.015 + 0.72 * fraud, 0, 0.95))
    timestamps = [base + timedelta(seconds=int(x)) for x in np.sort(rng.integers(0, 30*86400, size=n))]
    rows = []
    for i in range(n):
        gateway = gateways[i]
        method = methods[i]
        token = f"tok_{i:08d}" if method == "card" else f"upi_demo_{i:08d}"
        try:
            result = route_payment(gateway, method, amounts[i], token)
            status = result["status"]
        except PaymentGatewayError:
            status = "DECLINED"
        fee_rate = 0.019 if gateway == "stripe" else 0.018
        fee = round(float(amounts[i]) * fee_rate + (1.5 if method == "upi" else 2.0), 2)
        record = LedgerRecord(
            f"TX{i:08d}", timestamps[i].isoformat(), merchants[i], customers[i],
            amounts[i], gateway, method, status, fraud[i], chargeback[i]
        )
        row = record.to_dict()
        row.update({"tx_velocity": int(velocity[i]), "processing_fee": fee})
        rows.append(row)
    return pd.DataFrame(rows, columns=COLUMNS)
