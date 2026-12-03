import warnings
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score, precision_score, recall_score
from sklearn.metrics import RocCurveDisplay, PrecisionRecallDisplay
import matplotlib.pyplot as plt


NUMERIC = ["amount", "tx_velocity"]
CATEGORICAL = ["gateway", "method"]


def train_fraud_model(frame, output_dir):
    """Train leak-free sklearn pipeline and an interpretable statsmodels Logit."""
    from pathlib import Path
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    X = frame[NUMERIC + CATEGORICAL].copy()
    y = frame["is_fraud"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    numeric_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore"))
    ])
    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipe, NUMERIC),
        ("categorical", categorical_pipe, CATEGORICAL)
    ])
    model = Pipeline([
        ("preprocess", preprocessor),
        ("classifier", HistGradientBoostingClassifier(
            max_iter=120, learning_rate=0.08, max_leaf_nodes=15, random_state=42
        ))
    ])
    model.fit(X_train, y_train)
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    metrics = {
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "average_precision": float(average_precision_score(y_test, probabilities)),
        "precision_at_0_5": float(precision_score(y_test, predictions, zero_division=0)),
        "recall_at_0_5": float(recall_score(y_test, predictions, zero_division=0)),
        "test_rows": int(len(y_test)),
        "fraud_rate": float(y.mean())
    }

    # Statsmodels/Patsy inference: fit on a bounded sample to avoid huge matrix cost.
    statsmodels_result = "Skipped: insufficient class variation"
    try:
        import statsmodels.formula.api as smf
        sample = frame.sample(min(len(frame), 2500), random_state=42).copy()
        if sample["is_fraud"].nunique() == 2:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                logit = smf.logit(
                    "is_fraud ~ standardize(amount) * C(gateway) + C(method) + I(tx_velocity ** 2)",
                    data=sample
                ).fit(disp=False, maxiter=150)
            with open(output_dir / "statsmodels_logit_summary.txt", "w", encoding="utf-8") as f:
                f.write(logit.summary().as_text())
            statsmodels_result = "Saved statsmodels_logit_summary.txt"
    except Exception as exc:
        statsmodels_result = f"Statsmodels inference skipped: {type(exc).__name__}: {exc}"

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    RocCurveDisplay.from_predictions(y_test, probabilities, ax=axes[0])
    PrecisionRecallDisplay.from_predictions(y_test, probabilities, ax=axes[1])
    fig.tight_layout()
    fig.savefig(output_dir / "roc_pr_curves.png", dpi=150)
    plt.close(fig)
    return model, metrics, statsmodels_result
