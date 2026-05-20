from __future__ import annotations

import os
import re
from typing import Any

from langdetect import DetectorFactory, LangDetectException, detect


DetectorFactory.seed = 0

# Load once per process (translate_report calls translate many times).
_en_indic_bundle: Any = None


def _google_cloud_target_lang(iso_code: str) -> str:
    """Map PropChain ISO-style codes to Google Translate API v2 `target` language codes."""
    m = {
        "kan_Knda": "kn",
        "hin_Deva": "hi",
        "tam_Taml": "ta",
        "tel_Telu": "te",
        "ben_Beng": "bn",
        "guj_Gujr": "gu",
        "mar_Deva": "mr",
        "pan_Guru": "pa",
        "mal_Mlym": "ml",
        "urd_Arab": "ur",
        "ory_Orya": "or",
        "asm_Beng": "as",
        "npi_Deva": "ne",
        "kok_Deva": "gom",
        "doi_Deva": "doi",
        "brx_Deva": "brx",
        "sat_Olck": "sat",
    }
    return m.get(iso_code, "en")


def _get_en_indic_model():
    """Return (tokenizer, model, IndicProcessor) or None if unavailable."""
    global _en_indic_bundle
    if _en_indic_bundle is False:
        return None
    if _en_indic_bundle is not None:
        return _en_indic_bundle
    try:
        from IndicTransToolkit import IndicProcessor
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        model_name = "ai4bharat/indictrans2-en-indic-dist-200M"
        tok = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        ip = IndicProcessor(inference=True)
        _en_indic_bundle = (tok, model, ip)
        return _en_indic_bundle
    except Exception:
        _en_indic_bundle = False
        return None


