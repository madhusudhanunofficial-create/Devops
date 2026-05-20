import csv
import json
import os
import random


def _ensure_dirs(base: str) -> None:
    for p in [
        "training",
        "demo_cases",
        "mock_db",
        "legal",
    ]:
        os.makedirs(os.path.join(base, p), exist_ok=True)


def generate_training_csv(base: str) -> None:
    random.seed(42)
    path = os.path.join(base, "training", "risk_training_data.csv")
    cols = [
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
        "label",
    ]

    def make_row(level: str):
        if level == "LOW":
            return [
                0,
                0,
                random.choice([0, 0, 0, 2]),
                1,
                random.randint(30, 40),
                0,
                0,
                0,
                0,
                random.choice([0, 0, 1]),
                random.randint(0, 10),
                random.randint(0, 12),
                round(random.uniform(88, 100), 2),
                random.choice([0, 0, 1]),
                random.choice([0, 0, 1, 2]),
                "LOW",
            ]
        if level == "MEDIUM":
            litigation_count = random.choice([0, 1])
            return [
                litigation_count,
                0 if litigation_count == 0 else random.choice([1, 2]),
                random.choice([0, 1, 2, 3]),
                random.choice([0, 1]),
                random.randint(18, 35),
                random.choice([0, 1]),
                random.randint(0, 2),
                random.choice([0, 1]),
                random.choice([0, 1]),
                random.randint(0, 3),
                random.randint(10, 25),
                random.randint(3, 25),
                round(random.uniform(75, 95), 2),
                random.randint(0, 2),
                random.randint(1, 5),
                "MEDIUM",
            ]
        # HIGH
        return [
            random.randint(1, 3),
            random.choice([1, 2]),
            random.choice([1, 3, 4]),
            0,
            random.randint(5, 25),
            1,
            random.randint(1, 4),
            random.choice([0, 1]),
            random.choice([0, 1]),
            random.randint(2, 6),
            random.randint(20, 55),
            random.randint(10, 45),
            round(random.uniform(55, 85), 2),
            random.randint(1, 4),
            random.randint(3, 10),
            "HIGH",
        ]

    rows = [make_row("LOW") for _ in range(80)] + [make_row("MEDIUM") for _ in range(60)] + [
        make_row("HIGH") for _ in range(60)
    ]
    random.shuffle(rows)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)


