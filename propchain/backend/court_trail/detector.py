from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any

from rapidfuzz import fuzz

from backend.nlp.processor import NLPProcessor


def _load_ecourts_cases() -> list[dict[str, Any]]:
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    path = os.path.join(base, "data", "mock_db", "ecourts_mock_responses.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _is_property_related(case: dict[str, Any]) -> bool:
    text = (case.get("last_order_text") or "").lower()
    keywords = [
        "injunction",
        "alienation",
        "schedule property",
        "title",
        "partition",
        "coparcenary",
        "mortgage",
        "charge",
        "possession",
        "status quo",
        "encumbrance",
        "khata",
    ]
    return any(k in text for k in keywords)


def _has_injunction(case: dict[str, Any]) -> bool:
    t = (case.get("last_order_text") or "").lower()
    return any(k in t for k in ["temporary injunction", "injunction", "status quo", "stay", "restrain"])


class CourtTrailDetector:
    def __init__(self) -> None:
        self._nlp = NLPProcessor()

    def get_ai_summary(self, order_text: str) -> str:
        prompt = (
            "Summarise this Indian court order in exactly one sentence, focusing \n"
            "on what it means for a property buyer. Be specific about any \n"
            "injunctions, stays, or ownership disputes mentioned."
        )
        api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        if not api_key:
            t = (order_text or "").strip()
            if not t:
                return "No order text available to assess buyer impact."
            low = t.lower()
            if "injunction" in low or "restrain" in low:
                return "The order indicates an injunction restraining transfer, creating a high risk for any buyer until the case is resolved."
            if "status quo" in low:
                return "The order directs parties to maintain status quo, signalling an active dispute that can block safe transfer to a buyer."
            if "disposed" in low or "disposed;" in low:
                return "The matter appears disposed without a restraint on sale, but the buyer should still verify final orders and compliance."
            return "The order suggests ongoing proceedings that may affect title or transferability; the buyer should obtain a certified copy and legal opinion."

        try:
            from anthropic import Anthropic

            client = Anthropic(api_key=api_key)
            msg = client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=200,
                system="You are a helpful legal assistant.",
                messages=[{"role": "user", "content": prompt + "\n\n" + (order_text or "")}],
            )
            text = ""
            for b in msg.content:
                if getattr(b, "type", None) == "text":
                    text += b.text
            text = text.strip()
            if text:
                # Ensure exactly one sentence (best-effort).
                sentence = re.split(r"(?<=[.!?])\s+", text)[0].strip()
                return sentence
        except Exception:
            pass

        return "The court order could not be summarised automatically; obtain a certified copy and legal opinion before proceeding."

    def detect(self, seller_name: str, district: str, state: str) -> dict[str, Any]:
        # STEP 1: variants using NLPProcessor fuzzy_match_names
        fuzzy_matches = self._nlp.fuzzy_match_names(seller_name, district)
        searched_names = [seller_name] + [m["name"] for m in fuzzy_matches]

        # Build query variants (explicit + matched names)
        variants = list(dict.fromkeys([seller_name] + [m["name"] for m in fuzzy_matches]))

        # STEP 2: query eCourts mock db and match against variants with RapidFuzz >= 82
        cases_db = _load_ecourts_cases()
        hits: list[dict[str, Any]] = []
        for c in cases_db:
            if district and (c.get("district", "").lower() != (district or "").lower()):
                continue
            if state and (c.get("state", "").lower() != (state or "").lower()):
                continue

            party_names = [
                c.get("petitioner_name", ""),
                c.get("respondent_name", ""),
                *list(c.get("petitioner_aliases") or []),
                *list(c.get("respondent_aliases") or []),
            ]
            party_names = [p for p in party_names if p]

            best = 0
            for v in variants:
                for p in party_names:
                    best = max(best, int(fuzz.token_sort_ratio(v, p)))
            if best >= 82:
                hits.append(c)

        # STEP 3: parse each matching case to required structure
        parsed: list[dict[str, Any]] = []
        for c in hits:
            rec = {
                "cnr_number": c.get("cnr_number", ""),
                "court_name": c.get("court_name", ""),
                "court_complex": c.get("court_complex", ""),
                "judge_name": c.get("judge_name", ""),
                "case_type": c.get("case_type", ""),
                "applicable_act": c.get("applicable_act", ""),
                "petitioner_name": c.get("petitioner_name", ""),
                "respondent_name": c.get("respondent_name", ""),
                "filing_date": c.get("filing_date", ""),
                "current_status": c.get("current_status", ""),
                "next_hearing_date": c.get("next_hearing_date", ""),
                "all_hearing_dates": list(c.get("all_hearing_dates") or []),
                "hearing_count": int(len(c.get("all_hearing_dates") or [])),
                "last_order_text": c.get("last_order_text", ""),
                "last_order_summary": "",
                "linked_cases": list(c.get("linked_cases") or []),
                "is_property_related": _is_property_related(c),
                "has_interim_injunction": _has_injunction(c),
            }
            rec["last_order_summary"] = self.get_ai_summary(rec["last_order_text"])
            parsed.append(rec)

        # STEP 4: sha-256 hash of entire record list (stable)
        court_record_for_hash = {"cases": parsed, "searched_names": variants, "district": district, "state": state}
        court_trail_hash = hashlib.sha256(json.dumps(court_record_for_hash, sort_keys=True).encode()).hexdigest()

        # STEP 5: high risk if any pending + property related
        is_high_risk = any((c.get("current_status") == "PENDING" and c.get("is_property_related") is True) for c in parsed)

        pending_cases = sum(1 for c in parsed if c.get("current_status") == "PENDING")
        disposed_cases = sum(1 for c in parsed if c.get("current_status") == "DISPOSED")

        return {
            "cases": parsed,
            "total_cases": len(parsed),
            "pending_cases": pending_cases,
            "disposed_cases": disposed_cases,
            "is_high_risk": is_high_risk,
            "court_trail_hash": court_trail_hash,
            "searched_names": variants,
        }

