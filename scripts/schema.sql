-- LeadForge Database Schema
-- Auto-generated reference — actual tables are managed by SQLAlchemy + Alembic

-- ─── Users ───────────────────────────────────────────────────────────────────
CREATE TABLE users (
    id          VARCHAR PRIMARY KEY,
    email       VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name   VARCHAR(255),
    is_active   BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- ─── Search Jobs ──────────────────────────────────────────────────────────────
CREATE TABLE search_jobs (
    id              VARCHAR PRIMARY KEY,
    city            VARCHAR(100) NOT NULL,
    country         VARCHAR(100) NOT NULL,
    business_type   VARCHAR(100) NOT NULL,
    status          VARCHAR(50) DEFAULT 'pending',   -- pending|running|completed|failed
    leads_found     INTEGER DEFAULT 0,
    leads_qualified INTEGER DEFAULT 0,
    error_message   TEXT,
    created_at      TIMESTAMP DEFAULT NOW(),
    completed_at    TIMESTAMP
);
CREATE INDEX idx_jobs_status ON search_jobs(status);
CREATE INDEX idx_jobs_created ON search_jobs(created_at DESC);

-- ─── Leads ────────────────────────────────────────────────────────────────────
CREATE TABLE leads (
    id                VARCHAR PRIMARY KEY,
    -- Business info
    business_name     VARCHAR(255) NOT NULL,
    website           VARCHAR(500),
    phone             VARCHAR(50),
    address           TEXT,
    city              VARCHAR(100),
    country           VARCHAR(100),
    business_type     VARCHAR(100),
    rating            FLOAT,
    review_count      INTEGER DEFAULT 0,
    source            VARCHAR(50),               -- google_maps|yelp|yellowpages
    -- Contact
    email             VARCHAR(255),
    email_confidence  FLOAT DEFAULT 0.0,         -- 0.0 – 1.0
    -- AI analysis
    has_website       BOOLEAN DEFAULT FALSE,
    website_score     FLOAT,                     -- 1–10 (lower = needs work)
    lead_score        FLOAT,                     -- 1–10 (higher = better lead)
    analysis_notes    JSONB,                     -- {issues, opportunities, summary, flags}
    -- Status
    status            VARCHAR(50) DEFAULT 'new', -- new|analyzing|qualified|disqualified|email_sent|replied|converted
    -- Relations
    search_job_id     VARCHAR REFERENCES search_jobs(id),
    -- Timestamps
    created_at        TIMESTAMP DEFAULT NOW(),
    updated_at        TIMESTAMP DEFAULT NOW()
);

-- Key indexes for dashboard queries
CREATE INDEX idx_leads_status      ON leads(status);
CREATE INDEX idx_leads_lead_score  ON leads(lead_score DESC NULLS LAST);
CREATE INDEX idx_leads_city        ON leads(city);
CREATE INDEX idx_leads_business_type ON leads(business_type);
CREATE INDEX idx_leads_email       ON leads(email) WHERE email IS NOT NULL;
CREATE INDEX idx_leads_created     ON leads(created_at DESC);
CREATE INDEX idx_leads_job         ON leads(search_job_id);
-- Full-text search
CREATE INDEX idx_leads_name_fts    ON leads USING gin(to_tsvector('english', business_name));

-- ─── Campaigns ───────────────────────────────────────────────────────────────
CREATE TABLE campaigns (
    id                VARCHAR PRIMARY KEY,
    name              VARCHAR(255) NOT NULL,
    subject_template  TEXT NOT NULL,
    body_template     TEXT NOT NULL,
    sender_name       VARCHAR(100),
    sender_email      VARCHAR(255),
    daily_limit       INTEGER DEFAULT 50,
    emails_sent_today INTEGER DEFAULT 0,
    total_sent        INTEGER DEFAULT 0,
    total_opened      INTEGER DEFAULT 0,
    total_replied     INTEGER DEFAULT 0,
    is_active         BOOLEAN DEFAULT TRUE,
    created_at        TIMESTAMP DEFAULT NOW(),
    updated_at        TIMESTAMP DEFAULT NOW()
);

-- ─── Email Logs ───────────────────────────────────────────────────────────────
CREATE TABLE email_logs (
    id          VARCHAR PRIMARY KEY,
    lead_id     VARCHAR NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    campaign_id VARCHAR REFERENCES campaigns(id),
    to_email    VARCHAR(255) NOT NULL,
    subject     TEXT,
    body        TEXT,
    status      VARCHAR(50) DEFAULT 'pending',  -- pending|sent|failed|opened|replied|bounced
    error_message TEXT,
    sent_at     TIMESTAMP,
    opened_at   TIMESTAMP,
    replied_at  TIMESTAMP,
    created_at  TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_email_logs_lead     ON email_logs(lead_id);
CREATE INDEX idx_email_logs_campaign ON email_logs(campaign_id);
CREATE INDEX idx_email_logs_status   ON email_logs(status);
CREATE INDEX idx_email_logs_created  ON email_logs(created_at DESC);