def generate_mock_db(base: str) -> None:
    properties = [
        {
            "survey_number": "124/3",
            "district": "Bengaluru Urban",
            "state": "Karnataka",
            "owner_name": "Ramesh Gowda",
            "khata_number": "KTH-7781",
            "encumbrance_type": "NONE",
            "mortgage": None,
        },
        {
            "survey_number": "48/2A",
            "district": "Bengaluru Urban",
            "state": "Karnataka",
            "owner_name": "Venkatesh Murthy",
            "khata_number": "KTH-2210",
            "encumbrance_type": "NONE",
            "mortgage": None,
        },
        {
            "survey_number": "78/1",
            "district": "Mysuru",
            "state": "Karnataka",
            "owner_name": "Lakshmi Devi",
            "khata_number": "MY-KH-1099",
            "encumbrance_type": "MORTGAGE",
            "mortgage": {
                "lender_name": "State Bank of India",
                "loan_amount": 3200000,
                "mortgage_date": "12/09/2019",
                "discharge_found": False,
                "discharge_date": "",
            },
        },
        {
            "survey_number": "33/4B",
            "district": "Tumakuru",
            "state": "Karnataka",
            "owner_name": "Suresh Kumar",
            "khata_number": "TMK-4401",
            "encumbrance_type": "NONE",
            "mortgage": None,
        },
        {
            "survey_number": "56/7",
            "district": "Dharwad",
            "state": "Karnataka",
            "owner_name": "Anand Reddy",
            "khata_number": "DWD-8822",
            "encumbrance_type": "LIEN",
            "mortgage": {
                "lender_name": "Karnataka Bank",
                "loan_amount": 850000,
                "mortgage_date": "03-02-2021",
                "discharge_found": True,
                "discharge_date": "11-07-2023",
            },
        },
        {
            "survey_number": "12/9",
            "district": "Mandya",
            "state": "Karnataka",
            "owner_name": "Geetha Srinivas",
            "khata_number": "MDY-0102",
            "encumbrance_type": "ATTACHMENT",
            "mortgage": None,
        },
        {
            "survey_number": "201/5",
            "district": "Udupi",
            "state": "Karnataka",
            "owner_name": "Prakash Shetty",
            "khata_number": "UDP-778",
            "encumbrance_type": "MORTGAGE",
            "mortgage": {
                "lender_name": "HDFC Ltd",
                "loan_amount": 5400000,
                "mortgage_date": "18.05.2020",
                "discharge_found": False,
                "discharge_date": "",
            },
        },
        {
            "survey_number": "9/1",
            "district": "Belagavi",
            "state": "Karnataka",
            "owner_name": "Mahantesh Patil",
            "khata_number": "BLG-991",
            "encumbrance_type": "NONE",
            "mortgage": None,
        },
        {
            "survey_number": "67/3",
            "district": "Ballari",
            "state": "Karnataka",
            "owner_name": "Shivappa",
            "khata_number": "BAL-771",
            "encumbrance_type": "MULTIPLE",
            "mortgage": {
                "lender_name": "Canara Bank",
                "loan_amount": 1250000,
                "mortgage_date": "22/08/2018",
                "discharge_found": False,
                "discharge_date": "",
            },
        },
        {
            "survey_number": "144/2",
            "district": "Shivamogga",
            "state": "Karnataka",
            "owner_name": "Nagaraj",
            "khata_number": "SMG-221",
            "encumbrance_type": "NONE",
            "mortgage": None,
        },
    ]
    with open(os.path.join(base, "mock_db", "karnataka_properties.json"), "w", encoding="utf-8") as f:
        json.dump(properties, f, ensure_ascii=False, indent=2)

    ecourts = [
        {
            "cnr_number": "KA-BG-01-000123-2023",
            "court_name": "City Civil Court",
            "court_complex": "Bengaluru City Civil Court Complex",
            "judge_name": "Hon'ble Sri. S. Narayan",
            "case_type": "OS",
            "applicable_act": "Specific Relief Act, 1963",
            "petitioner_name": "Venkatesh Murthy",
            "respondent_name": "Suresh Kumar",
            "filing_date": "14/03/2023",
            "current_status": "PENDING",
            "next_hearing_date": "21/06/2026",
            "all_hearing_dates": [
                "14/03/2023",
                "10/07/2023",
                "02/12/2023",
                "18/04/2024",
                "09/11/2024",
                "15/02/2025",
                "01/09/2025",
            ],
            "last_order_text": "Temporary injunction granted restraining alienation of Schedule-A property pending disposal of the suit.",
            "linked_cases": ["KA-BG-01-000555-2024"],
            "respondent_aliases": ["Suresh K Kumar", "Suresh"],
            "petitioner_aliases": ["Venkatesh M", "Venkatesh"],
            "district": "Bengaluru Urban",
            "state": "Karnataka",
        },
        {
            "cnr_number": "KA-MY-02-000877-2020",
            "court_name": "District Court",
            "court_complex": "Mysuru District Court",
            "judge_name": "Smt. R. Hemalatha",
            "case_type": "CS",
            "applicable_act": "Transfer of Property Act, 1882",
            "petitioner_name": "Lakshmi Devi",
            "respondent_name": "State Bank of India",
            "filing_date": "05/10/2020",
            "current_status": "PENDING",
            "next_hearing_date": "09/07/2026",
            "all_hearing_dates": [
                "05/10/2020",
                "13/01/2021",
                "22/06/2021",
                "04/12/2021",
                "28/03/2022",
                "11/08/2022",
                "19/01/2023",
                "17/10/2023",
                "08/05/2024",
                "14/01/2025",
                "20/11/2025",
            ],
            "last_order_text": "Matter posted for objections; loan documents to be produced. No stay on enforcement recorded.",
            "linked_cases": [],
            "respondent_aliases": ["SBI"],
            "petitioner_aliases": ["Smt Lakshmi D"],
            "district": "Mysuru",
            "state": "Karnataka",
        },
        {
            "cnr_number": "KA-TK-01-000099-2022",
            "court_name": "Senior Civil Judge Court",
            "court_complex": "Tumakuru Court Complex",
            "judge_name": "Sri. P. Raghavendra",
            "case_type": "OS",
            "applicable_act": "Hindu Succession Act, 1956",
            "petitioner_name": "Priya Suresh",
            "respondent_name": "Suresh Kumar",
            "filing_date": "12-02-2022",
            "current_status": "PENDING",
            "next_hearing_date": "30-06-2026",
            "all_hearing_dates": [
                "12-02-2022",
                "20-05-2022",
                "07-09-2022",
                "23-01-2023",
                "10-07-2023",
                "05-12-2023",
                "18-04-2024",
                "02-10-2024",
                "11-03-2025",
                "19-12-2025",
            ],
            "last_order_text": "Court directed parties to maintain status quo regarding joint family property. Partition claim by daughter to be adjudicated.",
            "linked_cases": [],
            "respondent_aliases": ["Suresh K"],
            "petitioner_aliases": ["Priya"],
            "district": "Tumakuru",
            "state": "Karnataka",
        },
        {
            "cnr_number": "KA-DW-01-000321-2019",
            "court_name": "Civil Judge Court",
            "court_complex": "Dharwad Court Complex",
            "judge_name": "Sri. A. B. Kulkarni",
            "case_type": "OS",
            "applicable_act": "Indian Contract Act, 1872",
            "petitioner_name": "Karnataka Bank",
            "respondent_name": "Anand Reddy",
            "filing_date": "19/08/2019",
            "current_status": "DISPOSED",
            "next_hearing_date": "",
            "all_hearing_dates": ["19/08/2019", "11/12/2019", "02/03/2020", "17/07/2020", "28/02/2021"],
            "last_order_text": "Suit decreed; borrower directed to clear outstanding dues. Attachment lifted upon compliance.",
            "linked_cases": [],
            "respondent_aliases": ["Anand R"],
            "petitioner_aliases": ["K'taka Bank"],
            "district": "Dharwad",
            "state": "Karnataka",
        },
        {
            "cnr_number": "KA-BG-01-000777-2021",
            "court_name": "High Court of Karnataka",
            "court_complex": "High Court Building",
            "judge_name": "Hon'ble Justice M. Prasad",
            "case_type": "Writ Petition",
            "applicable_act": "Constitution of India",
            "petitioner_name": "Ramesh Gowda",
            "respondent_name": "BBMP",
            "filing_date": "07.06.2021",
            "current_status": "DISPOSED",
            "next_hearing_date": "",
            "all_hearing_dates": ["07.06.2021", "22.07.2021", "10.09.2021"],
            "last_order_text": "Petition disposed; BBMP directed to consider khata transfer in accordance with law. No restraint on sale.",
            "linked_cases": [],
            "respondent_aliases": [],
            "petitioner_aliases": ["Ramesh G"],
            "district": "Bengaluru Urban",
            "state": "Karnataka",
        },
        {
            "cnr_number": "KA-MA-01-000210-2023",
            "court_name": "Civil Judge Court",
            "court_complex": "Mandya Court Complex",
            "judge_name": "Smt. L. Deepa",
            "case_type": "OS",
            "applicable_act": "Karnataka Land Revenue Act, 1964",
            "petitioner_name": "Geetha Srinivas",
            "respondent_name": "State of Karnataka",
            "filing_date": "09/01/2023",
            "current_status": "APPEALED",
            "next_hearing_date": "18/08/2026",
            "all_hearing_dates": ["09/01/2023", "22/03/2023", "14/07/2023", "20/11/2023", "08/04/2024"],
            "last_order_text": "Appeal admitted against attachment proceedings; interim stay granted on further coercive steps.",
            "linked_cases": [],
            "respondent_aliases": [],
            "petitioner_aliases": ["Geetha S"],
            "district": "Mandya",
            "state": "Karnataka",
        },
        {
            "cnr_number": "KA-UD-01-000450-2020",
            "court_name": "District Court",
            "court_complex": "Udupi District Court",
            "judge_name": "Sri. K. S. Shetty",
            "case_type": "OS",
            "applicable_act": "Transfer of Property Act, 1882",
            "petitioner_name": "HDFC Ltd",
            "respondent_name": "Prakash Shetty",
            "filing_date": "18/12/2020",
            "current_status": "PENDING",
            "next_hearing_date": "05/09/2026",
            "all_hearing_dates": [
                "18/12/2020",
                "10/03/2021",
                "29/06/2021",
                "17/11/2021",
                "09/05/2022",
                "12/10/2022",
                "03/04/2023",
                "14/09/2023",
                "20/02/2024",
                "19/07/2024",
                "11/01/2025",
                "08/06/2025",
                "10/12/2025",
            ],
            "last_order_text": "Court recorded mortgage and directed borrower to file statement; no injunction on sale noted but charge subsists.",
            "linked_cases": [],
            "respondent_aliases": ["Prakash S"],
            "petitioner_aliases": [],
            "district": "Udupi",
            "state": "Karnataka",
        },
        {
            "cnr_number": "KA-BG-01-000555-2024",
            "court_name": "City Civil Court",
            "court_complex": "Bengaluru City Civil Court Complex",
            "judge_name": "Hon'ble Sri. S. Narayan",
            "case_type": "IA",
            "applicable_act": "Code of Civil Procedure, 1908",
            "petitioner_name": "Venkatesh Murthy",
            "respondent_name": "Suresh Kumar",
            "filing_date": "02/04/2024",
            "current_status": "PENDING",
            "next_hearing_date": "21/06/2026",
            "all_hearing_dates": ["02/04/2024", "15/05/2024", "29/08/2024", "12/01/2025", "07/10/2025"],
            "last_order_text": "Application for contempt listed. Alleged violation of injunction regarding schedule property.",
            "linked_cases": ["KA-BG-01-000123-2023"],
            "respondent_aliases": ["Suresh"],
            "petitioner_aliases": ["Venkatesh"],
            "district": "Bengaluru Urban",
            "state": "Karnataka",
        },
    ]
    with open(os.path.join(base, "mock_db", "ecourts_mock_responses.json"), "w", encoding="utf-8") as f:
        json.dump(ecourts, f, ensure_ascii=False, indent=2)


