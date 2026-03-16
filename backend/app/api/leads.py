from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from typing import Optional
from datetime import datetime

from app.db.database import get_db, AsyncSessionLocal
from app.models.models import Lead, SearchJob, LeadStatus
from app.schemas.schemas import (
    LeadOut, LeadListResponse, LeadUpdate,
    SearchJobCreate, SearchJobOut
)
from app.services.orchestrator import LeadOrchestrator

router = APIRouter()
orchestrator = LeadOrchestrator()


@router.post("/search", response_model=SearchJobOut, status_code=201)
async def create_search_job(
    payload: SearchJobCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Start a new lead search job."""
    job = SearchJob(
        city=payload.city,
        country=payload.country,
        business_type=payload.business_type,
        status="pending",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Run in background with its own session
    async def _run_job(job_id, city, country, business_type):
        async with AsyncSessionLocal() as bg_db:
            try:
                await orchestrator.run_search_job(job_id, city, country, business_type, bg_db)
            except Exception as e:
                print(f"Search job {job_id} failed: {e}")

    background_tasks.add_task(
        _run_job,
        job.id, payload.city, payload.country, payload.business_type,
    )

    return job


@router.get("/search/{job_id}", response_model=SearchJobOut)
async def get_search_job(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get status of a search job."""
    job = await db.get(SearchJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/search", response_model=list[SearchJobOut])
async def list_search_jobs(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(20, le=100),
):
    result = await db.execute(
        select(SearchJob).order_by(SearchJob.created_at.desc()).limit(limit)
    )
    return result.scalars().all()


@router.get("", response_model=LeadListResponse)
async def list_leads(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[LeadStatus] = None,
    search: Optional[str] = None,
    min_score: Optional[float] = Query(None, ge=0, le=10),
    has_email: Optional[bool] = None,
    business_type: Optional[str] = None,
    city: Optional[str] = None,
):
    """List leads with filters."""
    query = select(Lead)

    if status:
        query = query.where(Lead.status == status)
    if search:
        query = query.where(
            or_(
                Lead.business_name.ilike(f"%{search}%"),
                Lead.city.ilike(f"%{search}%"),
                Lead.email.ilike(f"%{search}%"),
            )
        )
    if min_score is not None:
        query = query.where(Lead.lead_score >= min_score)
    if has_email is not None:
        if has_email:
            query = query.where(Lead.email.isnot(None))
        else:
            query = query.where(Lead.email.is_(None))
    if business_type:
        query = query.where(Lead.business_type.ilike(f"%{business_type}%"))
    if city:
        query = query.where(Lead.city.ilike(f"%{city}%"))

    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Paginate
    query = query.order_by(Lead.lead_score.desc().nullslast(), Lead.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    leads = result.scalars().all()

    return LeadListResponse(leads=leads, total=total, page=page, page_size=page_size)


@router.get("/{lead_id}", response_model=LeadOut)
async def get_lead(lead_id: str, db: AsyncSession = Depends(get_db)):
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


@router.patch("/{lead_id}", response_model=LeadOut)
async def update_lead(
    lead_id: str,
    payload: LeadUpdate,
    db: AsyncSession = Depends(get_db),
):
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(lead, field, value)

    lead.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(lead)
    return lead


@router.delete("/{lead_id}", status_code=204)
async def delete_lead(lead_id: str, db: AsyncSession = Depends(get_db)):
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    await db.delete(lead)
    await db.commit()