# Exact English → localized text when cloud / Indic models are unavailable (demo-friendly).
_OFFLINE_PHRASES: dict[str, dict[str, str]] = {
    "kan_Knda": {
        "Safe to proceed. Standard legal review recommended.": "ಮುಂದುವರಿಸಲು ಸುರಕ್ಷಿತ. ನಿಯಮಿತ ಕಾನೂನು ಪರಿಶೀಲನೆಯನ್ನು ಶಿಫಾರಸು ಮಾಡಲಾಗಿದೆ.",
        "Seek legal opinion before proceeding. Resolve flagged issues.": "ಮುಂದುವರಿಸುವ ಮೊದಲು ಕಾನೂನು ಸಲಹೆ ಪಡೆಯಿರಿ. ಗುರುತಿಸಿದ ಅಂಶಗಳನ್ನು ಪರಿಹರಿಸಿ.",
        "DO NOT proceed without full legal clearance. Transaction blocked.": "ಪೂರ್ಣ ಕಾನೂನು ಅನುಮತಿ ಇಲ್ಲದೆ ಮುಂದುವರಿಸಬೇಡಿ. ವಹಿವಾಟು ನಿಲ್ಲಿಸಲಾಗಿದೆ.",
        "No active litigation found.": "ಸಕ್ರಿಯ ನ್ಯಾಯಾಲಯದ ವಿವಾದಗಳು ಕಂಡುಬಂದಿಲ್ಲ.",
        "No registered encumbrances found in mock CERSAI/SRO data.": "ಮಾಕ್ CERSAI/SRO ದತ್ತಾಂಶದಲ್ಲಿ ನೋಂದಾಯಿತ ಹೊರೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ.",
        "No matching property record found in mock CERSAI/SRO data.": "ಮಾಕ್ CERSAI/SRO ದತ್ತಾಂಶದಲ್ಲಿ ಹೊಂದಾಣಿಕೆಯ ಸ್ವತ್ತು ದಾಖಲೆ ಕಂಡುಬಂದಿಲ್ಲ.",
        "Lien/charge indicator present; verify EC reflects discharge and obtain lender NOC if applicable.": "ಲೀನ್/ಚಾರ್ಜ್ ಸೂಚಕ ಕಂಡುಬಂದಿದೆ; EC ನಲ್ಲಿ ವಿಮೋಚನೆ ಇದೆಯೇ ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಅಗತ್ಯವಿದ್ದರೆ ಸಾಲದಾತರ NOC ಪಡೆಯಿರಿ.",
        "Attachment indicator present; obtain certified orders and verify lifting/discharge before proceeding.": "ಜಪ್ತಿ ಸೂಚಕ ಕಂಡುಬಂದಿದೆ; ಪ್ರಮಾಣಿತ ಆದೇಶಗಳನ್ನು ಪಡೆಯಿರಿ ಮತ್ತು ಮುಂದುವರಿಸುವ ಮೊದಲು ರದ್ದು/ವಿಮೋಚನೆ ಪರಿಶೀಲಿಸಿ.",
        "Multiple encumbrance indicators (mortgage/lien/attachment) present; full clearance required.": "ಅನೇಕ ಹೊರೆ ಸೂಚಕಗಳು (Mortgage/Lien/Attachment) ಇವೆ; ಪೂರ್ಣ ಮುಕ್ತಿ ಅಗತ್ಯ.",
        "No heirship issues detected in demo rules.": "ಡೆಮೊ ನಿಯಮಗಳಲ್ಲಿ ವಾರಸುತ್ವ ಸಮಸ್ಯೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ.",
        "No clause-level legal risks flagged.": "ಖಂಡಿತ ಕಾನೂನು ಅಪಾಯಗಳನ್ನು ಗುರುತಿಸಲಾಗಿಲ್ಲ.",
        "None": "ಯಾವುದೂ ಇಲ್ಲ",
    },
    "hin_Deva": {
        "Safe to proceed. Standard legal review recommended.": "आगे बढ़ना सुरक्षित है। मानक कानूनी समीक्षा अनुशंसित है।",
        "Seek legal opinion before proceeding. Resolve flagged issues.": "आगे बढ़ने से पहले कानूनी राय लें। चिह्नित मुद्दों को हल करें।",
        "DO NOT proceed without full legal clearance. Transaction blocked.": "पूर्ण कानूनी मंजूरी के बिना आगे न बढ़ें। लेनदेन रोका गया।",
        "No active litigation found.": "कोई सक्रिय मुकदमा नहीं मिला।",
        "No registered encumbrances found in mock CERSAI/SRO data.": "मॉक CERSAI/SRO डेटा में कोई पंजीकृत भार नहीं मिला।",
        "No matching property record found in mock CERSAI/SRO data.": "मॉक CERSAI/SRO डेटा में मेल खाता संपत्ति रिकॉर्ड नहीं मिला।",
    },
}


def _mymemory_translate_chunks(text: str, target_lang: str) -> str | None:
    """Free tier MyMemory API (no key). Chunks to respect URL limits."""
    code = _google_cloud_target_lang(target_lang)
    if code == "en" or not (text or "").strip():
        return None
    try:
        import time

        import httpx

        parts: list[str] = []
        step = 260
        raw = text.strip()
        for i in range(0, len(raw), step):
            chunk = raw[i : i + step]
            r = httpx.get(
                "https://api.mymemory.translated.net/get",
                params={"q": chunk, "langpair": f"en|{code}"},
                timeout=25.0,
            )
            r.raise_for_status()
            j = r.json()
            mt = (j.get("responseData") or {}).get("translatedText") or ""
            if "MYMEMORY WARNING" in mt.upper():
                return None
            parts.append(mt)
            time.sleep(0.25)
        joined = "".join(parts).strip()
        return joined or None
    except Exception:
        return None