def generate_hsa_rules(base: str) -> None:
    hsa = {
        "act": "Hindu Succession Act, 1956 (as amended 2005)",
        "class_I_heirs": [
            "son",
            "daughter",
            "widow",
            "mother",
            "son of predeceased son",
            "daughter of predeceased son",
            "widow of predeceased son",
            "son of predeceased daughter",
            "daughter of predeceased daughter",
            "widow of predeceased son of a predeceased son",
        ],
        "class_II_heirs_order": [
            {"entry": 1, "heirs": ["father"]},
            {"entry": 2, "heirs": ["brother", "sister", "son's daughter's son", "son's daughter's daughter"]},
            {
                "entry": 3,
                "heirs": [
                    "daughter's son's son",
                    "daughter's son's daughter",
                    "daughter's daughter's son",
                    "daughter's daughter's daughter",
                ],
            },
        ],
        "post_2005_amendment": {
            "daughters_coparcenary": True,
            "notes": "Daughter of a coparcener becomes a coparcener in her own right by birth with same rights and liabilities as a son.",
        },
        "representation_rule": "If a Class I heir is deceased, their children take the share by representation.",
        "consent_requirement": "All living Class I heirs must consent/sign for valid transfer when property devolved by intestate succession.",
        "huf_rules": {
            "undivided_share_risk": "If property is part of an HUF and partition is not proved, alienation without consent is high risk.",
        },
    }
    with open(os.path.join(base, "legal", "hsa_rules.json"), "w", encoding="utf-8") as f:
        json.dump(hsa, f, ensure_ascii=False, indent=2)


