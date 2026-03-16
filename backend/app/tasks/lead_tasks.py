"""
Async Lead Tasks
These tasks run in Celery workers for horizontal scaling.
"""
import asyncio
from app.tasks.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="app.tasks.lead_tasks.scrape_and_analyze",
    max_retries=3,
    rate_limit="10/m",
)
def scrape_and_analyze(self, job_id: str, city: str, country: str, business_type: str):
    """
    Celery task wrapper for async lead scraping.
    Used when scaling beyond single-server capacity.
    """
    try:
        from app.db.database import AsyncSessionLocal
        from app.services.orchestrator import LeadOrchestrator

        async def _run():
            async with AsyncSessionLocal() as db:
                orchestrator = LeadOrchestrator()
                return await orchestrator.run_search_job(
                    job_id, city, country, business_type, db
                )

        return asyncio.run(_run())

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))


@celery_app.task(
    bind=True,
    name="app.tasks.lead_tasks.send_email_task",
    max_retries=2,
    rate_limit="20/m",
)
def send_email_task(
    self,
    lead_id: str,
    campaign_id: str,
    to_email: str,
    subject: str,
    body: str,
):
    """Send a single email asynchronously."""
    try:
        from app.services.email_sender import email_service
        from app.db.database import AsyncSessionLocal
        from app.models.models import EmailLog, Lead, LeadStatus, EmailStatus
        from datetime import datetime

        async def _run():
            result = await email_service.send_email(
                to_email=to_email,
                subject=subject,
                body=body,
            )

            async with AsyncSessionLocal() as db:
                log = await db.get(EmailLog, lead_id)
                if log:
                    if result["success"]:
                        log.status = EmailStatus.SENT
                        log.sent_at = datetime.utcnow()
                    else:
                        log.status = EmailStatus.FAILED
                        log.error_message = result.get("error")
                    await db.commit()

            return result

        return asyncio.run(_run())

    except Exception as exc:
        raise self.retry(exc=exc, countdown=120)
