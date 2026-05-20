from __future__ import annotations

import io
import os
import re
from dataclasses import dataclass
from typing import Any

import fitz  # PyMuPDF
from langdetect import DetectorFactory, LangDetectException, detect
from pdf2image import convert_from_path
from PIL import Image
import pytesseract


DetectorFactory.seed = 0


KARNATAKA_DISTRICTS = [
    "Bagalkot",
    "Ballari",
    "Belagavi",
    "Bengaluru Rural",
    "Bengaluru Urban",
    "Bidar",
    "Chamarajanagar",
    "Chikkaballapur",
    "Chikkamagaluru",
    "Chitradurga",
    "Dakshina Kannada",
    "Davanagere",
    "Dharwad",
    "Gadag",
    "Hassan",
    "Haveri",
    "Kalaburagi",
    "Kodagu",
    "Kolar",
    "Koppal",
    "Mandya",
    "Mysuru",
    "Raichur",
    "Ramanagara",
    "Shivamogga",
    "Tumakuru",
    "Udupi",
    "Uttara Kannada",
    "Vijayanagara",
    "Vijayapura",
    "Yadgir",
]


def _first_match(patterns: list[re.Pattern[str]], text: str) -> str:
    for p in patterns:
        m = p.search(text)
        if m:
            for g in m.groups():
                if g:
                    return g.strip()
            # If no groups, full match
            return m.group(0).strip()
    return ""


