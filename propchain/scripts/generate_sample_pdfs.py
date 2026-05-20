from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _deed_page(
    c: canvas.Canvas,
    *,
    title: str,
    seller: str,
    buyer: str,
    survey: str,
    khata: str,
    district: str,
    state: str,
    reg_date: str,
    reg_no: str,
    area: str,
    consideration: str,
    body: str,
) -> None:
    w, h = A4
    y = h - 40
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, title)
    y -= 22
    c.setFont("Helvetica", 10)

    lines = [
        f"Vendor / Seller Name: {seller}",
        f"Vendee / Buyer Name: {buyer}",
        f"Survey No.: {survey}",
        f"Khata No.: {khata}",
        f"District: {district}",
        f"State: {state}",
        f"Registration Date: {reg_date}",
        f"Registration No.: {reg_no}",
        f"Property Area: {area}",
        f"Sale Consideration: {consideration}",
        "",
        "PROPERTY SCHEDULE",
        "North: Road",
        "South: Adjacent Site No. 12",
        "East: Adjacent Site No. 14",
        "West: Adjacent Site No. 10",
        "",
        "RECITALS / OPERATIVE PART",
        body,
    ]

    for line in lines:
        if y < 60:
            c.showPage()
            y = h - 40
            c.setFont("Helvetica", 10)
        c.drawString(40, y, line[:120])
        y -= 14


