import asyncio
from app.db.database import AsyncSessionLocal
from app.models.models import SearchJob, Lead
from sqlalchemy import select, func

async def check():
    async with AsyncSessionLocal() as session:
        # Check jobs
        result = await session.execute(select(SearchJob).order_by(SearchJob.created_at.desc()))
        jobs = result.scalars().all()
        print(f"\n=== Search Jobs ({len(jobs)}) ===")
        for j in jobs:
            print(f"  ID: {j.id[:8]}... | Status: {j.status} | Found: {j.leads_found} | Qualified: {j.leads_qualified} | Error: {j.error_message}")
        
        # Check leads
        result = await session.execute(select(func.count()).select_from(Lead))
        count = result.scalar()
        print(f"\n=== Total Leads: {count} ===")

asyncio.run(check())
