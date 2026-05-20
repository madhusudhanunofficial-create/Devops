from __future__ import annotations

import base64
import io
import os
from datetime import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_NOTO_REGISTERED: dict[str, str] | None = None


def _try_register_noto() -> dict[str, str]:
    """
    Best-effort font registration for Indic scripts.
    Returns mapping from ISO code suffix hints to font names.
    """
    global _NOTO_REGISTERED
    if _NOTO_REGISTERED is not None:
        return _NOTO_REGISTERED
    fonts = {
        "Deva": "NotoSansDevanagari-Regular.ttf",
        "Knda": "NotoSansKannada-Regular.ttf",
        "Taml": "NotoSansTamil-Regular.ttf",
        "Telu": "NotoSansTelugu-Regular.ttf",
    }
    registered: dict[str, str] = {}
    # Search common Windows font dirs and local working dir.
    candidates = [os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"), os.getcwd(), "/usr/share/fonts", "/app/fonts"]
    for suffix, filename in fonts.items():
        for d in candidates:
            p = os.path.join(d, filename)
            if os.path.exists(p):
                name = filename.replace(".ttf", "")
                try:
                    pdfmetrics.registerFont(TTFont(name, p))
                    registered[suffix] = name
                except Exception:
                    pass
                break
    _NOTO_REGISTERED = registered
    return registered


def _truncate(s: Any, max_len: int) -> str:
    t = "" if s is None else str(s)
    if len(t) <= max_len:
        return t
    return t[: max_len - 3] + "..."


class ReportGenerator:
    def __init__(self) -> None:
        # Indic fonts are registered lazily on first non-English report (saves disk I/O).
        pass

    def _font_for_lang(self, lang: str) -> tuple[str, str]:
        # Return (fontName, noteIfAny)
        if not lang or lang == "eng_Latn":
            return "Helvetica", ""
        registered = _try_register_noto()
        suffix = lang.split("_")[-1] if "_" in lang else ""
        if suffix in registered:
            return registered[suffix], ""
        return "Helvetica", "Note: Indic font not found; using Helvetica fallback."

    def generate(self, data: dict[str, Any]) -> bytes:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            # Faster builds for demo-sized reports (slightly larger PDFs).
            compress=False,
        )

        lang = data.get("language", "eng_Latn")
        font, font_note = self._font_for_lang(lang)

        styles = {
            "title": ParagraphStyle("title", fontName=font, fontSize=20, leading=24, textColor=colors.white),
            "h": ParagraphStyle("h", fontName=font, fontSize=14, leading=18, textColor=colors.HexColor("#0f172a")),
            "p": ParagraphStyle("p", fontName=font, fontSize=10, leading=14, textColor=colors.black),
            "small": ParagraphStyle("small", fontName=font, fontSize=8, leading=10, textColor=colors.grey),
        }

        property_details = data.get("property_details") or {}
        risk = data.get("risk_score") or {}
        blockchain = data.get("blockchain") or {}
        court = data.get("court_trail") or {}
        enc = data.get("encumbrance") or {}
        family = data.get("family_tree") or {}
        flags = data.get("clause_flags") or []

        score = int(risk.get("risk_score", 0) or 0)
        level = (risk.get("risk_level", "LOW") or "LOW").upper()
        score_color = colors.HexColor("#16a34a") if score < 40 else (colors.HexColor("#d97706") if score < 70 else colors.HexColor("#dc2626"))

        elements = []

        # PAGE 1 — Cover
        elements.append(
            Table(
                [[Paragraph("PROPCHAIN", styles["title"])]],
                colWidths=[doc.width],
                style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0b2a4a")), ("PADDING", (0, 0), (-1, -1), 10)]),
            )
        )
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"<b>Property ID:</b> {property_details.get('property_id','')}", styles["p"]))
        elements.append(Paragraph(f"<b>District/State:</b> {property_details.get('district','')} / {property_details.get('state','')}", styles["p"]))
        elements.append(Spacer(1, 8))
        elements.append(
            Table(
                [
                    [
                        Paragraph(f"<b>Risk Score</b><br/><font size='28' color='{score_color.hexval()}'>{score}</font>", styles["p"]),
                        Paragraph(f"<b>Risk Level</b><br/>{level}", styles["p"]),
                    ]
                ],
                colWidths=[doc.width * 0.6, doc.width * 0.4],
                style=TableStyle(
                    [
                        ("BOX", (0, 0), (-1, -1), 1, colors.lightgrey),
                        ("BACKGROUND", (0, 0), (-1, -1), colors.whitesmoke),
                        ("PADDING", (0, 0), (-1, -1), 10),
                    ]
                ),
            )
        )
        elements.append(Spacer(1, 8))
        elements.append(Paragraph(f"<b>Verification Date:</b> {data.get('completed_at') or datetime.utcnow().isoformat()}", styles["p"]))
        elements.append(Paragraph(f"<b>Blockchain Tx:</b> {blockchain.get('tx_hash','')}", styles["p"]))

        qr_b64 = (blockchain.get("qr_code_base64") or "").strip()
        if qr_b64:
            try:
                img = Image(io.BytesIO(base64.b64decode(qr_b64)))
                img.drawHeight = 32 * mm
                img.drawWidth = 32 * mm
                elements.append(Spacer(1, 10))
                elements.append(img)
            except Exception:
                pass
        if font_note:
            elements.append(Spacer(1, 6))
            elements.append(Paragraph(font_note, styles["small"]))

        elements.append(PageBreak())

        # PAGE 2 — Litigation + encumbrance + heirship + flags (single layout pass, fewer breaks)
        elements.append(Paragraph("LITIGATION FINDINGS", styles["h"]))
        elements.append(Spacer(1, 8))
        cases = court.get("cases") or []
        max_cases = int((os.getenv("PROPCHAIN_REPORT_MAX_CASE_ROWS", "40") or "40"))
        if not cases:
            elements.append(Paragraph("No active litigation found", styles["p"]))
        else:
            header = ["CNR Number", "Court", "Case Type", "Status", "Filing Date", "Next Hearing"]
            rows = [header]
            for c in cases[:max_cases]:
                rows.append(
                    [
                        _truncate(c.get("cnr_number", ""), 80),
                        _truncate(c.get("court_name", ""), 120),
                        _truncate(c.get("case_type", ""), 60),
                        _truncate(c.get("current_status", ""), 40),
                        _truncate(c.get("filing_date", ""), 24),
                        _truncate(c.get("next_hearing_date", ""), 24),
                    ]
                )
            if len(cases) > max_cases:
                rows.append(["…", f"{len(cases) - max_cases} more not shown", "", "", "", ""])
            tbl = Table(rows, colWidths=[doc.width * 0.22, doc.width * 0.18, doc.width * 0.12, doc.width * 0.12, doc.width * 0.18, doc.width * 0.18])
            ts = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("FONTNAME", (0, 0), (-1, -1), font),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
            # Highlight pending rows
            for i, row in enumerate(rows[1:], start=1):
                if str(row[3]).upper() == "PENDING":
                    ts.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fee2e2")))
            tbl.setStyle(TableStyle(ts))
            elements.append(tbl)

        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"Court trail SHA-256: {_truncate(court.get('court_trail_hash',''), 200)}", styles["small"]))

        elements.append(Spacer(1, 12))
        elements.append(Paragraph("ENCUMBRANCE AND FAMILY TREE", styles["h"]))
        elements.append(Spacer(1, 8))
        elements.append(Paragraph(f"<b>Encumbrance:</b> {_truncate(enc.get('encumbrance_summary',''), 2000)}", styles["p"]))
        if enc.get("mortgage_found"):
            elements.append(
                Paragraph(
                    f"<b>Lender:</b> {enc.get('lender_name','')} | <b>Loan:</b> Rs. {enc.get('loan_amount',0)} | <b>Discharged:</b> {enc.get('discharge_found',False)}",
                    styles["p"],
                )
            )
        elements.append(Spacer(1, 6))
        issues = family.get("heirship_issues") or []
        elements.append(Paragraph("<b>Family tree / heirship notes:</b>", styles["p"]))
        if not issues:
            elements.append(Paragraph("No heirship issues detected in demo rules.", styles["p"]))
        else:
            max_issues = int((os.getenv("PROPCHAIN_REPORT_MAX_HEIRSHIP_ISSUES", "25") or "25"))
            for it in (issues if isinstance(issues, list) else [])[:max_issues]:
                elements.append(Paragraph(f"- {_truncate(it, 500)}", styles["p"]))

        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Flagged clauses", styles["h"]))
        max_flags = int((os.getenv("PROPCHAIN_REPORT_MAX_CLAUSE_FLAGS", "12") or "12"))
        if not flags:
            elements.append(Paragraph("No clause-level legal risks flagged.", styles["p"]))
        else:
            for f in flags[:max_flags]:
                expl = _truncate(f.get("explanation", ""), 900)
                law = _truncate(f.get("applicable_law_section", ""), 200)
                act = _truncate(f.get("recommended_action", ""), 400)
                elements.append(
                    Paragraph(
                        f"<b>{_truncate(f.get('clause_id',''), 20)}</b> [{_truncate(f.get('risk_category',''), 40)}] <b>{_truncate(f.get('risk_level',''), 10)}</b><br/>{expl}<br/><i>{law}</i><br/>{act}",
                        styles["p"],
                    )
                )
                elements.append(Spacer(1, 6))

        elements.append(PageBreak())

        # PAGE 3 — Blockchain certificate (QR already on cover; avoid second decode + huge raster)
        elements.append(Paragraph("BLOCKCHAIN CERTIFICATE", styles["h"]))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"<b>Network:</b> {blockchain.get('network','')}", styles["p"]))
        elements.append(Paragraph(f"<b>Contract:</b> {blockchain.get('contract_address','')}", styles["p"]))
        elements.append(Paragraph(f"<b>Tx Hash:</b> {blockchain.get('tx_hash','')}", styles["p"]))
        elements.append(
            Paragraph(
                "Verification QR code is shown on the cover page. Scan it to open the verification URL.",
                styles["p"],
            )
        )
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"SHA-256 document hash: {blockchain.get('document_hash_hex','')}", styles["small"]))
        elements.append(Paragraph("Legal disclaimer: This report is generated for informational purposes and does not constitute legal advice. Buyers must obtain independent legal opinion before purchase.", styles["small"]))

        doc.build(elements)
        return buf.getvalue()

