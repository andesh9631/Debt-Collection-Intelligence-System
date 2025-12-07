"""
Pydantic models for request/response validation
"""
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel, Field


class IngestResponse(BaseModel):
    """Response for document ingestion"""
    document_ids: List[str]
    documents: List[Dict[str, Any]]
    message: str


class Party(BaseModel):
    """Contract party information"""
    name: str
    role: Optional[str] = None
    address: Optional[str] = None


class Signatory(BaseModel):
    """Contract signatory"""
    name: str
    title: Optional[str] = None
    date_signed: Optional[str] = None


class LiabilityCap(BaseModel):
    """Liability cap information"""
    amount: Optional[float] = None
    currency: Optional[str] = None
    description: Optional[str] = None


class ExtractResponse(BaseModel):
    """Response for field extraction"""
    document_id: str
    parties: List[Party] = Field(default_factory=list)
    effective_date: Optional[str] = None
    term: Optional[str] = None
    governing_law: Optional[str] = None
    payment_terms: Optional[str] = None
    termination: Optional[str] = None
    auto_renewal: Optional[str] = None
    confidentiality: Optional[str] = None
    indemnity: Optional[str] = None
    liability_cap: Optional[LiabilityCap] = None
    signatories: List[Signatory] = Field(default_factory=list)


class Citation(BaseModel):
    """Citation for RAG answer"""
    document_id: str
    page: Optional[int] = None
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    text_snippet: str
    relevance_score: float


class AskRequest(BaseModel):
    """Request for question answering"""
    question: str
    document_ids: Optional[List[str]] = None
    top_k: Optional[int] = 5


class AskResponse(BaseModel):
    """Response for question answering"""
    question: str
    answer: str
    citations: List[Citation]
    document_ids: List[str]


class Finding(BaseModel):
    """Audit finding"""
    issue_type: str
    severity: str  # "high", "medium", "low"
    title: str
    description: str
    evidence: str
    page: Optional[int] = None
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    recommendation: Optional[str] = None


class AuditResponse(BaseModel):
    """Response for contract audit"""
    document_id: str
    findings: List[Finding]
    risk_score: float  # 0-100
    audited_at: str


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: str
    services: Dict[str, str]


class MetricsResponse(BaseModel):
    """Metrics response"""
    total_documents: int
    total_extractions: int
    total_queries: int
    total_audits: int
    api_calls: int