def generate_demo_cases(base: str) -> None:
    random.seed(7)
    # Each demo case mirrors backend output shape used in demo mode.
    cases = []

    def mk_base(case_id: str, seller: str, survey: str, district: str, risk_score: int, risk_level: str):
        return {
            "case_id": case_id,
            "property_id": f"KA-{district.split()[0][:2].upper()}-{survey.replace('/', '-')}",
            "extracted_fields": {
                "seller_name": seller,
                "buyer_name": "Demo Buyer",
                "survey_number": survey,
                "khata_number": "",
                "property_area": "1200",
                "property_area_unit": "sq ft",
                "registration_date": "12/04/2024",
                "district": district,
                "state": "Karnataka",
                "registration_number": f"REG-{random.randint(10000, 99999)}",
                "property_schedule": "North: Road; South: Site 12; East: Site 14; West: Site 10",
                "consideration_amount": "Rs. 65,00,000",
                "document_type": "Sale Deed",
                "raw_text": "",
                "page_count": 12,
                "extraction_method": "native_pdf",
            },
            "clauses": [],
            "clause_flags": [],
            "court_trail": {
                "cases": [],
                "total_cases": 0,
                "pending_cases": 0,
                "disposed_cases": 0,
                "is_high_risk": False,
                "court_trail_hash": "",
                "searched_names": [seller],
            },
            "encumbrance": {
                "property_found": True,
                "mortgage_found": False,
                "lender_name": "",
                "loan_amount": 0,
                "mortgage_date": "",
                "discharge_found": False,
                "discharge_date": "",
                "lien_found": False,
                "attachment_found": False,
                "encumbrance_type": "NONE",
                "encumbrance_summary": "No registered encumbrances found in mock CERSAI/SRO data.",
                "encumbrance_risk_level": "LOW",
                "undischarged_amount": 0,
            },
            "family_tree": {
                "heir_chain": [],
                "missing_consent_signatures": [],
                "undivided_huf_share": False,
                "benami_suspect": False,
                "disputed_partition": False,
                "heirship_risk_level": "LOW",
                "heirship_issues": [],
            },
            "d3_tree": {
                "name": seller,
                "status": "alive",
                "color": "green",
                "children": [],
            },
            "features": {},
            "risk_score": {"risk_score": risk_score, "risk_level": risk_level},
            "language": "eng_Latn",
        }

    # Case 01: clean
    c1 = mk_base("case_01_clean", "Ramesh Gowda", "124/3", "Bengaluru Urban", 25, "LOW")
    c1["features"] = {
        "litigation_count": 0,
        "litigation_status": 0,
        "encumbrance_type_encoded": 0,
        "discharge_found": 1,
        "ec_period_years": 35,
        "heir_disputes": 0,
        "missing_consent_count": 0,
        "huf_undivided": 0,
        "benami_indicator": 0,
        "docs_missing_count": 0,
        "sale_below_circle_rate_pct": 5,
        "deed_age_years": 2,
        "seller_name_match_confidence": 95,
        "linked_cases_count": 0,
        "llm_clause_flag_count": 0,
    }
    c1["d3_tree"] = {
        "name": "Late Gowda Narayana",
        "status": "deceased",
        "color": "grey",
        "children": [
            {
                "name": "Ramesh Gowda",
                "relation_to_parent": "son",
                "status": "alive",
                "color": "green",
                "children": [],
            }
        ],
    }
    cases.append(c1)

    # Case 02: prior civil record + clause flag (curated MEDIUM overall risk)
    c2 = mk_base("case_02_litigation", "Venkatesh Murthy", "48/2A", "Bengaluru Urban", 43, "MEDIUM")
    c2["court_trail"]["cases"] = [
        {
            "cnr_number": "KA-BG-01-000123-2023",
            "court_name": "City Civil Court",
            "court_complex": "Bengaluru City Civil Court Complex",
            "judge_name": "Hon'ble Sri. S. Narayan",
            "case_type": "OS",
            "applicable_act": "Specific Relief Act, 1963",
            "petitioner_name": "Venkatesh Murthy",
            "respondent_name": "Suresh Kumar",
            "filing_date": "14/03/2023",
            "current_status": "DISPOSED",
            "next_hearing_date": "",
            "all_hearing_dates": ["14/03/2023", "10/07/2023", "02/12/2023"],
            "hearing_count": 3,
            "last_order_text": "Suit dismissed as compromised; parties recorded no restraint on alienation of the schedule property.",
            "last_order_summary": "Matter disposed without a restraint on sale; verify final orders and chain of title.",
            "linked_cases": ["KA-BG-01-000555-2024"],
            "is_property_related": True,
            "has_interim_injunction": False,
        }
    ]
    c2["court_trail"]["total_cases"] = 1
    c2["court_trail"]["pending_cases"] = 0
    c2["court_trail"]["disposed_cases"] = 1
    c2["court_trail"]["is_high_risk"] = False
    c2["clause_flags"] = [
        {
            "clause_id": "C004",
            "risk_category": "UNDISCLOSED_PRIOR",
            "risk_level": "MEDIUM",
            "explanation": "The deed references a prior agreement not reflected in the disclosed chain of title. This can indicate an undisclosed competing claim.",
            "applicable_law_section": "Section 54, Transfer of Property Act, 1882",
            "recommended_action": "Demand full chain-of-title documents and verify prior transaction registration.",
        }
    ]
    c2["d3_tree"] = {
        "name": "Late Murthy Iyer",
        "status": "deceased",
        "color": "grey",
        "children": [
            {
                "name": "Venkatesh Murthy",
                "relation_to_parent": "son",
                "status": "alive",
                "color": "green",
                "children": [
                    {
                        "name": "Padma Murthy",
                        "relation_to_parent": "wife",
                        "status": "alive",
                        "color": "green",
                        "children": [],
                    }
                ],
            }
        ],
    }
    c2["risk_score"] = {
        "risk_score": 43,
        "risk_level": "MEDIUM",
        "recommended_action": (
            "Medium risk (43%): corroborate the prior civil record with certified orders, resolve the flagged clause on "
            "undisclosed prior agreements, then obtain written legal sign-off before registration."
        ),
    }
    c2["features"] = {
        "litigation_count": 1,
        "litigation_status": 1,
        "encumbrance_type_encoded": 0,
        "discharge_found": 1,
        "ec_period_years": 30,
        "heir_disputes": 0,
        "missing_consent_count": 0,
        "huf_undivided": 0,
        "benami_indicator": 0,
        "docs_missing_count": 1,
        "sale_below_circle_rate_pct": 8,
        "deed_age_years": 1,
        "seller_name_match_confidence": 90,
        "linked_cases_count": 1,
        "llm_clause_flag_count": 1,
    }
    cases.append(c2)

    # Case 03: mortgage
    c3 = mk_base("case_03_mortgage", "Lakshmi Devi", "78/1", "Mysuru", 47, "MEDIUM")
    c3["encumbrance"] = {
        "property_found": True,
        "mortgage_found": True,
        "lender_name": "State Bank of India",
        "loan_amount": 3200000,
        "mortgage_date": "12/09/2019",
        "discharge_found": False,
        "discharge_date": "",
        "lien_found": False,
        "attachment_found": False,
        "encumbrance_type": "MORTGAGE",
        "encumbrance_summary": "Active mortgage with State Bank of India dated 12/09/2019 with no discharge recorded.",
        "encumbrance_risk_level": "HIGH",
        "undischarged_amount": 3200000,
    }
    c3["d3_tree"] = {
        "name": "Late Srinivas Rao",
        "status": "deceased",
        "color": "grey",
        "children": [
            {
                "name": "Lakshmi Devi",
                "relation_to_parent": "daughter",
                "status": "alive",
                "color": "green",
                "children": [
                    {
                        "name": "Raghav Rao",
                        "relation_to_parent": "son",
                        "status": "alive",
                        "color": "green",
                        "children": [],
                    }
                ],
            }
        ],
    }
    c3["risk_score"] = {
        "risk_score": 47,
        "risk_level": "MEDIUM",
        "recommended_action": (
            "Medium risk (47%): obtain a registered mortgage discharge or lender NOC from State Bank of India, take a "
            "fresh encumbrance certificate after release, and avoid releasing full consideration until the charge is cleared on record."
        ),
    }
    c3["features"] = {
        "litigation_count": 0,
        "litigation_status": 0,
        "encumbrance_type_encoded": 1,
        "discharge_found": 0,
        "ec_period_years": 22,
        "heir_disputes": 0,
        "missing_consent_count": 0,
        "huf_undivided": 0,
        "benami_indicator": 0,
        "docs_missing_count": 1,
        "sale_below_circle_rate_pct": 12,
        "deed_age_years": 6,
        "seller_name_match_confidence": 88,
        "linked_cases_count": 0,
        "llm_clause_flag_count": 2,
    }
    cases.append(c3)

    # Case 04: heirship dispute
    c4 = mk_base("case_04_heirship", "Suresh Kumar", "33/4B", "Tumakuru", 78, "HIGH")
    c4["family_tree"] = {
        "heir_chain": [
            "Late Kumaraswamy (deceased)",
            "Meera Kumaraswamy (widow, Class I heir)",
            "Suresh Kumar (son, executing transfer)",
            "Priya Suresh (daughter, Class I heir — consent missing)",
        ],
        "missing_consent_signatures": ["Priya Suresh"],
        "undivided_huf_share": True,
        "benami_suspect": False,
        "disputed_partition": True,
        "heirship_risk_level": "HIGH",
        "heirship_issues": [
            "Daughter coparcenary share (post-2005) appears unaddressed in transfer.",
            "Living Class I heir signature missing from deed: Priya Suresh.",
        ],
    }
    c4["d3_tree"] = {
        "name": "Late Kumaraswamy",
        "status": "deceased",
        "color": "grey",
        "children": [
            {"name": "Meera Kumaraswamy", "relation_to_parent": "wife", "status": "alive", "color": "green", "children": []},
            {"name": "Suresh Kumar", "relation_to_parent": "son", "status": "alive", "color": "green", "children": []},
            {"name": "Priya Suresh", "relation_to_parent": "daughter", "status": "disputed", "color": "red", "children": []},
        ],
    }
    c4["risk_score"] = {
        "risk_score": 78,
        "risk_level": "HIGH",
        "recommended_action": (
            "High risk (78%): obtain executed consent or a registered partition from all Class I heirs (including Priya Suresh), "
            "address the pending partition suit with counsel, and re-run verification before registration."
        ),
    }
    c4["features"] = {
        "litigation_count": 1,
        "litigation_status": 2,
        "encumbrance_type_encoded": 0,
        "discharge_found": 1,
        "ec_period_years": 30,
        "heir_disputes": 1,
        "missing_consent_count": 1,
        "huf_undivided": 1,
        "benami_indicator": 0,
        "docs_missing_count": 1,
        "sale_below_circle_rate_pct": 10,
        "deed_age_years": 12,
        "seller_name_match_confidence": 84,
        "linked_cases_count": 0,
        "llm_clause_flag_count": 3,
    }
    cases.append(c4)

    # Case 05: undervaluation + EC gap
    c5 = mk_base("case_05_undervaluation", "Anand Reddy", "56/7", "Dharwad", 82, "HIGH")
    c5["encumbrance"] = {
        "property_found": True,
        "mortgage_found": False,
        "lender_name": "Karnataka Bank",
        "loan_amount": 850000,
        "mortgage_date": "03-02-2021",
        "discharge_found": True,
        "discharge_date": "11-07-2023",
        "lien_found": True,
        "attachment_found": False,
        "encumbrance_type": "LIEN",
        "encumbrance_summary": "Past lien/loan with Karnataka Bank discharged on 11-07-2023; verify updated EC reflects discharge.",
        "encumbrance_risk_level": "MEDIUM",
        "undischarged_amount": 0,
    }
    c5["clause_flags"] = [
        {
            "clause_id": "C002",
            "risk_category": "UNDERVALUATION",
            "risk_level": "MEDIUM",
            "explanation": "The consideration appears materially below typical circle rates for the district. This can invite scrutiny and may signal undisclosed side payments.",
            "applicable_law_section": "Section 47A, Karnataka Stamp Act, 1957",
            "recommended_action": "Cross-check circle rate and obtain valuation guidance before proceeding.",
        }
    ]
    c5["d3_tree"] = {
        "name": "Late Raghava Reddy",
        "status": "deceased",
        "color": "grey",
        "children": [
            {
                "name": "Anand Reddy",
                "relation_to_parent": "son",
                "status": "alive",
                "color": "green",
                "children": [
                    {
                        "name": "Swathi Reddy",
                        "relation_to_parent": "wife",
                        "status": "alive",
                        "color": "green",
                        "children": [],
                    }
                ],
            }
        ],
    }
    c5["risk_score"] = {
        "risk_score": 82,
        "risk_level": "HIGH",
        "recommended_action": (
            "High risk (82%): reconcile consideration with guidance value or stamp-adjuster findings, monitor pending revenue or "
            "stamp scrutiny, and delay registration until counsel clears valuation and encumbrance issues."
        ),
    }
    c5["features"] = {
        "litigation_count": 0,
        "litigation_status": 0,
        "encumbrance_type_encoded": 2,
        "discharge_found": 1,
        "ec_period_years": 18,
        "heir_disputes": 0,
        "missing_consent_count": 0,
        "huf_undivided": 0,
        "benami_indicator": 0,
        "docs_missing_count": 2,
        "sale_below_circle_rate_pct": 28,
        "deed_age_years": 9,
        "seller_name_match_confidence": 80,
        "linked_cases_count": 1,
        "llm_clause_flag_count": 1,
    }
    cases.append(c5)

    for obj in cases:
        with open(os.path.join(base, "demo_cases", f"{obj['case_id']}.json"), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)


def main() -> None:
    base = os.path.join(os.path.dirname(__file__))
    _ensure_dirs(base)
    generate_training_csv(base)
    generate_mock_db(base)
    generate_hsa_rules(base)
    generate_demo_cases(base)


if __name__ == "__main__":
    main()

