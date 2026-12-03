from pathlib import Path
import numpy as np
import h5py


TRANSACTION_DTYPE = np.dtype([
    ("timestamp_ns", "<i8"),
    ("amount", "<f8"),
    ("merchant_code", "<i4"),
    ("is_fraud", "u1"),
    ("chargeback", "u1")
])


def persist_transactions(frame, output_dir):
    """Write structured records to memmap and compressed HDF5."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamps = np.asarray(
        frame["timestamp"].map(lambda x: np.datetime64(x).astype("datetime64[ns]").astype(np.int64)),
        dtype=np.int64
    )
    merchant_codes = frame["merchant_id"].astype("category").cat.codes.to_numpy(dtype=np.int32)
    records = np.empty(len(frame), dtype=TRANSACTION_DTYPE)
    records["timestamp_ns"] = timestamps
    records["amount"] = frame["amount"].to_numpy(dtype=np.float64)
    records["merchant_code"] = merchant_codes
    records["is_fraud"] = frame["is_fraud"].to_numpy(dtype=np.uint8)
    records["chargeback"] = frame["chargeback"].to_numpy(dtype=np.uint8)

    mmap_path = output_dir / "transactions.dat"
    mm = np.memmap(mmap_path, dtype=TRANSACTION_DTYPE, mode="w+", shape=(len(records),))
    mm[:] = records
    mm.flush()
    del mm

    h5_path = output_dir / "transactions.h5"
    with h5py.File(h5_path, "w") as h5:
        root = h5.create_group("gateway")
        for gateway, part in frame.groupby("gateway"):
            gateway_group = root.create_group(str(gateway))
            # Group by calendar date to mirror /gateway/date partitioning.
            dates = pd_dates(part["timestamp"])
            for date, indices in dates.groupby(dates).groups.items():
                idx = np.asarray(list(indices), dtype=int)
                gateway_group.create_dataset(
                    str(date), data=records[idx], compression="gzip", compression_opts=4
                )
    return str(mmap_path), str(h5_path), records


def pd_dates(series):
    import pandas as pd
    return pd.to_datetime(series, utc=True).dt.strftime("%Y-%m-%d")


def binary_timestamp_range(records, start_ns, end_ns):
    """Return [left, right) indices for a timestamp range after sorting."""
    sorted_records = np.sort(records, order="timestamp_ns")
    left = int(np.searchsorted(sorted_records["timestamp_ns"], start_ns, side="left"))
    right = int(np.searchsorted(sorted_records["timestamp_ns"], end_ns, side="right"))
    return left, right
