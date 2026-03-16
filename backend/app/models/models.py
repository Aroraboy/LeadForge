from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text,
    DateTime, ForeignKey, Enum as SAEnum, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
import uuid
from app.db.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class LeadStatus(str, enum.Enum):
    NEW = "new"
    ANALYZING = "analyzing"
    QUALIFIED = "qualified"
    DISQUALIFIED = "disqualified"
    EMAIL_SENT = "email_sent"
    REPLIED = "replied"
    CONVERTED = "converted"


class EmailStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    OPENED = "opened"
    REPLIED = "replied"
    BOUNCED = "bounced"


class Lead(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True, default=gen_uuid)
    
    # Business Info
    business_name = Column(String(255), nullable=False)
    website = Column(String(500))
    phone = Column(String(50))
    address = Column(Text)
    city = Column(String(100))
    country = Column(String(100))
    business_type = Column(String(100))
    rating = Column(Float)
    review_count = Column(Integer, default=0)
    source = Column(String(50))  # google_maps, yelp, yellowpages
    
    # Contact
    email = Column(String(255))
    email_confidence = Column(Float, default=0.0)
    
    # AI Analysis
    has_website = Column(Boolean, default=False)
    website_score = Column(Float)  # 1-10, lower = needs more work
    lead_score = Column(Float)     # 1-10, higher = better lead
    analysis_notes = Column(JSON)  # {issues: [], opportunities: []}
    
    # Status
    status = Column(SAEnum(LeadStatus), default=LeadStatus.NEW)
    
    # Meta
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relationships
    emails = relationship("EmailLog", back_populates="lead", cascade="all, delete-orphan")
    search_job_id = Column(String, ForeignKey("search_jobs.id"))
    search_job = relationship("SearchJob", back_populates="leads")


class SearchJob(Base):
    __tablename__ = "search_jobs"

    id = Column(String, primary_key=True, default=gen_uuid)
    city = Column(String(100), nullable=False)
    country = Column(String(100), nullable=False)
    business_type = Column(String(100), nullable=False)
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    leads_found = Column(Integer, default=0)
    leads_qualified = Column(Integer, default=0)
    error_message = Column(Text)
    
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime)
    
    leads = relationship("Lead", back_populates="search_job")


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    subject_template = Column(Text, nullable=False)
    body_template = Column(Text, nullable=False)
    sender_name = Column(String(100))
    sender_email = Column(String(255))
    
    # Limits
    daily_limit = Column(Integer, default=50)
    emails_sent_today = Column(Integer, default=0)
    total_sent = Column(Integer, default=0)
    total_opened = Column(Integer, default=0)
    total_replied = Column(Integer, default=0)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    emails = relationship("EmailLog", back_populates="campaign")


class EmailLog(Base):
    __tablename__ = "email_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    lead_id = Column(String, ForeignKey("leads.id"), nullable=False)
    campaign_id = Column(String, ForeignKey("campaigns.id"))
    
    to_email = Column(String(255), nullable=False)
    subject = Column(Text)
    body = Column(Text)
    
    status = Column(SAEnum(EmailStatus), default=EmailStatus.PENDING)
    error_message = Column(Text)
    
    sent_at = Column(DateTime)
    opened_at = Column(DateTime)
    replied_at = Column(DateTime)
    
    created_at = Column(DateTime, server_default=func.now())
    
    lead = relationship("Lead", back_populates="emails")
    campaign = relationship("Campaign", back_populates="emails")


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
