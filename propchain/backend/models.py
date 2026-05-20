from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


ISOCode = str
ModuleStatus = Literal["pending", "processing", "done", "error"]
OverallStatus = Literal["uploaded", "processing", "completed", "error"]


class ExtractedFields(BaseModel):
    seller_name: str = ""
    buyer_name: str = ""
    survey_number: str = ""
    khata_number: str = ""
    property_area: str = ""
    property_area_unit: str = ""
    registration_date: str = ""
    district: str = ""
    state: str = ""
    registration_number: str = ""
    property_schedule: str = ""
    consideration_amount: str = ""
    document_type: str = ""
    raw_text: str = ""
    page_count: int = 0
    extraction_method: str = "native_pdf"


class UploadResponse(BaseModel):
    document_id: str
    session_id: str
    extracted_fields: ExtractedFields
    detected_language: ISOCode
    requested_language: ISOCode
    page_count: int
    status: Literal["uploaded"] = "uploaded"


class VerifyRequest(BaseModel):
    language: ISOCode = Field(..., description="ISO code from SUPPORTED_LANGUAGES")


class VerifyResponse(BaseModel):
    verification_id: str
    status: Literal["processing"] = "processing"


class ModuleState(BaseModel):
    ocr: ModuleStatus = "pending"
    nlp: ModuleStatus = "pending"
    llm: ModuleStatus = "pending"
    court_trail: ModuleStatus = "pending"
    encumbrance: ModuleStatus = "pending"
    family_tree: ModuleStatus = "pending"
    risk_score: ModuleStatus = "pending"
    blockchain: ModuleStatus = "pending"
    report: ModuleStatus = "pending"


class StatusResponse(BaseModel):
    verification_id: str
    status: OverallStatus
    modules: ModuleState
    percentage_complete: int
    module_timestamps: dict[str, str] = Field(default_factory=dict)


class ResultsResponse(BaseModel):
    verification_id: str
    property_details: dict[str, Any]
    clause_flags: list[dict[str, Any]]
    court_trail: dict[str, Any]
    encumbrance: dict[str, Any]
    family_tree: dict[str, Any]
    risk_score: dict[str, Any]
    blockchain: dict[str, Any]
    language: ISOCode
    completed_at: str


class DocumentRecord(BaseModel):
    document_id: str
    session_id: str
    deed_pdf_path: str
    uploaded_files: list[str]
    extracted_fields: ExtractedFields
    detected_language: ISOCode
    requested_language: ISOCode
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class VerificationRecord(BaseModel):
    verification_id: str
    document_id: str
    status: OverallStatus = "processing"
    modules: ModuleState
    module_timestamps: dict[str, str] = Field(default_factory=dict)
    started_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    results: Optional[dict[str, Any]] = None