def write_pdf(path: Path, pages: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=A4)
    for p in pages:
        _deed_page(c, **p)
        c.showPage()
    c.save()


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out_dir = root / "frontend" / "public" / "samples"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Case 01 — clean title (LOW)
    write_pdf(
        out_dir / "sample_case_01_clean_title.pdf",
        [
            {
                "title": "SALE DEED (DEMO SAMPLE — CASE 01 CLEAN TITLE)",
                "seller": "Ramesh Gowda",
                "buyer": "Demo Buyer",
                "survey": "124/3",
                "khata": "KTH-7781",
                "district": "Bengaluru Urban",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-778812",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "The Vendor hereby sells the scheduled property to the Vendee for the consideration stated above. "
                    "The Vendor confirms receipt of the full consideration and hands over peaceful possession. "
                    "All taxes and dues up to the date of registration are paid by the Vendor."
                ),
            },
            {
                "title": "ANNEXURE (CHAIN SNAPSHOT)",
                "seller": "Ramesh Gowda",
                "buyer": "Demo Buyer",
                "survey": "124/3",
                "khata": "KTH-7781",
                "district": "Bengaluru Urban",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-778812",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "Prior registered sale deed references are consistent with the disclosed chain. "
                    "No interim injunction or stay is disclosed in the supporting documents attached to this demo sample."
                ),
            },
        ],
    )

    # Case 02 — litigation / injunction risk (HIGH)
    write_pdf(
        out_dir / "sample_case_02_active_litigation.pdf",
        [
            {
                "title": "SALE DEED (DEMO SAMPLE — CASE 02 LITIGATION)",
                "seller": "Venkatesh Murthy",
                "buyer": "Demo Buyer",
                "survey": "48/2A",
                "khata": "KTH-2210",
                "district": "Bengaluru Urban",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-221099",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "The Vendor states that the property is free from encumbrances except as disclosed. "
                    "The deed references an earlier agreement to sell dated 10/01/2023 which is not fully reflected in the "
                    "attached index of documents (demo trigger for undisclosed prior / chain mismatch review)."
                ),
            },
            {
                "title": "COURT CONTEXT (NARRATIVE DEMO TEXT)",
                "seller": "Venkatesh Murthy",
                "buyer": "Demo Buyer",
                "survey": "48/2A",
                "khata": "KTH-2210",
                "district": "Bengaluru Urban",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-221099",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "A civil suit is pending before City Civil Court, Bengaluru, concerning schedule property alienation. "
                    "An interim order records a temporary injunction restraining transfer pending disposal (demo narrative)."
                ),
            },
        ],
    )

    # Case 03 — mortgage / undischarged (HIGH)
    write_pdf(
        out_dir / "sample_case_03_mortgage_undischarged.pdf",
        [
            {
                "title": "SALE DEED (DEMO SAMPLE — CASE 03 MORTGAGE)",
                "seller": "Lakshmi Devi",
                "buyer": "Demo Buyer",
                "survey": "78/1",
                "khata": "MY-KH-1099",
                "district": "Mysuru",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-330011",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "The Vendor confirms creation of a mortgage/charge in favour of State Bank of India dated 12/09/2019 "
                    "for Rs. 32,00,000. The Vendor states that discharge certificate will be provided before registration "
                    "(demo: undischarged mortgage remains in mock CERSAI/SRO dataset)."
                ),
            },
            {
                "title": "ENCUMBRANCE NOTE (DEMO TEXT)",
                "seller": "Lakshmi Devi",
                "buyer": "Demo Buyer",
                "survey": "78/1",
                "khata": "MY-KH-1099",
                "district": "Mysuru",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-330011",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "Mock CERSAI extract indicates an active mortgage with no discharge recorded as of the verification date. "
                    "Buyer should obtain lender NOC / discharge before completion."
                ),
            },
        ],
    )

    # Case 04 — heirship / HUF / missing consent (HIGH)
    write_pdf(
        out_dir / "sample_case_04_heirship_missing_consent.pdf",
        [
            {
                "title": "SALE DEED (DEMO SAMPLE — CASE 04 HEIRSHIP)",
                "seller": "Suresh Kumar",
                "buyer": "Demo Buyer",
                "survey": "33/4B",
                "khata": "TMK-4401",
                "district": "Tumakuru",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-440122",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "The property is stated to be ancestral / joint family property. A family arrangement is referenced but "
                    "partition deed registration details are incomplete. Daughter/heir Priya Suresh is not listed as "
                    "executant despite coparcenary interest (post-2005 amendment narrative for demo)."
                ),
            },
            {
                "title": "HEIRSHIP / PARTITION CLAUSE (DEMO TEXT)",
                "seller": "Suresh Kumar",
                "buyer": "Demo Buyer",
                "survey": "33/4B",
                "khata": "TMK-4401",
                "district": "Tumakuru",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-440122",
                "area": "1200 sq ft",
                "consideration": "Rs. 65,00,000",
                "body": (
                    "The Vendor represents that all legal heirs have consented; however, the schedule of signatures does not "
                    "include Priya Suresh. A civil suit concerning partition/status quo is pending (demo narrative)."
                ),
            },
        ],
    )

    # Case 05 — undervaluation + EC gap (MEDIUM)
    write_pdf(
        out_dir / "sample_case_05_undervaluation_ec_gap.pdf",
        [
            {
                "title": "SALE DEED (DEMO SAMPLE — CASE 05 UNDERVALUATION)",
                "seller": "Anand Reddy",
                "buyer": "Demo Buyer",
                "survey": "56/7",
                "khata": "DWD-8822",
                "district": "Dharwad",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-882233",
                "area": "1200 sq ft",
                "consideration": "Rs. 7,00,000",
                "body": (
                    "The parties declare that the market value for stamp duty is Rs. 12,00,000 but the sale consideration is "
                    "Rs. 7,00,000 (demo trigger for undervaluation / circle rate mismatch scrutiny)."
                ),
            },
            {
                "title": "ENCUMBRANCE CERTIFICATE SNIPPET (DEMO TEXT)",
                "seller": "Anand Reddy",
                "buyer": "Demo Buyer",
                "survey": "56/7",
                "khata": "DWD-8822",
                "district": "Dharwad",
                "state": "Karnataka",
                "reg_date": "12/04/2024",
                "reg_no": "REG-882233",
                "area": "1200 sq ft",
                "consideration": "Rs. 7,00,000",
                "body": (
                    "EC period from 01/01/2001 to 01/01/2018 (17 years). EC gap flag should be true because period is under "
                    "30 years. Prior lien with Karnataka Bank is mentioned as discharged on 11-07-2023 (demo narrative)."
                ),
            },
        ],
    )

    print(f"Wrote sample PDFs to: {out_dir}")


if __name__ == "__main__":
    main()
