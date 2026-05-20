/** Results page copy keyed by backend `language` (e.g. kan_Knda, hin_Deva). */

export type TabKey = "Overview" | "Litigation" | "Encumbrance" | "Family Tree" | "Clause Flags" | "Blockchain";

export type ResultsUiPack = {
  title: string;
  propertyPrefix: string;
  downloadReport: string;
  recommendedAction: string;
  riskScore: string;
  noLitigation: string;
  encumbranceSummary: string;
  encumbranceType: string;
  mortgage: string;
  yes: string;
  no: string;
  undischargedAmount: string;
  ecCoverageDemo: string;
  ecCoverageNote: string;
  personDetails: string;
  statusPrefix: string;
  clickNodeHint: string;
  missingConsent: string;
  none: string;
  filter: string;
  noClauseRisks: string;
  transactionHash: string;
  network: string;
  documentHash: string;
  courtTrailHash: string;
  verifyPolygon: string;
  copyHash: string;
  overviewFields: Record<string, string>;
  tableCnr: string;
  tableCourt: string;
  tableType: string;
  tableStatus: string;
  tableFiling: string;
  tableNextHearing: string;
  tabs: Record<TabKey, string>;
  riskLevelLabel: Record<string, string>;
  riskFilters: { ALL: string; LOW: string; MEDIUM: string; HIGH: string };
};

const EN: ResultsUiPack = {
  title: "Verification results",
  propertyPrefix: "Property:",
  downloadReport: "Download Report",
  recommendedAction: "Recommended action",
  riskScore: "Risk score",
  noLitigation: "No active litigation found",
  encumbranceSummary: "Encumbrance summary",
  encumbranceType: "Encumbrance type",
  mortgage: "Mortgage",
  yes: "Yes",
  no: "No",
  undischargedAmount: "Undischarged amount",
  ecCoverageDemo: "30-year EC coverage (demo)",
  ecCoverageNote: "This demo assumes 30 years unless EC PDF parsing is provided.",
  personDetails: "Person details",
  statusPrefix: "status:",
  clickNodeHint: "Click a node to view details.",
  missingConsent: "Missing consent signatures",
  none: "None",
  filter: "Filter",
  noClauseRisks: "No clause-level risks flagged.",
  transactionHash: "Transaction hash",
  network: "Network",
  documentHash: "Document hash",
  courtTrailHash: "Court trail hash",
  verifyPolygon: "Verify on Polygon Explorer",
  copyHash: "Copy hash",
  overviewFields: {
    "Seller Name": "Seller Name",
    "Survey Number": "Survey Number",
    "Khata Number": "Khata Number",
    District: "District",
    "Registration Date": "Registration Date",
    "Property Area": "Property Area",
    "Document Type": "Document Type"
  },
  tableCnr: "CNR",
  tableCourt: "Court",
  tableType: "Type",
  tableStatus: "Status",
  tableFiling: "Filing",
  tableNextHearing: "Next hearing",
  tabs: {
    Overview: "Overview",
    Litigation: "Litigation",
    Encumbrance: "Encumbrance",
    "Family Tree": "Family Tree",
    "Clause Flags": "Clause Flags",
    Blockchain: "Blockchain"
  },
  riskLevelLabel: { LOW: "LOW", MEDIUM: "MEDIUM", HIGH: "HIGH" },
  riskFilters: { ALL: "ALL", LOW: "LOW", MEDIUM: "MEDIUM", HIGH: "HIGH" }
};