def _clean_amount(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(?i)^(rs\.?|inr|rupees)\s*", "", s).strip()
    return s


@dataclass
class _Extraction:
    raw_text: str
    page_count: int
    extraction_method: str


class DocumentExtractor:
    def __init__(self) -> None:
        self._survey_patterns = [
            re.compile(
                r"(?i)\b(?:survey\s*no\.?|sy\.?\s*no\.?|khasra\s*no\.?|plot\s*no\.?)\s*[:\-]?\s*([0-9A-Za-z]+(?:\/[0-9A-Za-z]+)*)"
            ),
            re.compile(r"(?i)\b(?:s\.\s*no\.?|surv\.?\s*no\.?)\s*[:\-]?\s*([0-9A-Za-z]+(?:\/[0-9A-Za-z]+)*)"),
        ]
        self._khata_patterns = [
            re.compile(r"(?i)\b(?:khata\s*no\.?|katha\s*no\.?|account\s*no\.?)\s*[:\-]?\s*([0-9A-Za-z\-\/]+)"),
        ]
        self._date_patterns = [
            re.compile(r"\b(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})\b"),
        ]
        self._consideration_patterns = [
            re.compile(
                r"(?i)\b(?:consideration|sale\s*consideration|total\s*consideration)\b[^\d]{0,40}((?:rs\.?|inr|rupees)\s*[0-9][0-9,]*(?:\.\d{1,2})?)"
            ),
            re.compile(r"(?i)\b((?:rs\.?|inr|rupees)\s*[0-9][0-9,]*(?:\.\d{1,2})?)\b"),
        ]
        district_alt = "|".join(sorted([re.escape(d) for d in KARNATAKA_DISTRICTS], key=len, reverse=True))
        self._district_patterns = [
            re.compile(rf"(?i)\b({district_alt})\b"),
        ]
        self._area_patterns = [
            re.compile(r"(?i)\b(\d+(?:\.\d+)?)\s*(sq\s*ft|sq\.ft|sq\s*m|sq\.m|acres?|guntas?|cents?)\b"),
        ]

        self._seller_patterns = [
            re.compile(r"(?i)\b(?:vendor|seller|executant)\s*name\b\s*[:\-]?\s*([A-Za-z][A-Za-z\s\.]+)"),
            re.compile(
                r"(?i)\b(?:between)\b.*?\b([A-Za-z][A-Za-z\s\.]+)\b\s*(?:hereinafter\s*called\s*the\s*vendor|seller)",
                re.DOTALL,
            ),
        ]
        self._buyer_patterns = [
            re.compile(r"(?i)\b(?:vendee|purchaser|buyer)\s*name\b\s*[:\-]?\s*([A-Za-z][A-Za-z\s\.]+)"),
            re.compile(
                r"(?i)\b(?:and)\b\s*\b([A-Za-z][A-Za-z\s\.]+)\b\s*(?:hereinafter\s*called\s*the\s*vendee|buyer|purchaser)",
                re.DOTALL,
            ),
        ]

        self._regno_patterns = [
            re.compile(r"(?i)\b(?:registration\s*no\.?|doc\.?\s*no\.?|document\s*no\.?)\s*[:\-]?\s*([0-9A-Za-z\-\/]+)"),
        ]

        self._doctype_patterns = [
            re.compile(r"(?i)\b(sale\s*deed|gift\s*deed|partition\s*deed|release\s*deed|mortgage\s*deed|lease\s*deed)\b"),
        ]

    def _extract_text_native(self, pdf_path: str, max_pages: int = 40) -> _Extraction:
        doc = fitz.open(pdf_path)
        page_count = min(len(doc), max_pages)
        chunks: list[str] = []
        for i in range(page_count):
            page = doc.load_page(i)
            chunks.append(page.get_text() or "")
        doc.close()
        return _Extraction(raw_text="\n".join(chunks), page_count=page_count, extraction_method="native_pdf")

    def _extract_text_tesseract(self, pdf_path: str, max_pages: int = 40) -> _Extraction:
        images = convert_from_path(pdf_path, dpi=300, fmt="png", first_page=1, last_page=max_pages)
        chunks: list[str] = []
        for img in images:
            if img.mode != "RGB":
                img = img.convert("RGB")
            text = pytesseract.image_to_string(img, lang="eng+hin+kan+tam+tel")
            chunks.append(text)
        return _Extraction(raw_text="\n".join(chunks), page_count=len(images), extraction_method="tesseract")

    def _pick_schedule(self, text: str) -> str:
        # Try common schedule section anchors; keep a bounded slice.
        m = re.search(r"(?is)\b(schedule|property\s*schedule|schedule\s*of\s*property)\b\s*[:\-]?\s*(.{0,2500})", text)
        if not m:
            return ""
        snippet = m.group(2).strip()
        # Cut at next all-caps-like heading or "WITNESS"
        cut = re.split(r"(?im)\n\s*(WITNESS|IN\s+WITNESS|ANNEXURE|SCHEDULE\s*B|SCHEDULE\s*C)\b", snippet)[0]
        return cut.strip()

    def extract(self, pdf_path: str) -> dict[str, Any]:
        # 1. Prefer native text when the first page has enough selectable text.
        # 2. Otherwise try Tesseract + pdf2image (needs Poppler + Tesseract on PATH).
        #    On Windows demos those are often missing — fall back to native so /api/upload does not 500.
        doc = fitz.open(pdf_path)
        first_page = doc.load_page(0)
        first_text = first_page.get_text() or ""
        doc.close()

        if len(first_text.strip()) > 100:
            ext = self._extract_text_native(pdf_path)
        else:
            try:
                ext = self._extract_text_tesseract(pdf_path)
            except Exception:
                ext = self._extract_text_native(pdf_path)

        raw_text = ext.raw_text or ""
        raw_text_norm = re.sub(r"[\u00A0\t]+", " ", raw_text)

        seller_name = _first_match(self._seller_patterns, raw_text_norm)
        buyer_name = _first_match(self._buyer_patterns, raw_text_norm)
        survey_number = _first_match(self._survey_patterns, raw_text_norm)
        khata_number = _first_match(self._khata_patterns, raw_text_norm)
        registration_date = _first_match(self._date_patterns, raw_text_norm)
        consideration_amount = _clean_amount(_first_match(self._consideration_patterns, raw_text_norm))
        district = _first_match(self._district_patterns, raw_text_norm)
        area_val = _first_match(self._area_patterns, raw_text_norm)
        area_unit = ""
        m_area = self._area_patterns[0].search(raw_text_norm)
        if m_area:
            area_val = m_area.group(1).strip()
            area_unit = m_area.group(2).strip().lower()
            area_unit = area_unit.replace("sq ", "sq ").replace("sq.", "sq.").replace("  ", " ")

        registration_number = _first_match(self._regno_patterns, raw_text_norm)
        doctype = _first_match(self._doctype_patterns, raw_text_norm)
        doctype = doctype.title() if doctype else ""

        schedule = self._pick_schedule(raw_text_norm)

        # Best-effort state detection: Karnataka only for now (per dataset focus).
        state = "Karnataka" if district else ""

        return {
            "seller_name": seller_name,
            "buyer_name": buyer_name,
            "survey_number": survey_number,
            "khata_number": khata_number,
            "property_area": area_val or "",
            "property_area_unit": area_unit or "",
            "registration_date": registration_date,
            "district": district,
            "state": state,
            "registration_number": registration_number,
            "property_schedule": schedule,
            "consideration_amount": consideration_amount,
            "document_type": doctype,
            "raw_text": raw_text,
            "page_count": ext.page_count,
            "extraction_method": ext.extraction_method,
        }

    def detect_language(self, text: str) -> str:
        # langdetect returns generic codes; we map to requested ISO script codes.
        try:
            code = detect(text) if text and text.strip() else "en"
        except LangDetectException:
            code = "en"

        code = (code or "en").lower()
        if code in {"kn", "kan"}:
            return "kan_Knda"
        if code in {"hi", "hin", "mr", "mar"}:
            return "hin_Deva"
        if code in {"ta", "tam"}:
            return "tam_Taml"
        if code in {"te", "tel"}:
            return "tel_Telu"
        return "eng_Latn"

