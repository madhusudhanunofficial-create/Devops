from __future__ import annotations

import os
import pickle
from typing import Any

import numpy as np


def risk_level_from_score(score: int) -> str:
    s = int(max(0, min(100, score)))
    return "LOW" if s <= 39 else ("MEDIUM" if s <= 69 else "HIGH")


def recommended_action_for_level(level: str) -> str:
    """Short guidance shown in reports and UI; aligned to LOW / MEDIUM / HIGH bands."""
    lv = (level or "LOW").strip().upper()
    if lv == "LOW":
        return (
            "Overall risk is low. Proceed with normal diligence: updated encumbrance certificate, "
            "tax-paid receipts, and a routine advocate review before registration."
        )
    if lv == "MEDIUM":
        return (
            "Elevated risk: obtain a written legal opinion, clear the flagged clauses or registry issues, "
            "and re-verify encumbrance and court data before exchanging consideration or registering."
        )
    return (
        "High risk: do not complete the transaction until counsel clears title, court or encumbrance "
        "findings, and any missing heir consents or partition issues. Registration should wait."
    )


class RiskScorer:
    def __init__(self) -> None:
        self._model = None
        self._label_encoder = None
        self._feature_order = [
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
        self._load()

    def _load(self) -> None:
        model_path = os.path.join(os.path.dirname(__file__), "propchain_risk_model.pkl")
        enc_path = os.path.join(os.path.dirname(__file__), "label_encoder.pkl")
        if os.path.exists(model_path) and os.path.exists(enc_path):
            with open(model_path, "rb") as f:
                self._model = pickle.load(f)
            with open(enc_path, "rb") as f:
                self._label_encoder = pickle.load(f)

    def _vectorize(self, features: dict[str, Any]) -> np.ndarray:
        vec = []
        for k in self._feature_order:
            v = features.get(k, 0)
            try:
                vec.append(float(v))
            except Exception:
                vec.append(0.0)
        return np.array([vec], dtype=float)

    def predict(self, features: dict[str, Any]) -> dict[str, Any]:
        if self._model is None:
            # Offline fallback: simple heuristic score emphasizing litigation + encumbrance + heirship.
            lit = int(features.get("litigation_count", 0) or 0)
            lit_status = int(features.get("litigation_status", 0) or 0)
            enc = int(features.get("encumbrance_type_encoded", 0) or 0)
            discharge = int(features.get("discharge_found", 0) or 0)
            heir = int(features.get("heir_disputes", 0) or 0)
            consent = int(features.get("missing_consent_count", 0) or 0)
            llm = int(features.get("llm_clause_flag_count", 0) or 0)
            below = float(features.get("sale_below_circle_rate_pct", 0) or 0)
            ec_years = float(features.get("ec_period_years", 0) or 0)

            score = 5
            score += min(30, lit * 18 + lit_status * 10)
            score += 20 if (enc == 1 and discharge == 0) else (10 if enc in {2, 3, 4} else 0)
            score += 20 if heir else 0
            score += min(15, consent * 7)
            score += min(10, llm * 2)
            score += 10 if below >= 25 else (5 if below >= 15 else 0)
            score += 10 if ec_years < 30 else 0
            score = int(max(0, min(100, score)))

            level = risk_level_from_score(score)
            return {
                "risk_score": score,
                "risk_level": level,
                "p_low": 0.0,
                "p_medium": 0.0,
                "p_high": 0.0,
                "top_risk_factors": [
                    {"feature": "litigation_count", "contribution": float(lit), "direction": "increases" if lit else "decreases"},
                    {"feature": "encumbrance_type_encoded", "contribution": float(enc), "direction": "increases" if enc else "decreases"},
                    {"feature": "missing_consent_count", "contribution": float(consent), "direction": "increases" if consent else "decreases"},
                ],
                "recommended_action": recommended_action_for_level(level),
            }

        x = self._vectorize(features)
        proba = self._model.predict_proba(x)[0]
        # Encoder may be sklearn LabelEncoder (classes_) or our dict fallback from train.py.
        classes = ["LOW", "MEDIUM", "HIGH"]
        if isinstance(self._label_encoder, dict) and "inv_label" in self._label_encoder:
            inv = self._label_encoder["inv_label"]
            classes = [inv.get(0, "LOW"), inv.get(1, "MEDIUM"), inv.get(2, "HIGH")]
        else:
            classes = list(getattr(self._label_encoder, "classes_", classes))

        p_map = {cls: float(proba[i]) for i, cls in enumerate(classes)}
        p_low = float(p_map.get("LOW", proba[0]))
        p_medium = float(p_map.get("MEDIUM", proba[1] if len(proba) > 1 else 0.0))
        p_high = float(p_map.get("HIGH", proba[2] if len(proba) > 2 else 0.0))
        score = int(round(100 * p_high))
        level = risk_level_from_score(score)

        # SHAP explainability
        top_factors: list[dict[str, Any]] = []
        try:
            import shap

            explainer = shap.TreeExplainer(self._model)
            shap_vals = explainer.shap_values(x)
            # For multiclass, shap_vals is list per class; use HIGH class index where available.
            if isinstance(shap_vals, list) and len(shap_vals) >= 3:
                vals = np.array(shap_vals[2][0], dtype=float)
            else:
                vals = np.array(shap_vals[0], dtype=float)
            order = np.argsort(np.abs(vals))[::-1][:3]
            for i in order:
                contrib = float(vals[i])
                top_factors.append(
                    {
                        "feature": self._feature_order[int(i)],
                        "contribution": float(abs(contrib)),
                        "direction": "increases" if contrib >= 0 else "decreases",
                    }
                )
        except Exception:
            # Fallback: top 3 largest feature values
            vec = x[0]
            order = np.argsort(np.abs(vec))[::-1][:3]
            for i in order:
                val = float(vec[int(i)])
                top_factors.append(
                    {
                        "feature": self._feature_order[int(i)],
                        "contribution": float(abs(val)),
                        "direction": "increases" if val >= 0 else "decreases",
                    }
                )

        recommended_action = recommended_action_for_level(level)

        return {
            "risk_score": int(score),
            "risk_level": level,
            "p_low": float(p_low),
            "p_medium": float(p_medium),
            "p_high": float(p_high),
            "top_risk_factors": top_factors[:3] if top_factors else [{"feature": "", "contribution": 0.0, "direction": "increases"}],
            "recommended_action": recommended_action,
        }

