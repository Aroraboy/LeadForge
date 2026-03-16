from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
import pandas as pd
import io

from app.db.database import get_db
from app.models.models import Lead, EmailLog, SearchJob, LeadStatus, EmailStatus
from app.schemas.schemas import DashboardStats

router = APIRouter()


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Get aggregated dashboard statistics."""

    # Total counts
    total_leads = await db.scalar(select(func.count(Lead.id)))
    qualified_leads = await db.scalar(
        select(func.count(Lead.id)).where(Lead.status == LeadStatus.QUALIFIED)
    )
    emails_sent = await db.scalar(
        select(func.count(EmailLog.id)).where(EmailLog.status == EmailStatus.SENT)
    )
    emails_replied = await db.scalar(
        select(func.count(EmailLog.id)).where(EmailLog.status == EmailStatus.REPLIED)
    )
    avg_score_result = await db.scalar(select(func.avg(Lead.lead_score)))
    avg_lead_score = round(float(avg_score_result or 0), 2)

    conversion_rate = 0.0
    if emails_sent and emails_sent > 0:
        conversion_rate = round((emails_replied or 0) / emails_sent * 100, 1)

    # Leads by status
    status_result = await db.execute(
        select(Lead.status, func.count(Lead.id)).group_by(Lead.status)
    )
    leads_by_status = {str(s): c for s, c in status_result.all()}

    # Leads by source
    source_result = await db.execute(
        select(Lead.source, func.count(Lead.id)).group_by(Lead.source)
    )
    leads_by_source = {str(s or "unknown"): c for s, c in source_result.all()}

    # Recent activity (last 10 leads)
    recent_result = await db.execute(
        select(Lead)
        .order_by(Lead.created_at.desc())
        .limit(10)
    )
    recent_leads = recent_result.scalars().all()
    recent_activity = [
        {
            "id": l.id,
            "business_name": l.business_name,
            "city": l.city,
            "lead_score": l.lead_score,
            "status": l.status,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in recent_leads
    ]

    return DashboardStats(
        total_leads=total_leads or 0,
        qualified_leads=qualified_leads or 0,
        emails_sent=emails_sent or 0,
        emails_replied=emails_replied or 0,
        avg_lead_score=avg_lead_score,
        conversion_rate=conversion_rate,
        leads_by_status=leads_by_status,
        leads_by_source=leads_by_source,
        recent_activity=recent_activity,
    )


@router.get("/leads-over-time")
async def leads_over_time(db: AsyncSession = Depends(get_db)):
    """Get leads count grouped by day (last 30 days)."""
    result = await db.execute(
        text("""
            SELECT DATE(created_at) as day, COUNT(*) as count
            FROM leads
            WHERE created_at >= NOW() - INTERVAL '30 days'
            GROUP BY DATE(created_at)
            ORDER BY day
        """)
    )
    rows = result.fetchall()
    return [{"date": str(r[0]), "count": r[1]} for r in rows]
