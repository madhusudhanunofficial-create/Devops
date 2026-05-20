from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime
from typing import Any

import fitz  # PyMuPDF


def _load_properties() -> list[dict[str, Any]]:
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    path = os.path.join(base, "data", "mock_db", "karnataka_properties.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class EncumbranceScanner:
    def scan(self, survey_number: str, district: str) -> dict[str, Any]:
        records = _load_properties()
        q = (survey_number or "").strip()
        district_norm = (district or "").strip().lower()

        found: dict[str, Any] | None = None
        for r in records:
            if district_norm and r.get("district", "").lower() != district_norm:
                continue
            if r.get("survey_number", "") == q:
                found = r
                break

        if found is None and q:
            for r in records:
                if district_norm and r.get("district", "").lower() != district_norm:
                    continue
                if q in (r.get("survey_number") or "") or (r.get("survey_number") or "") in q:
                    found = r
                    break

        if found is None:
            return {
                "property_found": False,
                "mortgage_found": False,
                "lender_name": "",
                "loan_amount": 0,
                "mortgage_date": "",
                "discharge_found": False,
                "discharge_date": "",
                "lien_found": False,
                "attachment_found": False,
                "encumbrance_type": "NONE",
                "encumbrance_summary": "No matching property record found in mock CERSAI/SRO data.",
                "encumbrance_risk_level": "LOW",
                "undischarged_amount": 0,
            }

        enc_type = (found.get("encumbrance_type") or "NONE").upper()
        mortgage = found.get("mortgage")
        mortgage_found = enc_type in {"MORTGAGE", "MULTIPLE"} or bool(mortgage)

        lender_name = ""
        loan_amount = 0
        mortgage_date = ""
        discharge_found = False
        discharge_date = ""
        lien_found = enc_type in {"LIEN", "MULTIPLE"}
        attachment_found = enc_type in {"ATTACHMENT", "MULTIPLE"}

        if mortgage:
            lender_name = mortgage.get("lender_name", "") or ""
            loan_amount = int(mortgage.get("loan_amount") or 0)
            mortgage_date = mortgage.get("mortgage_date", "") or ""
            discharge_found = bool(mortgage.get("discharge_found") is True)
            discharge_date = mortgage.get("discharge_date", "") or ""

        undischarged_amount = loan_amount if (mortgage_found and not discharge_found) else 0

        # Summary + risk
        if enc_type == "NONE":
            summary = "No registered encumbrances found in mock CERSAI/SRO data."
            risk_level = "LOW"
        elif enc_type == "MORTGAGE":
            if discharge_found:
                summary = f"Mortgage recorded with {lender_name} dated {mortgage_date} and discharged on {discharge_date}."
                risk_level = "MEDIUM"
            else:
                summary = f"Active mortgage with {lender_name} dated {mortgage_date} with no discharge recorded."
                risk_level = "HIGH"
        elif enc_type == "LIEN":
            summary = "Lien/charge indicator present; verify EC reflects discharge and obtain lender NOC if applicable."
            risk_level = "MEDIUM"
        elif enc_type == "ATTACHMENT":
            summary = "Attachment indicator present; obtain certified orders and verify lifting/discharge before proceeding."
            risk_level = "HIGH"
        else:  # MULTIPLE
            summary = "Multiple encumbrance indicators (mortgage/lien/attachment) present; full clearance required."
            risk_level = "HIGH"

        return {
            "property_found": True,
            "mortgage_found": bool(mortgage_found),
            "lender_name": lender_name,
            "loan_amount": int(loan_amount),
            "mortgage_date": mortgage_date,
            "discharge_found": bool(discharge_found),
            "discharge_date": discharge_date,
            "lien_found": bool(lien_found),
            "attachment_found": bool(attachment_found),
            "encumbrance_type": enc_type if enc_type in {"NONE", "MORTGAGE", "LIEN", "ATTACHMENT", "MULTIPLE"} else "NONE",
            "encumbrance_summary": summary,
            "encumbrance_risk_level": risk_level,
            "undischarged_amount": int(undischarged_amount),
        }

    def parse_ec_certificate(self, pdf_path: str) -> dict[str, Any]:
        doc = fitz.open(pdf_path)
        chunks: list[str] = []
        for i in range(min(len(doc), 40)):
            chunks.append(doc.load_page(i).get_text() or "")
        doc.close()
        text = "\n".join(chunks)

        # EC period parsing
        period_re = re.compile(
            r"(?i)\b(?:period|from)\b\s*[:\-]?\s*(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4}).{0,30}\b(?:to|upto)\b\s*[:\-]?\s*(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})"
        )
        m = period_re.search(text)
        ec_from = m.group(1) if m else ""
        ec_to = m.group(2) if m else ""

        def _years(a: str, b: str) -> int:
            for fmt in ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"]:
                try:
                    da = datetime.strptime(a, fmt)
                    db = datetime.strptime(b, fmt)
                    return max(0, int((db - da).days / 365.25))
                except Exception:
                    continue
            return 0

        years = _years(ec_from, ec_to) if (ec_from and ec_to) else 0
        ec_gap_flag = bool(years < 30) if years else True

        # Simple transaction extraction (row-like)
        tx_re = re.compile(r"(?i)\b(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})\b.{0,80}\b(Sale|Gift|Mortgage|Release|Partition|Lease)\b", re.DOTALL)
        transactions = []
        for dm, typ in tx_re.findall(text):
            transactions.append({"date": dm, "type": typ.title()})

        last_tx_date = ""
        if transactions:
            last_tx_date = transactions[-1]["date"]

        pending_liabilities = []
        if re.search(r"(?i)\b(mortgage|charge|lien|attachment)\b", text):
            pending_liabilities.append("Encumbrance indicators present in EC text; verify discharge/NOC.")

        return {
            "ec_period_from": ec_from,
            "ec_period_to": ec_to,
            "ec_period_years": int(years),
            "ec_gap_flag": bool(ec_gap_flag),
            "transactions": transactions,
            "pending_liabilities": pending_liabilities,
            "last_transaction_date": last_tx_date,
            "covers_30_years": bool(years >= 30),
        }

    def compute_encumbrance_hash(self, encumbrance_data: dict[str, Any]) -> str:
        summary = (encumbrance_data or {}).get("encumbrance_summary", "")
        return hashlib.sha256((summary or "").encode()).hexdigest()