const KN: ResultsUiPack = {
  ...EN,
  title: "ಪರಿಶೀಲನೆ ಫಲಿತಾಂಗಳು",
  propertyPrefix: "ಆಸ್ತಿ:",
  downloadReport: "ವರದಿ ಡೌನ್‌ಲೋಡ್",
  recommendedAction: "ಶಿಫಾರಸು ಮಾಡಿದ ಕ್ರಮ",
  riskScore: "ಅಪಾಯ ಅಂಕ",
  noLitigation: "ಸಕ್ರಿಯ ನ್ಯಾಯಾಲಯ ವಿವಾದಗಳು ಕಂಡುಬಂದಿಲ್ಲ",
  encumbranceSummary: "ಹೊರೆ ಸಾರಾಂಶ",
  encumbranceType: "ಹೊರೆ ಪ್ರಕಾರ",
  mortgage: "Mortgage (ಗಿರವಿ)",
  yes: "ಹೌದು",
  no: "ಇಲ್ಲ",
  undischargedAmount: "ವಿಮೋಚನೆಯಿಲ್ಲದ ಮೊತ್ತ",
  ecCoverageDemo: "೩೦ ವರ್ಷ EC ವ್ಯಾಪ್ತಿ (ಡೆಮೊ)",
  ecCoverageNote: "ಈ ಡೆಮೊವು ೩೦ ವರ್ಷಗಳನ್ನು ಊಹಿಸುತ್ತದೆ; EC PDF ವಿಶ್ಲೇಷಣೆ ಇಲ್ಲದೆ.",
  personDetails: "ವ್ಯಕ್ತಿಯ ವಿವರಗಳು",
  statusPrefix: "ಸ್ಥಿತಿ:",
  clickNodeHint: "ವಿವರಗಳಿಗೆ ನೋಡ್ ಮೇಲೆ ಕ್ಲಿಕ್ ಮಾಡಿ.",
  missingConsent: "ಕಾಣೆಯಿರುವ ಒಪ್ಪಿಗೆ ಸಹಿಗಳು",
  none: "ಯಾವುದೂ ಇಲ್ಲ",
  filter: "ಶೋಧನೆ",
  noClauseRisks: "ಖಂಡಿತ ಮಟ್ಟದ ಅಪಾಯಗಳು ಗುರುತಿಸಲಾಗಿಲ್ಲ.",
  transactionHash: "ವಹಿವಾಟು ಹ್ಯಾಶ್",
  network: "ಜಾಲ",
  documentHash: "ದಾಖಲೆ ಹ್ಯಾಶ್",
  courtTrailHash: "ನ್ಯಾಯಾಲಯ ಹಾದಿ ಹ್ಯಾಶ್",
  verifyPolygon: "Polygon Explorer ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ",
  copyHash: "ಹ್ಯಾಶ್ ನಕಲಿಸಿ",
  overviewFields: {
    "Seller Name": "ಮಾರಾಟಗಾರ ಹೆಸರು",
    "Survey Number": "ಸರ್ವೆ ಸಂಖ್ಯೆ",
    "Khata Number": "ಖಾತಾ ಸಂಖ್ಯೆ",
    District: "ಜಿಲ್ಲೆ",
    "Registration Date": "ನೋಂದಣಿ ದಿನಾಂಕ",
    "Property Area": "ಆಸ್ತಿ ವಿಸ್ತೀರ್ಣ",
    "Document Type": "ದಾಖಲೆ ಪ್ರಕಾರ"
  },
  tableCnr: "CNR",
  tableCourt: "ನ್ಯಾಯಾಲಯ",
  tableType: "ಪ್ರಕಾರ",
  tableStatus: "ಸ್ಥಿತಿ",
  tableFiling: "ದಾಖಲು",
  tableNextHearing: "ಮುಂದಿನ ವಿಚಾರಣೆ",
  tabs: {
    Overview: "ಅವಲೋಕನ",
    Litigation: "ನ್ಯಾಯಾಲಯ ವಿವಾದ",
    Encumbrance: "ಹೊರೆ",
    "Family Tree": "ಕುಟುಂಬ ವೃಕ್ಷ",
    "Clause Flags": "ಷರತ್ತು ಧ್ವಜಗಳು",
    Blockchain: "ಬ್ಲಾಕ್‌ಚೈನ್"
  },
  riskLevelLabel: { LOW: "ಕಡಿಮೆ", MEDIUM: "ಮಧ್ಯಮ", HIGH: "ಹೆಚ್ಚು" },
  riskFilters: { ALL: "ಎಲ್ಲಾ", LOW: "ಕಡಿಮೆ", MEDIUM: "ಮಧ್ಯಮ", HIGH: "ಹೆಚ್ಚು" }
};

const HI: ResultsUiPack = {
  ...EN,
  title: "सत्यापन परिणाम",
  propertyPrefix: "संपत्ति:",
  downloadReport: "रिपोर्ट डाउनलोड करें",
  recommendedAction: "अनुशंसित कार्रवाई",
  riskScore: "जोखिम स्कोर",
  noLitigation: "कोई सक्रिय मुकदमा नहीं मिला",
  encumbranceSummary: "एन्कंब्रेंस सारांश",
  encumbranceType: "एन्कंब्रेंस प्रकार",
  mortgage: "Mortgage (गिरवी)",
  yes: "हाँ",
  no: "नहीं",
  undischargedAmount: "अवमुक्त राशि",
  ecCoverageDemo: "30 वर्ष EC कवरेज (डेमो)",
  ecCoverageNote: "यह डेमो 30 वर्ष मानता है जब तक EC PDF विश्लेषण न हो।",
  personDetails: "व्यक्ति विवरण",
  statusPrefix: "स्थिति:",
  clickNodeHint: "विवरण के लिए नोड पर क्लिक करें।",
  missingConsent: "अनुमति हस्ताक्षर अनुपस्थित",
  none: "कोई नहीं",
  filter: "फ़िल्टर",
  noClauseRisks: "खंड स्तर के जोखिम चिह्नित नहीं।",
  transactionHash: "लेनदेन हैश",
  network: "नेटवर्क",
  documentHash: "दस्तावेज़ हैश",
  courtTrailHash: "कोर्ट ट्रेल हैश",
  verifyPolygon: "Polygon Explorer पर सत्यापित करें",
  copyHash: "हैश कॉपी करें",
  overviewFields: {
    "Seller Name": "विक्रेता नाम",
    "Survey Number": "सर्वेक्षण संख्या",
    "Khata Number": "खाता संख्या",
    District: "ज़िला",
    "Registration Date": "पंजीकरण तिथि",
    "Property Area": "संपत्ति क्षेत्र",
    "Document Type": "दस्तावेज़ प्रकार"
  },
  tableCnr: "CNR",
  tableCourt: "अदालत",
  tableType: "प्रकार",
  tableStatus: "स्थिति",
  tableFiling: "दाखिला",
  tableNextHearing: "अगली सुनवाई",
  tabs: {
    Overview: "अवलोकन",
    Litigation: "मुकदमा",
    Encumbrance: "एन्कंब्रेंस",
    "Family Tree": "पारिवारिक वृक्ष",
    "Clause Flags": "खंड ध्वज",
    Blockchain: "ब्लॉकचेन"
  },
  riskLevelLabel: { LOW: "कम", MEDIUM: "मध्यम", HIGH: "उच्च" },
  riskFilters: { ALL: "सभी", LOW: "कम", MEDIUM: "मध्यम", HIGH: "उच्च" }
};

export function getResultsUiPack(lang: string | undefined): ResultsUiPack {
  const l = lang || "";
  if (l.startsWith("kan_")) return KN;
  if (l.startsWith("hin_")) return HI;
  return EN;
}
