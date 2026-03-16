# ⚡ LeadForge — AI-Powered Lead Generation for Freelancers

Find businesses that need your services, analyze their websites with AI, and send personalized outreach emails — all automatically.

---

## 📐 System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                             │
│                    Next.js 14 Frontend                          │
│          Dashboard · Leads · Find · Campaigns · Analytics       │
└─────────────────────────┬───────────────────────────────────────┘
                          │ HTTP / REST
┌─────────────────────────▼───────────────────────────────────────┐
│                    FastAPI Backend (Python)                      │
│  ┌──────────┐ ┌───────────┐ ┌──────────┐ ┌──────────────────┐  │
│  │  /leads  │ │/campaigns │ │/analytics│ │    /exports       │  │
│  └────┬─────┘ └─────┬─────┘ └────┬─────┘ └────────┬─────────┘  │
│       │             │            │                 │             │
│  ┌────▼─────────────▼────────────▼─────────────────▼─────────┐  │
│  │                  Service Layer                              │  │
│  │  LeadOrchestrator · BusinessScraper · WebsiteAnalyzer      │  │
│  │  EmailFinder · EmailPersonalizer · EmailService            │  │
│  └────┬──────────────────────┬──────────────────────┬─────────┘  │
└───────┼──────────────────────┼──────────────────────┼────────────┘
        │                      │                      │
┌───────▼──────┐   ┌───────────▼──────┐  ┌───────────▼────────┐
│  PostgreSQL  │   │   Redis + Celery  │  │   External APIs     │
│  (leads,     │   │   (async tasks,   │  │  Claude/OpenAI      │
│  campaigns,  │   │    job queues)    │  │  SerpAPI (Maps)     │
│  email logs) │   │                  │  │  Yelp · YP scraper  │
└──────────────┘   └──────────────────┘  └────────────────────┘
```

### Data Flow

```
User inputs city + niche
        │
        ▼
[1] BusinessScraper ──→ Google Maps (SerpAPI) + Yelp + Yellow Pages
        │                    Returns: name, website, phone, address, rating
        ▼
[2] EmailFinder ──→ Scan homepage + /contact page
        │                    Returns: email, confidence score
        ▼
[3] WebsiteAnalyzer ──→ Fetch page content → Claude/GPT analysis
        │                    Returns: website_score, lead_score, issues, opportunities
        ▼
[4] Lead stored in PostgreSQL with status = qualified / disqualified
        │
        ▼
[5] User selects leads → picks campaign → EmailPersonalizer personalizes
        │
        ▼
[6] EmailService sends via SMTP/SendGrid with rate limiting
        │
        ▼
