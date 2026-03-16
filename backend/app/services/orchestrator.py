"""
Lead Orchestration Service
Coordinates scraping → analysis → email finding → scoring pipeline.
"""
import asyncio
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.models import Lead, SearchJob, LeadStatus
from app.services.scraper import BusinessScraper, EmailFinder
from app.services.analyzer import WebsiteAnalyzer
from app.core.config import settings


class LeadOrchestrator:
    """Runs the full lead generation pipeline."""

    def __init__(self):
        self.scraper = BusinessScraper()
        self.email_finder = EmailFinder()
        self.analyzer = WebsiteAnalyzer()

    async def run_search_job(
        self,
        job_id: str,
        city: str,
        country: str,
        business_type: str,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Execute a full lead generation job."""
        # Update job status
        job = await db.get(SearchJob, job_id)
        if not job:
            return {"error": "Job not found"}

        job.status = "running"
        await db.commit()

        try:
            # 1. Scrape businesses
            raw_businesses = await self.scraper.find_businesses(
                city, country, business_type, max_results=50
            )

            leads_created = 0
            leads_qualified = 0

            # 2. Process each business sequentially (safe with single db session)
            for biz in raw_businesses:
                try:
                    lead = await self._process_single_business(
                        biz, job_id, db
                    )
                    if lead:
                        leads_created += 1
                        if lead.lead_score and lead.lead_score >= 6.0:
                            leads_qualified += 1
                except Exception as e:
                    print(f"Error processing {biz.get('business_name', '?')}: {e}")
                    continue

            # 3. Update job completion
            job.status = "completed"
            job.leads_found = leads_created
            job.leads_qualified = leads_qualified
            job.completed_at = datetime.utcnow()
            await db.commit()

            return {
                "job_id": job_id,
                "leads_found": leads_created,
                "leads_qualified": leads_qualified,
            }

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            await db.commit()
            raise

    async def _process_single_business(
        self,
        biz: Dict,
        job_id: str,
        db: AsyncSession,
    ) -> "Lead | None":
        """Process a single business: analyze + find email + score."""
        # Check for duplicate
        existing = await db.execute(
            select(Lead).where(
                Lead.business_name == biz["business_name"],
                Lead.city == biz.get("city"),
            )
        )
        if existing.scalar_one_or_none():
            return None

        # AI website analysis
        try:
            analysis = await self.analyzer.analyze(
                business_name=biz["business_name"],
                business_type=biz.get("business_type", ""),
                website_url=biz.get("website"),
                city=biz.get("city", ""),
            )
        except Exception as e:
            print(f"Analysis failed for {biz['business_name']}: {e}")
            analysis = {
                "has_website": bool(biz.get("website")),
                "website_score": 5.0,
                "lead_score": 5.0,
                "issues": [],
                "opportunities": [],
            }

        # Filter low-score leads
        lead_score = float(analysis.get("lead_score", 5.0))

        # Find email
        email_data = None
        if biz.get("website"):
            try:
                email_data = await self.email_finder.find_email(biz["website"])
            except Exception:
                pass

        # Determine status
        status = LeadStatus.QUALIFIED if lead_score >= 6.0 else LeadStatus.DISQUALIFIED

        # Create lead record
        lead = Lead(
            business_name=biz["business_name"],
            website=biz.get("website"),
            phone=biz.get("phone"),
            address=biz.get("address"),
            city=biz.get("city"),
            country=biz.get("country"),
            business_type=biz.get("business_type"),
            rating=biz.get("rating"),
            review_count=biz.get("review_count", 0),
            source=biz.get("source"),
            email=email_data["email"] if email_data else None,
            email_confidence=email_data["confidence"] if email_data else 0.0,
            has_website=analysis.get("has_website", False),
            website_score=analysis.get("website_score"),
            lead_score=lead_score,
            analysis_notes={
                "issues": analysis.get("issues", []),
                "opportunities": analysis.get("opportunities", []),
                "summary": analysis.get("summary", ""),
                "has_booking_system": analysis.get("has_booking_system"),
                "is_mobile_friendly": analysis.get("is_mobile_friendly"),
                "has_modern_design": analysis.get("has_modern_design"),
            },
            status=status,
            search_job_id=job_id,
        )

        db.add(lead)
        await db.commit()
        await db.refresh(lead)
        return lead
