from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.models import LeadStatus, EmailStatus


# ─── Lead Schemas ──────────────────────────────────────────────────────────────

class LeadBase(BaseModel):
    business_name: str
    website: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    business_type: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = 0
    email: Optional[str] = None


class LeadCreate(LeadBase):
    source: str
    search_job_id: Optional[str] = None


class LeadUpdate(BaseModel):
    email: Optional[str] = None
    status: Optional[LeadStatus] = None
    lead_score: Optional[float] = None


class LeadAnalysis(BaseModel):
    has_website: bool
    website_score: Optional[float] = None
    lead_score: float
    analysis_notes: Dict[str, Any] = {}


class LeadOut(LeadBase):
    id: str
    source: Optional[str] = None
    has_website: bool = False
    website_score: Optional[float] = None
    lead_score: Optional[float] = None
    analysis_notes: Optional[Dict[str, Any]] = None
    status: LeadStatus
    email_confidence: float = 0.0
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = {"from_attributes": True}


class LeadListResponse(BaseModel):
    leads: List[LeadOut]
    total: int
    page: int
    page_size: int


# ─── Search Job Schemas ─────────────────────────────────────────────────────────

class SearchJobCreate(BaseModel):
    city: str = Field(..., min_length=2, max_length=100)
    country: str = Field(..., min_length=2, max_length=100)
    business_type: str = Field(..., min_length=2, max_length=100)


class SearchJobOut(BaseModel):
    id: str
    city: str
    country: str
    business_type: str
    status: str
    leads_found: int
    leads_qualified: int
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    
    model_config = {"from_attributes": True}


# ─── Campaign Schemas ───────────────────────────────────────────────────────────

class CampaignCreate(BaseModel):
    name: str
    subject_template: str
    body_template: str
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    daily_limit: int = Field(50, ge=1, le=500)


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    subject_template: Optional[str] = None
    body_template: Optional[str] = None
    daily_limit: Optional[int] = None
    is_active: Optional[bool] = None


class CampaignOut(BaseModel):
    id: str
    name: str
    subject_template: str
    body_template: str
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    daily_limit: int
    total_sent: int
    total_opened: int
    total_replied: int
    is_active: bool
    created_at: datetime
    
    model_config = {"from_attributes": True}


# ─── Email Schemas ──────────────────────────────────────────────────────────────

class SendEmailRequest(BaseModel):
    lead_ids: List[str]
    campaign_id: str


class EmailLogOut(BaseModel):
    id: str
    lead_id: str
    to_email: str
    subject: Optional[str] = None
    status: EmailStatus
    sent_at: Optional[datetime] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}


# ─── Analytics ──────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_leads: int
    qualified_leads: int
    emails_sent: int
    emails_replied: int
    avg_lead_score: float
    conversion_rate: float
    leads_by_status: Dict[str, int]
    leads_by_source: Dict[str, int]
    recent_activity: List[Dict[str, Any]]


# ─── Auth ───────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class UserOut(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool
    
    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
