"""Core data models for the application."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class IntentType(str, Enum):
    """Lead intent classification."""

    SALES = "sales"
    SUPPORT = "support"
    PARTNERSHIP = "partnership"
    SPAM = "spam"


class UrgencyLevel(str, Enum):
    """Lead urgency classification."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class LeadInput(BaseModel):
    """Input model for lead intake."""

    name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    company: Optional[str] = Field(None, max_length=200)
    message: str = Field(..., min_length=1)
    phone: Optional[str] = Field(None, max_length=50)
    # For file upload support (base64 or URL)
    pdf_content: Optional[str] = None


class ExtractedData(BaseModel):
    """Structured data extracted from lead message."""

    budget: Optional[str] = None
    timeline: Optional[str] = None
    pain_points: list[str] = Field(default_factory=list)
    requested_services: list[str] = Field(default_factory=list)
    urgency: UrgencyLevel = UrgencyLevel.MEDIUM
    keywords: list[str] = Field(default_factory=list)


class LeadAnalysis(BaseModel):
    """Complete analysis of a lead."""

    intent: IntentType
    extracted_data: ExtractedData
    lead_score: int = Field(..., ge=0, le=100)
    suggested_owner: Optional[str] = None
    summary: str
    next_steps: list[str] = Field(..., min_items=1, max_items=3)
    follow_up_email: str


class ProcessingResult(BaseModel):
    """Result of lead processing workflow."""

    request_id: str
    lead_analysis: LeadAnalysis
    hubspot_contact_id: Optional[str] = None
    hubspot_deal_id: Optional[str] = None
    processing_time_ms: float
    status: str = "success"
    errors: list[str] = Field(default_factory=list)
