import pandas as pd


def _merchant_summary(frame):
    return (frame.groupby("merchant_id", as_index=False)
            .agg(transaction_count=("transaction_id", "count"),
                 total_amount=("amount", "sum"),
                 chargebacks=("chargeback", "sum"),
                 processing_fees=("processing_fee", "sum")))


def _add_ratios(frame):
    return frame.assign(
        chargeback_ratio=lambda x: x["chargebacks"] / x["transaction_count"].clip(lower=1),
        fee_ratio=lambda x: x["processing_fees"] / x["total_amount"].clip(lower=0.01)
    )


def reconcile_payments(payments: pd.DataFrame) -> pd.DataFrame:
    """Pandas method chain using pipe, assign, and merge."""
    required = {"transaction_id", "merchant_id", "amount", "chargeback", "processing_fee"}
    missing = required - set(payments.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    summary = payments.pipe(_merchant_summary).pipe(_add_ratios)
    return (payments.groupby("merchant_id", as_index=False)
            .agg(gross_volume=("amount", "sum"))
            .merge(summary, on="merchant_id", how="left")
            .sort_values("chargeback_ratio", ascending=False)
            .reset_index(drop=True))
