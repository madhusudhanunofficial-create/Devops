from __future__ import annotations

import csv
import os
import pickle

import numpy as np
from xgboost import XGBClassifier


def main() -> None:
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    csv_path = os.path.join(base, "data", "training", "risk_training_data.csv")

    feature_cols = [
        "litigation_count",
        "litigation_status",
        "encumbrance_type_encoded",
        "discharge_found",
        "ec_period_years",
        "heir_disputes",
        "missing_consent_count",
        "huf_undivided",
        "benami_indicator",
        "docs_missing_count",
        "sale_below_circle_rate_pct",
        "deed_age_years",
        "seller_name_match_confidence",
        "linked_cases_count",
        "llm_clause_flag_count",
    ]
    label_map = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
    inv_label = {v: k for k, v in label_map.items()}

    rows: list[dict[str, str]] = []
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append(row)

    X = np.array([[float(row[c]) for c in feature_cols] for row in rows], dtype=float)
    y = np.array([label_map[str(row["label"]).strip().upper()] for row in rows], dtype=int)

    # Stratified 80/20 split without sklearn
    rng = np.random.default_rng(42)
    train_idx: list[int] = []
    val_idx: list[int] = []
    for cls in [0, 1, 2]:
        idx = np.where(y == cls)[0]
        rng.shuffle(idx)
        cut = int(round(0.8 * len(idx)))
        train_idx.extend(idx[:cut].tolist())
        val_idx.extend(idx[cut:].tolist())
    rng.shuffle(train_idx)
    rng.shuffle(val_idx)

    X_train = X[train_idx]
    y_train = y[train_idx]
    X_val = X[val_idx]
    y_val = y[val_idx]

    clf = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.08,
        objective="multi:softprob",
        num_class=3,
        use_label_encoder=False,
        eval_metric="mlogloss",
        random_state=42,
    )
    clf.fit(X_train, y_train)

    preds = np.argmax(clf.predict_proba(X_val), axis=1)
    print("Confusion matrix:")
    cm = np.zeros((3, 3), dtype=int)
    for yt, yp in zip(y_val.tolist(), preds.tolist()):
        cm[int(yt), int(yp)] += 1
    print(cm)

    def prf1(c: int) -> tuple[float, float, float, int]:
        tp = int(cm[c, c])
        fp = int(cm[:, c].sum() - tp)
        fn = int(cm[c, :].sum() - tp)
        support = int(cm[c, :].sum())
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        return prec, rec, f1, support

    print("\nClassification report:")
    print(f"{'label':10s} {'precision':>9s} {'recall':>9s} {'f1':>9s} {'support':>9s}")
    for c in [0, 1, 2]:
        prec, rec, f1, sup = prf1(c)
        print(f"{inv_label[c]:10s} {prec:9.3f} {rec:9.3f} {f1:9.3f} {sup:9d}")

    # "Feature importance plot" (text-based offline-safe plot)
    importances = clf.feature_importances_
    order = np.argsort(importances)[::-1]
    print("\nFeature importance (text plot):")
    for i in order[:15]:
        bar = "#" * int(50 * float(importances[i]) / float(importances[order[0]] or 1.0))
        print(f"{feature_cols[i]:28s} {importances[i]:.4f} {bar}")

    model_path = os.path.join(os.path.dirname(__file__), "propchain_risk_model.pkl")
    enc_path = os.path.join(os.path.dirname(__file__), "label_encoder.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(clf, f)
    with open(enc_path, "wb") as f:
        pickle.dump({"label_map": label_map, "inv_label": inv_label}, f)

    print(f"\nSaved model: {model_path}")
    print(f"Saved label encoder: {enc_path}")


if __name__ == "__main__":
    main()