[7] EmailLog stored → Dashboard updates
```

---

## 📁 Folder Structure

```
leadgen/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI route handlers
│   │   │   ├── leads.py        # Lead CRUD + search jobs
│   │   │   ├── campaigns.py    # Campaign management + email sending
│   │   │   ├── analytics.py    # Dashboard stats
│   │   │   ├── exports.py      # CSV/Excel export
│   │   │   └── auth.py         # JWT auth
│   │   ├── core/
│   │   │   └── config.py       # Pydantic settings (reads .env)
│   │   ├── db/
│   │   │   └── database.py     # Async SQLAlchemy engine + session
│   │   ├── models/
│   │   │   └── models.py       # ORM models: Lead, Campaign, EmailLog, etc.
│   │   ├── schemas/
│   │   │   └── schemas.py      # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── scraper.py      # BusinessScraper + EmailFinder
│   │   │   ├── analyzer.py     # WebsiteAnalyzer + EmailPersonalizer
│   │   │   ├── email_sender.py # SMTP + SendGrid email delivery
│   │   │   └── orchestrator.py # Pipeline coordinator
│   │   ├── tasks/
│   │   │   ├── celery_app.py   # Celery configuration
│   │   │   └── lead_tasks.py   # Async tasks for scaling
│   │   └── main.py             # FastAPI app entry point
│   ├── alembic/                # DB migration scripts
│   ├── requirements.txt
│   ├── alembic.ini
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                # Next.js 14 App Router pages
│   │   │   ├── page.tsx            # Dashboard
│   │   │   ├── find/page.tsx       # Lead search form
│   │   │   ├── leads/page.tsx      # Leads table + drawer
│   │   │   ├── campaigns/page.tsx  # Email campaign manager
│   │   │   ├── analytics/page.tsx  # Charts + funnel
│   │   │   └── settings/page.tsx   # Config reference
│   │   ├── components/
│   │   │   ├── layout/         # Sidebar, Providers
│   │   │   └── ui/             # ScoreBadge, StatusBadge
│   │   ├── lib/
│   │   │   └── api.ts          # Axios API client
│   │   └── types/
│   │       └── index.ts        # TypeScript interfaces
│   ├── tailwind.config.js
│   ├── next.config.mjs
│   └── Dockerfile
├── docker/
│   └── nginx.conf              # Reverse proxy config
├── scripts/
│   ├── schema.sql              # DB schema reference
│   └── seed.py                 # Demo data seeder
├── docker-compose.yml
└── .env.example
```

---

## 🚀 Run Locally (5 minutes)

### Prerequisites
- Docker & Docker Compose, OR
- Python 3.11+, Node.js 20+, PostgreSQL 15+

### Option A: Docker (Recommended)

```bash
# 1. Clone / copy the project
cd leadgen

# 2. Configure environment
cp .env.example .env
# Edit .env with your API keys (see Configuration below)

# 3. Start everything
docker compose up -d

# 4. (Optional) Seed demo data
docker compose exec backend python scripts/seed.py

# Open: http://localhost:3000
```

### Option B: Local Development

```bash
# ── Backend ──────────────────────────────────────────────────────

cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Configure environment
cp ../.env.example .env
# Edit .env

# Start PostgreSQL and Redis (or use Docker just for these)
docker compose up postgres redis -d

# Run migrations / create tables
uvicorn app.main:app --reload
# Tables are auto-created on first start

# (Optional) Seed demo data
python scripts/seed.py

# ── Frontend ─────────────────────────────────────────────────────

cd frontend
npm install
npm run dev

# Backend: http://localhost:8000
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
```

---

## ⚙️ Configuration

Copy `.env.example` to `.env` and fill in:

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | ✅ | Get from [console.anthropic.com](https://console.anthropic.com) |
| `AI_PROVIDER` | ✅ | `anthropic` or `openai` |
| `SMTP_USER` | ✅ | Your Gmail address |
| `SMTP_PASSWORD` | ✅ | Gmail App Password (not login password) |
| `SENDER_NAME` | ✅ | Your name shown in emails |
| `SERPAPI_KEY` | ⭐ | [serpapi.com](https://serpapi.com) — for Google Maps (100 free/month) |
| `SECRET_KEY` | ✅ | Random 32-char string for JWT |
| `MAX_EMAILS_PER_DAY` | — | Default: 100 |

### Gmail App Password Setup
1. Enable 2FA on Google account
2. Go to **Google Account → Security → App Passwords**
3. Create one named "LeadForge"
4. Use the 16-character password as `SMTP_PASSWORD`

---

## 🗄️ Database Schema

### Key Tables

**`leads`** — Core table storing all discovered businesses
- `lead_score` (1–10): AI-assigned score. Higher = business needs your services more
- `website_score` (1–10): How good their current website is. Lower = more opportunity
- `analysis_notes` (JSONB): `{issues[], opportunities[], summary, flags}`
- `status`: `new → analyzing → qualified/disqualified → email_sent → replied → converted`

**`search_jobs`** — Tracks each city/niche search request
**`campaigns`** — Email templates with personalization variables
**`email_logs`** — Every email sent, with delivery status tracking

---

## 🔌 API Reference

Full interactive docs at `http://localhost:8000/docs`

### Key Endpoints

