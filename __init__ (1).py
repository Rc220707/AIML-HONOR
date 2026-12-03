import csv
import json
from pathlib import Path
from datetime import datetime, timezone


class LedgerRecord:
    """Compact transaction record; slots prevent accidental extra attributes."""
    __slots__ = (
        "transaction_id", "timestamp", "merchant_id", "customer_id", "amount",
        "gateway", "method", "status", "is_fraud", "chargeback"
    )

    def __init__(self, transaction_id, timestamp, merchant_id, customer_id, amount,
                 gateway, method, status, is_fraud=0, chargeback=0):
        self.transaction_id = str(transaction_id)
        self.timestamp = str(timestamp)
        self.merchant_id = str(merchant_id)
        self.customer_id = str(customer_id)
        self.amount = float(amount)
        self.gateway = str(gateway)
        self.method = str(method)
        self.status = str(status)
        self.is_fraud = int(is_fraud)
        self.chargeback = int(chargeback)

    def to_dict(self):
        return {slot: getattr(self, slot) for slot in self.__slots__}


class JsonAuditWriter:
    """JSON Lines writer that safely closes its file with a context manager."""
    def __init__(self, path):
        self.path = Path(path)
        self._handle = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self.path.open("w", encoding="utf-8")
        return self

    def write(self, record):
        self._handle.write(json.dumps(record.to_dict(), default=str) + "\n")

    def __exit__(self, exc_type, exc, tb):
        if self._handle:
            self._handle.close()
        return False


class CsvAuditWriter:
    def __init__(self, path, fieldnames):
        self.path = Path(path)
        self.fieldnames = list(fieldnames)
        self._handle = None
        self._writer = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self.path.open("w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._handle, fieldnames=self.fieldnames)
        self._writer.writeheader()
        return self

    def write(self, record):
        self._writer.writerow(record.to_dict())

    def __exit__(self, exc_type, exc, tb):
        if self._handle:
            self._handle.close()
        return False
