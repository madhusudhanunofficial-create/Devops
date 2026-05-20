from __future__ import annotations

import json
import os
from typing import Any


SYSTEM_PROMPT = """You are a senior Indian property law expert with 25 years of experience 
in Karnataka real estate transactions. Analyse the following property deed 
clauses and identify legal risks under these 12 specific categories:

1. RIGHT_OF_WAY: Right-of-way restrictions or easements under Easements 
   Act 1882 that are not reflected in the EC
2. UNDERVALUATION: Sale consideration more than 20% below the applicable 
   circle rate for the district
3. ENCUMBRANCE_CONFLICT: Covenant that conflicts with or contradicts any 
   registered encumbrance or charge
4. BENAMI_INDICATOR: Language suggesting benami ownership under Benami 
   Transactions (Prohibition) Act 2016
5. HEIRSHIP_AMBIGUITY: Ambiguous family settlement or succession clause 
   under Hindu Succession Act 1956
6. MISSING_RECEIPT: Consideration amount mentioned but no receipt 
   acknowledgment by seller
7. INCOMPLETE_SCHEDULE: Property schedule that does not include all 
   four boundaries (North, South, East, West)
8. POA_RED_FLAG: Power of Attorney clause with inadequate safeguards 
   or broad irrevocable powers
9. CONDITIONAL_TRANSFER: Transfer conditional on future events that 
   have not yet occurred
10. UNDISCLOSED_PRIOR: References to previous transactions not 
    reflected in the chain of title
11. OPERATIVE_CONTRADICTION: Direct contradiction between recital 
    clauses and operative clauses
12. REGISTRATION_DEFECT: Non-compliance with Registration Act 1908 
    mandatory requirements

For each risk found return a JSON array where each item has exactly:
{
  'clause_id': string,
  'risk_category': one of the 12 categories above,
  'risk_level': 'LOW' or 'MEDIUM' or 'HIGH',
  'explanation': plain English explanation in 2 sentences maximum,
  'applicable_law_section': specific section number and act name,
  'recommended_action': one sentence action for the buyer
}

Return ONLY the JSON array. No other text."""


def _load_demo_clause_flags(property_id: str) -> list[dict[str, Any]]:
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    demo_dir = os.path.join(base, "data", "demo_cases")
    # pick by survey id heuristic
    pid = (property_id or "").lower()
    if "48-2a" in pid or "48/2a" in pid:
        case_id = "case_02_litigation"
    elif "78-1" in pid or "78/1" in pid:
        case_id = "case_03_mortgage"
    elif "33-4b" in pid or "33/4b" in pid:
        case_id = "case_04_heirship"
    elif "56-7" in pid or "56/7" in pid:
        case_id = "case_05_undervaluation"
    else:
        case_id = "case_01_clean"
    with open(os.path.join(demo_dir, f"{case_id}.json"), "r", encoding="utf-8") as f:
        obj = json.load(f)
    return list(obj.get("clause_flags") or [])


class ClauseAnalyser:
    def analyse(self, deed_text: str, clauses: list[dict[str, Any]]) -> list[dict[str, Any]]:
        api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        deed_text = deed_text or ""
        clauses = clauses or []

        if not api_key:
            # Offline/demo fallback based on property identifiers inside deed text.
            # Attempt to extract survey and map to demo flags.
            survey = ""
            import re

            m = re.search(r"(?i)\\b(?:survey\\s*no\\.?|sy\\.?\\s*no\\.?)\\s*[:\\-]?\\s*([0-9A-Za-z]+(?:\\/[0-9A-Za-z]+)*)", deed_text)
            if m:
                survey = m.group(1)
            property_id = f"KA-DEMO-{survey}" if survey else "KA-DEMO-124/3"
            return _load_demo_clause_flags(property_id)

        max_chars = int((os.getenv("PROPCHAIN_LLM_DEED_MAX_CHARS", "96000") or "96000"))
        deed_for_llm = deed_text
        if len(deed_for_llm) > max_chars:
            deed_for_llm = deed_for_llm[:max_chars] + "\n\n[... deed truncated for model context ...]\n"
        max_clauses = int((os.getenv("PROPCHAIN_LLM_MAX_CLAUSES", "120") or "120"))
        clauses_for_llm = clauses[:max_clauses] if len(clauses) > max_clauses else clauses
        user_message = "FULL DEED TEXT:\n" + deed_for_llm + "\n\nCLAUSES:\n" + json.dumps(clauses_for_llm, ensure_ascii=False)

        flagged: list[dict[str, Any]] = []
        deed_pages_hint = max(0, int(len(deed_text) / 2500))  # rough heuristic

        def _extract_json_array(s: str) -> list[dict[str, Any]]:
            s = s.strip()
            # Find first '[' and last ']' for robustness
            start = s.find("[")
            end = s.rfind("]")
            if start >= 0 and end > start:
                s = s[start : end + 1]
            arr = json.loads(s)
            if isinstance(arr, list):
                return arr
            return []

        try:
            from anthropic import Anthropic

            client = Anthropic(api_key=api_key)
            msg = client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=4000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
            text = ""
            for b in msg.content:
                if getattr(b, "type", None) == "text":
                    text += b.text
            flagged = _extract_json_array(text)
        except Exception:
            flagged = []

        # FALLBACK: GPT-4o if too few annotations and deed > 8 pages
        if len(flagged) < 3 and deed_pages_hint > 8:
            try:
                from openai import OpenAI

                client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "").strip())
                resp = client.chat.completions.create(
                    model="gpt-4o",
                    max_tokens=4000,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                    ],
                )
                out = (resp.choices[0].message.content or "").strip()
                flagged = _extract_json_array(out)
            except Exception:
                pass

        return flagged if isinstance(flagged, list) else []