```
POST /api/leads/search          Start a lead search job
GET  /api/leads/search/{id}     Poll job status
GET  /api/leads                 List/filter leads
GET  /api/campaigns             List campaigns
POST /api/campaigns             Create campaign
POST /api/campaigns/{id}/send   Send emails to selected leads
GET  /api/analytics/dashboard   Dashboard statistics
GET  /api/exports/leads.csv     Export as CSV
GET  /api/exports/leads.xlsx    Export as Excel
```

---

## 📧 Email Template Variables

In campaign templates, use:

| Variable | Replaced with |
|---|---|
| `{{business_name}}` | The business name |
| `{{sender_name}}` | Your name (from config) |

The AI further personalizes based on the specific issues found on each website.

---

## 🔒 Rate Limiting & Safety

- **Scraping**: 2s delay between requests, max 3 concurrent, rotating User-Agents
- **Email**: Configurable daily limit (default 100/day), 3–8s delay between sends
- **Deduplication**: Businesses already in DB are skipped automatically
- **Lead filtering**: Only leads with score ≥ 6.0 are marked "qualified"

---

## 📈 Scaling to 10,000 Leads/Day

Current single-server setup handles ~500 leads/day. Here's how to scale 20×:

### 1. Horizontal Worker Scaling (Celery)
```bash
# Run multiple scraping workers
celery -A app.tasks.celery_app worker \
  -Q scraping --concurrency=8 -n scraper@%h

# Run email workers separately  
celery -A app.tasks.celery_app worker \
  -Q email --concurrency=4 -n emailer@%h
```

### 2. Database Optimization
```sql
-- Partition leads table by created_at for faster queries
-- Add read replicas for analytics queries
-- Use connection pooling (PgBouncer)
```

### 3. Infrastructure (AWS/GCP)
```
- Backend: 3-5 FastAPI instances behind ALB
- Workers: 5-10 Celery workers on separate EC2/Cloud Run instances
- DB: RDS PostgreSQL with read replica
- Redis: ElastiCache cluster
- Scraping: Distribute across multiple IP addresses / proxies
```

### 4. Scraping at Scale
```python
# Use rotating proxies to avoid IP bans
# Apify platform for managed scraping ($)
# SerpAPI has 1000+ req/month plans ($25/mo)
# Multiple SerpAPI keys with round-robin
```

### 5. Email at Scale
```
- SendGrid is better than SMTP at scale (separate IP reputation)
- Use domain warming (start at 50/day, increase 10% weekly)
- Multiple sender domains for higher volume
- Monitor bounce/spam rates via SendGrid dashboard
```

### 6. Estimated Costs at 10K leads/day
```
SerpAPI (10K searches):    ~$75/month
Claude API (10K analyses): ~$15/month (using claude-haiku)
SendGrid (10K emails):     ~$20/month
AWS infrastructure:        ~$150/month
─────────────────────────────────────
Total:                     ~$260/month
```

---

## 🛡️ Legal & Ethical Notes

- Only contact businesses that are publicly listed
- Always include an unsubscribe option in emails
- Respect robots.txt on websites you scrape
- Comply with CAN-SPAM (US), GDPR (EU), CASL (Canada)
- Keep email sending rates low to maintain sender reputation

---

## 🐛 Troubleshooting

**Backend won't start:**
```bash
# Check postgres is running
docker compose ps
# Check logs
docker compose logs backend
```

**No leads found:**
- Add a `SERPAPI_KEY` for Google Maps data (best source)
- Yelp and Yellow Pages scraping may be blocked without residential proxies

**Emails not sending:**
- Verify Gmail App Password (not your Google login)
- Check SMTP port: 587 (TLS) or 465 (SSL)
- Check `docker compose logs backend` for SMTP errors

**AI analysis failing:**
- Verify `ANTHROPIC_API_KEY` is set correctly
- Check API key has sufficient credits

---

Built with ❤️ for freelance developers. MIT License.
