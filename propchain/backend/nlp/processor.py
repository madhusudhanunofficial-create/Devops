from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

from rapidfuzz import fuzz


def _load_ecourts_cases() -> list[dict[str, Any]]:
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    path = os.path.join(base, "data", "mock_db", "ecourts_mock_responses.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _chunk_text_words(text: str, max_words: int = 350) -> list[str]:
    words = re.split(r"\s+", text.strip())
    if not words or words == [""]:
        return []
    chunks: list[str] = []
    for i in range(0, len(words), max_words):
        chunks.append(" ".join(words[i : i + max_words]))
    return chunks


def _safe_load_spacy():
    try:
        import spacy

        try:
            return spacy.load("en_core_web_sm")
        except Exception:
            nlp = spacy.blank("en")
            if "sentencizer" not in nlp.pipe_names:
                nlp.add_pipe("sentencizer")
            return nlp
    except Exception:
        return None


@dataclass
class _NERBackend:
    tokenizer: Any
    model: Any
    pipeline: Any


def _safe_load_ner() -> _NERBackend | None:
    # Legal-BERT is large and may download weights on first use. For local demos,
    # default to OFF unless explicitly enabled.
    flag = (os.getenv("PROPCHAIN_ENABLE_HF_NER", "") or "").strip().lower()
    if flag not in {"1", "true", "yes", "on"}:
        return None
    try:
        from transformers import AutoModelForTokenClassification, AutoTokenizer, pipeline

        tokenizer = AutoTokenizer.from_pretrained("law-ai/InLegalBERT")
        model = AutoModelForTokenClassification.from_pretrained("law-ai/InLegalBERT")
        ner_pipe = pipeline(
            "ner",
            model=model,
            tokenizer=tokenizer,
            aggregation_strategy="simple",
        )
        return _NERBackend(tokenizer=tokenizer, model=model, pipeline=ner_pipe)
    except Exception:
        return None


class NLPProcessor:
    def __init__(self) -> None:
        self._ner_backend: _NERBackend | None = None
        self._ner_loaded = False
        self._spacy = _safe_load_spacy()

    def _get_ner_backend(self) -> _NERBackend | None:
        if self._ner_loaded:
            return self._ner_backend
        self._ner_loaded = True
        self._ner_backend = _safe_load_ner()
        return self._ner_backend

    def extract_entities(self, text: str) -> dict[str, list[str]]:
        """
        Run NER on the text in 512-token-ish chunks with overlap. If HF model
        isn't available offline, fall back to strong regex extraction.
        """
        persons: set[str] = set()
        locations: set[str] = set()
        organisations: set[str] = set()
        dates: set[str] = set()
        monetary_values: set[str] = set()
        property_identifiers: set[str] = set()

        # Always extract robust regex entities (useful for demo/offline).
        date_re = re.compile(r"\b(\d{2}[\/\-\.]\d{2}[\/\-\.]\d{4})\b")
        money_re = re.compile(r"(?i)\b(?:rs\.?|inr|rupees)\s*([0-9][0-9,]*(?:\.\d{1,2})?)\b")
        survey_re = re.compile(
            r"(?i)\b(?:survey\s*no\.?|sy\.?\s*no\.?|khasra\s*no\.?|plot\s*no\.?)\s*[:\-]?\s*([0-9A-Za-z]+(?:\/[0-9A-Za-z]+)*)"
        )
        khata_re = re.compile(r"(?i)\b(?:khata\s*no\.?|katha\s*no\.?|account\s*no\.?)\s*[:\-]?\s*([0-9A-Za-z\-\/]+)")
        reg_re = re.compile(r"(?i)\b(?:registration\s*no\.?|doc\.?\s*no\.?|document\s*no\.?)\s*[:\-]?\s*([0-9A-Za-z\-\/]+)")

        for m in date_re.findall(text or ""):
            dates.add(m.strip())
        for m in money_re.findall(text or ""):
            monetary_values.add(m.strip())
        for m in survey_re.findall(text or ""):
            property_identifiers.add(f"SURVEY:{m.strip()}")
        for m in khata_re.findall(text or ""):
            property_identifiers.add(f"KHATA:{m.strip()}")
        for m in reg_re.findall(text or ""):
            property_identifiers.add(f"REG:{m.strip()}")

        ner = self._get_ner_backend()
        if ner is None or not (text and text.strip()):
            # Heuristic extraction for persons/locations/orgs when model unavailable.
            # Persons: sequences of Title Case tokens (2-4 words)
            for m in re.findall(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b", text or ""):
                persons.add(m.strip())
            # Orgs: Bank/Authority keywords
            for m in re.findall(r"\b([A-Z][A-Za-z&\.\s]{2,60}\b(?:Bank|Ltd|Limited|Authority|BBMP|BDA|SBI))\b", text or ""):
                organisations.add(m.strip())
            # Locations: Karnataka districts mentioned
            for m in re.findall(r"\b(Bengaluru|Mysuru|Tumakuru|Dharwad|Mandya|Udupi|Belagavi|Ballari|Shivamogga)\b", text or ""):
                locations.add(m.strip())
            return {
                "persons": sorted(persons),
                "locations": sorted(locations),
                "organisations": sorted(organisations),
                "dates": sorted(dates),
                "monetary_values": sorted(monetary_values),
                "property_identifiers": sorted(property_identifiers),
            }

        # HF pipeline chunking: approximate 512 tokens by limiting word chunks and overlapping.
        chunks = _chunk_text_words(text, max_words=380)
        if not chunks:
            chunks = [text]

        overlap_words = 50
        overlapped: list[str] = []
        words = re.split(r"\s+", text.strip())
        step = max(1, 380 - overlap_words)
        for i in range(0, len(words), step):
            overlapped.append(" ".join(words[i : i + 380]))

        for chunk in overlapped:
            try:
                ents = ner.pipeline(chunk)
            except Exception:
                ents = []
            for e in ents:
                label = (e.get("entity_group") or e.get("entity") or "").upper()
                val = (e.get("word") or "").strip()
                if not val or len(val) < 2:
                    continue
                if label in {"PER", "PERSON"}:
                    persons.add(val)
                elif label in {"LOC", "GPE", "LOCATION"}:
                    locations.add(val)
                elif label in {"ORG", "ORGANIZATION"}:
                    organisations.add(val)
                elif label in {"DATE"}:
                    dates.add(val)
                elif label in {"MONEY"}:
                    monetary_values.add(val)

        return {
            "persons": sorted(persons),
            "locations": sorted(locations),
            "organisations": sorted(organisations),
            "dates": sorted(dates),
            "monetary_values": sorted(monetary_values),
            "property_identifiers": sorted(property_identifiers),
        }

    def split_clauses(self, text: str) -> list[dict[str, Any]]:
        """
        Split deed into clauses using sentence boundaries + paragraph breaks.
        """
        txt = (text or "").strip()
        if not txt:
            return []

        blocks = [b.strip() for b in re.split(r"\n\s*\n+", txt) if b.strip()]

        clauses: list[dict[str, Any]] = []
        idx = 1

        def classify(clause_text: str) -> str:
            t = clause_text.lower()
            if "schedule" in t or "boundar" in t:
                return "schedule"
            if "consideration" in t or "sale consideration" in t or "amount" in t:
                return "consideration"
            if "whereas" in t or "recital" in t:
                return "recital"
            if "covenant" in t or "shall" in t or "agree" in t:
                return "covenant"
            if "provided that" in t or "condition" in t:
                return "condition"
            return "other"

        def has_legal_ref(clause_text: str) -> bool:
            return bool(re.search(r"(?i)\b(section|act|rule)\b", clause_text))

        if self._spacy is None:
            # Fallback: sentence split by punctuation
            for b in blocks:
                sentences = [s.strip() for s in re.split(r"(?<=[\.\?\!])\s+", b) if s.strip()]
                for s in sentences:
                    cid = f"C{idx:03d}"
                    clauses.append(
                        {
                            "clause_id": cid,
                            "clause_text": s,
                            "clause_type": classify(s),
                            "word_count": len(re.findall(r"\w+", s)),
                            "has_legal_reference": has_legal_ref(s),
                        }
                    )
                    idx += 1
            return clauses

        for b in blocks:
            doc = self._spacy(b)
            for sent in doc.sents:
                s = sent.text.strip()
                if not s:
                    continue
                cid = f"C{idx:03d}"
                clauses.append(
                    {
                        "clause_id": cid,
                        "clause_text": s,
                        "clause_type": classify(s),
                        "word_count": len(re.findall(r"\w+", s)),
                        "has_legal_reference": has_legal_ref(s),
                    }
                )
                idx += 1

        return clauses

    def fuzzy_match_names(self, query_name: str, district: str) -> list[dict[str, Any]]:
        """
        Generate variants and match party names from mock eCourts DB using token_sort_ratio >= 82.
        Returns list of matching party names with match scores.
        """
        q = (query_name or "").strip()
        if not q:
            return []

        parts = [p for p in re.split(r"\s+", q) if p]
        variants: set[str] = set()
        variants.add(q)

        if len(parts) >= 2:
            initials = ".".join([p[0].upper() for p in parts[:-1] if p]) + ". " + parts[-1]
            variants.add(initials.replace("..", ".").strip())
            variants.add(parts[0] + " " + parts[-1])
            variants.add(" ".join(reversed(parts)))
            # Without middle name (first + last)
            variants.add(parts[0] + " " + parts[-1])

        cases = _load_ecourts_cases()
        district_norm = (district or "").strip().lower()

        candidate_names: set[str] = set()
        for c in cases:
            if district_norm and (c.get("district", "").lower() != district_norm):
                continue
            for key in ["petitioner_name", "respondent_name"]:
                v = c.get(key)
                if v:
                    candidate_names.add(v)
            for a in c.get("petitioner_aliases", []) or []:
                candidate_names.add(a)
            for a in c.get("respondent_aliases", []) or []:
                candidate_names.add(a)

        matches: dict[str, int] = {}
        for v in variants:
            for cand in candidate_names:
                score = int(fuzz.token_sort_ratio(v, cand))
                if score >= 82:
                    matches[cand] = max(matches.get(cand, 0), score)

        out = [{"name": n, "score": s} for n, s in sorted(matches.items(), key=lambda x: (-x[1], x[0]))]
        return out

