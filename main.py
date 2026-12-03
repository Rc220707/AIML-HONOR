import argparse
import json
from pathlib import Path
import pandas as pd

from src.payment_fraud.data import generate_synthetic_payments
from src.payment_fraud.ledger import JsonAuditWriter, CsvAuditWriter
from src.payment_fraud.reconciliation import reconcile_payments
from src.payment_fraud.modeling import train_fraud_model
from src.payment_fraud.numerical import sliding_window_zscore, volume_bars, velocity_decay_score, NUMBA_AVAILABLE
from src.payment_fraud.storage import persist_transactions, binary_timestamp_range
from src.payment_fraud.visualization import save_fee_distribution


def main():
    parser = argparse.ArgumentParser(description="Simulated multi-gateway fraud analytics pipeline")
    parser.add_argument("--rows", type=int, default=5000)
    parser.add_argument("--output", type=str, default="artifacts")
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    print("[1/7] Generating synthetic payments and routing through mock gateways...")
    payments = generate_synthetic_payments(args.rows)
    payments.to_csv(out / "payments.csv", index=False)

    print("[2/7] Writing JSONL and CSV audit ledgers...")
    with JsonAuditWriter(out / "audit.jsonl") as writer:
        for row in payments.to_dict(orient="records"):
            class _Record:
                def __init__(self, data):
                    self.__dict__.update(data)
                def to_dict(self):
                    return self.__dict__
            writer.write(_Record(row))
    with CsvAuditWriter(out / "ledger_audit.csv", payments.columns) as writer:
        for row in payments.to_dict(orient="records"):
            class _Record:
                def __init__(self, data):
                    self.__dict__.update(data)
                def to_dict(self):
                    return self.__dict__
            writer.write(_Record(row))

    print("[3/7] Running Pandas merchant reconciliation...")
    reconciliation = reconcile_payments(payments)
    reconciliation.to_csv(out / "reconciliation.csv", index=False)

    print("[4/7] Training sklearn fraud model and statsmodels inference...")
    model, metrics, statsmodels_status = train_fraud_model(payments, out)
    (out / "fraud_metrics.json").write_text(
        json.dumps({"metrics": metrics, "statsmodels": statsmodels_status}, indent=2),
        encoding="utf-8"
    )

    print("[5/7] Computing NumPy / Numba features...")
    zscores = sliding_window_zscore(payments["amount"].to_numpy(), window=20)
    bars = volume_bars(payments["amount"].to_numpy(), target_volume=1000)
    decay = velocity_decay_score(payments["tx_velocity"].to_numpy(dtype=float), 0.15)
    pd.DataFrame({"amount": payments["amount"], "sliding_zscore": zscores,
                  "velocity_decay_score": decay}).to_csv(out / "numerical_features.csv", index=False)
    pd.DataFrame({"volume_bar_total": bars}).to_csv(out / "volume_bars.csv", index=False)

    print("[6/7] Persisting structured records to memmap and HDF5...")
    mmap_path, h5_path, records = persist_transactions(payments, out)
    sorted_records = records.copy()
    sorted_records.sort(order="timestamp_ns")
    start, end = int(sorted_records["timestamp_ns"][0]), int(sorted_records["timestamp_ns"][-1])
    left, right = binary_timestamp_range(sorted_records, start, end)

    print("[7/7] Saving plots and summary...")
    save_fee_distribution(payments, out)
    summary = {
        "rows": len(payments),
        "successful": int((payments.status == "SUCCESS").sum()),
        "declined": int((payments.status == "DECLINED").sum()),
        "fraud_cases": int(payments.is_fraud.sum()),
        "chargebacks": int(payments.chargeback.sum()),
        "merchant_count": int(payments.merchant_id.nunique()),
        "numba_available": bool(NUMBA_AVAILABLE),
        "timestamp_range_result_count": int(right - left),
        "memmap_file": mmap_path,
        "hdf5_file": h5_path
    }
    (out / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nPipeline completed successfully.")
    print(json.dumps({"summary": summary, "model_metrics": metrics}, indent=2))
    print(f"\nOpen the '{out}' folder to view generated outputs.")


if __name__ == "__main__":
    main()
