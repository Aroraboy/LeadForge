from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List

from app.db.database import get_db, AsyncSessionLocal
from app.models.models import Campaign, Lead, EmailLog, LeadStatus, EmailStatus
from app.schemas.schemas import (
    CampaignCreate, CampaignUpdate, CampaignOut,
    SendEmailRequest, EmailLogOut
)
from app.services.email_sender import email_service
from app.services.analyzer import EmailPersonalizer

router = APIRouter()
personalizer = EmailPersonalizer()


@router.post("", response_model=CampaignOut, status_code=201)
async def create_campaign(
    payload: CampaignCreate,
    db: AsyncSession = Depends(get_db),
):
    campaign = Campaign(**payload.model_dump())
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)
    return campaign


@router.get("", response_model=List[CampaignOut])
async def list_campaigns(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Campaign).order_by(Campaign.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{campaign_id}", response_model=CampaignOut)
async def get_campaign(campaign_id: str, db: AsyncSession = Depends(get_db)):
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.patch("/{campaign_id}", response_model=CampaignOut)
async def update_campaign(
    campaign_id: str,
    payload: CampaignUpdate,
    db: AsyncSession = Depends(get_db),
):
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(campaign, field, value)

    await db.commit()
    await db.refresh(campaign)
    return campaign


@router.post("/{campaign_id}/send")
async def send_emails(
    campaign_id: str,
    payload: SendEmailRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Send campaign emails to selected leads."""
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if not campaign.is_active:
        raise HTTPException(status_code=400, detail="Campaign is not active")

    quota = email_service.get_remaining_quota()
    if quota["remaining"] == 0:
        raise HTTPException(status_code=429, detail="Daily email limit reached")

    background_tasks.add_task(
        _send_campaign_emails, campaign_id, payload.lead_ids
    )

    return {
        "message": f"Sending emails to {len(payload.lead_ids)} leads",
        "quota_remaining": quota["remaining"],
    }


async def _send_campaign_emails(
    campaign_id: str, lead_ids: List[str]
):
    """Background task to send emails."""
    async with AsyncSessionLocal() as db:
        campaign = await db.get(Campaign, campaign_id)
        if not campaign:
            return

        from app.core.config import settings

        for lead_id in lead_ids:
            lead = await db.get(Lead, lead_id)
            if not lead or not lead.email:
                continue

            # Personalize
            analysis = lead.analysis_notes or {}
            try:
                personalized = await personalizer.personalize(
                    template_subject=campaign.subject_template,
                    template_body=campaign.body_template,
                    lead_data={
                        "business_name": lead.business_name,
                        "business_type": lead.business_type,
                        "city": lead.city,
                    },
                    analysis=analysis,
                    sender_name=campaign.sender_name or settings.SENDER_NAME,
                )
            except Exception:
                personalized = {
                    "subject": campaign.subject_template.replace("{{business_name}}", lead.business_name),
                    "body": campaign.body_template.replace("{{business_name}}", lead.business_name),
                }

            # Create email log
            email_log = EmailLog(
                lead_id=lead.id,
                campaign_id=campaign_id,
                to_email=lead.email,
                subject=personalized["subject"],
                body=personalized["body"],
                status=EmailStatus.PENDING,
            )
            db.add(email_log)
            await db.commit()
            await db.refresh(email_log)

            # Send
            result = await email_service.send_email(
                to_email=lead.email,
                subject=personalized["subject"],
                body=personalized["body"],
                sender_name=campaign.sender_name or settings.SENDER_NAME,
                sender_email=campaign.sender_email or settings.SMTP_USER,
            )

            if result["success"]:
                email_log.status = EmailStatus.SENT
                email_log.sent_at = datetime.utcnow()
                lead.status = LeadStatus.EMAIL_SENT
                campaign.total_sent += 1
                print(f"Email sent to {lead.email} for {lead.business_name}")
            else:
                email_log.status = EmailStatus.FAILED
                email_log.error_message = result.get("error")
                print(f"Email failed for {lead.email}: {result.get('error')}")

            await db.commit()


@router.get("/{campaign_id}/emails", response_model=List[EmailLogOut])
async def get_campaign_emails(
    campaign_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(EmailLog)
        .where(EmailLog.campaign_id == campaign_id)
        .order_by(EmailLog.created_at.desc())
    )
    return result.scalars().all()


@router.get("/quota/today")
async def get_email_quota():
    return email_service.get_remaining_quota()