def _translate_paragraph_to_target(s: str, target_lang: str) -> str:
    """Translate a single English user-facing string into target_lang."""
    text = (s or "").strip()
    if not text:
        return s or ""
    tl = str(target_lang or "").strip() or "eng_Latn"
    if tl == "eng_Latn":
        return s

    phrases = _OFFLINE_PHRASES.get(tl)
    if phrases and text in phrases:
        return phrases[text]

    bundle = _get_en_indic_model()
    if bundle is not None:
        try:
            tok, model, ip = bundle
            batch = ip.preprocess_batch([text], src_lang="eng_Latn", tgt_lang=tl)
            inputs = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=512)
            gen = model.generate(**inputs, max_new_tokens=512)
            decoded = tok.batch_decode(gen, skip_special_tokens=True)
            post = ip.postprocess_batch(decoded, lang=tl)
            out = (post[0] if post else text).strip()
            if out and out != text:
                return out
        except Exception:
            pass

    key = os.getenv("GOOGLE_TRANSLATE_KEY", "").strip()
    if key:
        try:
            import httpx

            tgt = _google_cloud_target_lang(tl)
            url = "https://translation.googleapis.com/language/translate/v2"
            params = {"key": key}
            data = {"q": text, "target": tgt, "source": "en", "format": "text"}
            with httpx.Client(timeout=25.0) as client:
                r = client.post(url, params=params, data=data)
                r.raise_for_status()
                j = r.json()
                got = j["data"]["translations"][0]["translatedText"]
                if got:
                    return got
        except Exception:
            pass

    try:
        from deep_translator import GoogleTranslator

        code = _google_cloud_target_lang(tl)
        if code != "en":
            got = GoogleTranslator(source="en", target=code).translate(text)
            if got and got.strip() and got.strip() != text:
                return got.strip()
    except Exception:
        pass

    mm = _mymemory_translate_chunks(text, tl)
    if mm:
        return mm

    if phrases and text in phrases:
        return phrases[text]

    return text + " [Translation unavailable offline]"


