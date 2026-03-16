#!/usr/bin/env python3
"""
Seed the database with demo data for testing.
Run: python scripts/seed.py
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.db.database import AsyncSessionLocal, engine, Base
from app.models.models import Lead, Campaign, SearchJob, LeadStatus
import random
import uuid

BUSINESSES = [
    ("Riverside Dental", "dentist", "Austin", "US", "http://riversiledental-old.com", 3.8, 45),
    ("Mike's Auto Repair", "auto repair", "Austin", "US", None, 4.2, 120),
    ("Green Thumb Landscaping", "landscaping", "Austin", "US", "http://greenthumb2003.tripod.com", 4.0, 23),
    ("Bella Vista Restaurant", "restaurant", "Austin", "US", "http://bellavista-austin.com", 4.5, 312),
    ("Summit Fitness Center", "gym", "Chicago", "US", None, 3.9, 88),
    ("Elegant Hair Studio", "hair salon", "Chicago", "US", "http://elegantsalon.wix.com/home", 4.7, 201),
    ("First Choice Plumbing", "plumber", "Chicago", "US", None, 4.1, 67),
    ("Miller & Associates Law", "law firm", "New York", "US", "http://millerlaw1998.com", 3.6, 15),
    ("Happy Paws Vet Clinic", "veterinarian", "New York", "US", None, 4.8, 445),
    ("Pacific Rim Kitchen", "restaurant", "Seattle", "US", "http://pacificrimkitchen.biz", 4.3, 189),
    ("CloudTop IT Solutions", "IT company", "Seattle", "US", "http://cloudtopit.com", 4.0, 34),
    ("Sunrise Bakery & Café", "bakery", "Portland", "US", None, 4.9, 567),
    ("Coastal Photography", "photography", "Portland", "US", "http://coastalphoto.squarespace.com", 4.4, 78),
    ("Apex Construction Co", "construction", "Dallas", "US", "http://apexconstruct.net", 3.7, 29),
    ("TrueNorth Accounting", "accounting firm", "Dallas", "US", None, 4.1, 56),
]

CAMPAIGNS_DATA = [
    {
        "name": "Website Outreach — No Website",
        "subject_template": "Quick idea for {{business_name}}",
        "body_template": """Hi {{business_name}},

I noticed your business doesn't have a website yet — which means potential customers searching online can't find you.

I help local businesses build modern, professional websites that attract more customers and bookings.

Would you be open to a free 15-minute chat to see if I could help?

Best,
{{sender_name}}""",
        "daily_limit": 50,
    },
    {
        "name": "Website Upgrade — Outdated Sites",
        "subject_template": "I spotted something on {{business_name}}'s website",
        "body_template": """Hi {{business_name}},

I came across your website and noticed it could be improved to better represent your business and convert more visitors into customers.

I specialize in modernizing websites for local businesses — faster loading, mobile-friendly, and designed to get you more bookings or calls.

I put together a few quick ideas specific to your business — would you like me to share them?

Best,
{{sender_name}}""",
        "daily_limit": 50,
    },
]


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Create a demo search job
        job = SearchJob(
            id=str(uuid.uuid4()),
            city="Multiple Cities",
            country="US",
            business_type="Various",
            status="completed",
            leads_found=len(BUSINESSES),
            leads_qualified=10,
        )
        db.add(job)
        await db.flush()

        # Seed leads
        for name, biz_type, city, country, website, rating, reviews in BUSINESSES:
            lead_score = round(random.uniform(5.5, 9.5), 1)
            website_score = None
            if website:
                website_score = round(random.uniform(2.0, 6.5), 1)
                lead_score = round(10 - website_score + random.uniform(-0.5, 0.5), 1)
            else:
                lead_score = round(random.uniform(8.5, 9.8), 1)

            lead_score = min(10.0, max(1.0, lead_score))
            status = LeadStatus.QUALIFIED if lead_score >= 6.0 else LeadStatus.DISQUALIFIED

            issues = []
            opps = []
            if not website:
                issues = ["No website found", "Not discoverable online", "Missing from Google Search"]
                opps = ["Full website build", "Google Business Profile setup", "SEO foundation", "Contact/booking form"]
            else:
                if website_score and website_score < 4:
                    issues = ["Outdated design (pre-2015)", "Not mobile responsive", "Slow load time", "No booking system"]
                    opps = ["Modern redesign", "Mobile-first rebuild", "Online booking integration", "SEO optimization"]
                else:
                    issues = ["Missing online booking", "No customer reviews widget", "Basic design"]
                    opps = ["Add booking system", "Reviews integration", "Design refresh"]

            email = None
            email_conf = 0.0
            if website:
                domain = website.replace("http://", "").replace("https://", "").split("/")[0]
                email = f"info@{domain}"
                email_conf = 0.85
            elif random.random() > 0.4:
                slug = name.lower().replace("'", "").replace(" ", "")[:12]
                email = f"info@{slug}.com"
                email_conf = 0.3

            lead = Lead(
                business_name=name,
                website=website,
                phone=f"+1 ({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
                address=f"{random.randint(100,9999)} Main St, {city}, {country}",
                city=city,
                country=country,
                business_type=biz_type,
                rating=rating,
                review_count=reviews,
                source=random.choice(["google_maps", "yelp", "yellowpages"]),
                email=email,
                email_confidence=email_conf,
                has_website=bool(website),
                website_score=website_score,
                lead_score=lead_score,
                analysis_notes={
                    "issues": issues,
                    "opportunities": opps,
                    "summary": f"{name} is a strong candidate for {'a new website build' if not website else 'a website redesign'}.",
                    "has_booking_system": False,
                    "is_mobile_friendly": bool(website) and website_score and website_score > 6,
                    "has_modern_design": bool(website) and website_score and website_score > 7,
                },
                status=status,
                search_job_id=job.id,
            )
            db.add(lead)

        # Seed campaigns
        for c_data in CAMPAIGNS_DATA:
            campaign = Campaign(**c_data)
            db.add(campaign)

        await db.commit()
        print(f"✅ Seeded {len(BUSINESSES)} leads and {len(CAMPAIGNS_DATA)} campaigns")


if __name__ == "__main__":
    asyncio.run(seed())