class IndicTranslator:
    SUPPORTED_LANGUAGES = {
        "English": "eng_Latn",
        "Hindi": "hin_Deva",
        "Kannada": "kan_Knda",
        "Tamil": "tam_Taml",
        "Telugu": "tel_Telu",
        "Marathi": "mar_Deva",
        "Bengali": "ben_Beng",
        "Gujarati": "guj_Gujr",
        "Malayalam": "mal_Mlym",
        "Punjabi": "pan_Guru",
        "Odia": "ory_Orya",
        "Assamese": "asm_Beng",
        "Urdu": "urd_Arab",
        "Konkani": "kok_Deva",
        "Manipuri": "mni_Mtei",
        "Nepali": "npi_Deva",
        "Sanskrit": "san_Deva",
        "Sindhi": "snd_Arab",
        "Kashmiri": "kas_Arab",
        "Dogri": "doi_Deva",
        "Bodo": "brx_Deva",
        "Santhali": "sat_Olck",
    }

    def detect_language(self, text: str) -> str:
        t = text or ""
        try:
            code = detect(t) if t.strip() else "en"
        except LangDetectException:
            code = ""

        code = (code or "").lower()
        if code in {"en"}:
            return "eng_Latn"
        if code in {"hi", "mr"}:
            return "hin_Deva"
        if code in {"kn"}:
            return "kan_Knda"
        if code in {"ta"}:
            return "tam_Taml"
        if code in {"te"}:
            return "tel_Telu"
        if code in {"bn"}:
            return "ben_Beng"
        if code in {"gu"}:
            return "guj_Gujr"

        # Unicode fallback ranges
        for ch in t:
            cp = ord(ch)
            if 0x0900 <= cp <= 0x097F:
                return "hin_Deva"
            if 0x0C80 <= cp <= 0x0CFF:
                return "kan_Knda"
            if 0x0B80 <= cp <= 0x0BFF:
                return "tam_Taml"
            if 0x0C00 <= cp <= 0x0C7F:
                return "tel_Telu"
            if 0x0980 <= cp <= 0x09FF:
                return "ben_Beng"
        return "eng_Latn"

    def translate_to_english(self, text: str, src_lang: str) -> str:
        if (src_lang or "eng_Latn") == "eng_Latn":
            return text

        # Try IndicTrans2 (offline best-effort).
        try:
            from IndicTransToolkit import IndicProcessor
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            model_name = "ai4bharat/indictrans2-indic-en-dist-200M"
            tok = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            ip = IndicProcessor(inference=True)

            # Chunk by ~512 tokens (use chars for safety)
            chunks = []
            s = (text or "").strip()
            max_chars = 1800
            for i in range(0, len(s), max_chars):
                chunks.append(s[i : i + max_chars])

            outs = []
            for c in chunks:
                batch = ip.preprocess_batch([c], src_lang=src_lang, tgt_lang="eng_Latn")
                inputs = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=512)
                gen = model.generate(**inputs, max_new_tokens=512)
                decoded = tok.batch_decode(gen, skip_special_tokens=True)
                post = ip.postprocess_batch(decoded, lang="eng_Latn")
                outs.append(post[0] if post else "")
            return "\n".join([o for o in outs if o]).strip()
        except Exception:
            pass

        # Fallback: Google Translate API if configured
        key = os.getenv("GOOGLE_TRANSLATE_KEY", "").strip()
        if key:
            try:
                import httpx

                url = "https://translation.googleapis.com/language/translate/v2"
                params = {"key": key}
                data = {"q": text, "target": "en", "format": "text"}
                with httpx.Client(timeout=20) as client:
                    r = client.post(url, params=params, data=data)
                    r.raise_for_status()
                    j = r.json()
                    return j["data"]["translations"][0]["translatedText"]
            except Exception:
                pass

        return (text or "") + "\n\n[Translation unavailable offline; showing original text.]"

    def translate_report(self, report: dict[str, Any], target_lang: str) -> dict[str, Any]:
        tl = str(target_lang or "").strip() or "eng_Latn"
        if tl == "eng_Latn":
            return report

        def translate_text(s: str) -> str:
            return _translate_paragraph_to_target(s, tl)

        out = dict(report)

        # Specific fields to translate
        if "recommended_action" in out:
            out["recommended_action"] = translate_text(str(out["recommended_action"]))
        if "risk_score" in out and isinstance(out["risk_score"], dict):
            rs = dict(out["risk_score"])
            if "recommended_action" in rs:
                rs["recommended_action"] = translate_text(str(rs["recommended_action"]))
            out["risk_score"] = rs

        for item in (out.get("clause_flags") or []):
            if isinstance(item, dict):
                if "explanation" in item:
                    item["explanation"] = translate_text(str(item["explanation"]))
                if "recommended_action" in item:
                    item["recommended_action"] = translate_text(str(item["recommended_action"]))
                if "applicable_law_section" in item:
                    item["applicable_law_section"] = translate_text(str(item["applicable_law_section"]))
                if "risk_category" in item and isinstance(item.get("risk_category"), str):
                    item["risk_category"] = translate_text(str(item["risk_category"]))

        if "court_trail" in out and isinstance(out["court_trail"], dict):
            ct = dict(out["court_trail"])
            pending = int(ct.get("pending_cases", 0) or 0)
            summary = "No active litigation found." if pending == 0 else f"{pending} pending case(s) found; buyer should obtain orders and legal clearance."
            ct["litigation_summary"] = translate_text(summary)
            cases = list(ct.get("cases") or [])
            new_cases: list[Any] = []
            for c in cases:
                if not isinstance(c, dict):
                    new_cases.append(c)
                    continue
                nc = dict(c)
                for fld in ("court_name", "case_type", "current_status"):
                    v = nc.get(fld)
                    if v and isinstance(v, str) and len(v.strip()) > 1:
                        nc[fld] = translate_text(v.strip())
                new_cases.append(nc)
            ct["cases"] = new_cases
            out["court_trail"] = ct

        if "encumbrance" in out and isinstance(out["encumbrance"], dict):
            enc = dict(out["encumbrance"])
            if enc.get("encumbrance_summary"):
                enc["encumbrance_summary"] = translate_text(str(enc.get("encumbrance_summary", "")))
            if enc.get("lender_name") and isinstance(enc.get("lender_name"), str):
                enc["lender_name"] = translate_text(str(enc["lender_name"]))
            out["encumbrance"] = enc

        if "family_tree" in out and isinstance(out["family_tree"], dict):
            issues = out["family_tree"].get("heirship_issues") or []
            if isinstance(issues, list):
                out["family_tree"]["heirship_issues"] = [translate_text(str(x)) for x in issues]

        return out

