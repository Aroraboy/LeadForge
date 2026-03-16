from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "LeadForge"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production-use-random-32-chars"
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://leadforge:leadforge@localhost:5432/leadforge"
    
    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # AI
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    AI_PROVIDER: str = "groq"  # "groq" (free), "gemini", "anthropic", or "openai"
    
    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SENDER_NAME: str = "Your Name"
    SENDGRID_API_KEY: str = ""
    EMAIL_PROVIDER: str = "smtp"  # or "sendgrid"
    
    # Rate Limits
    SCRAPE_DELAY_SECONDS: float = 2.0
    MAX_EMAILS_PER_DAY: int = 100
    MAX_SCRAPE_CONCURRENT: int = 3
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
    
    # Google Maps (SerpAPI for Maps results)
    SERPAPI_KEY: str = ""
    
    class Config:
        env_file = [".env", "../.env"]
        case_sensitive = True


settings = Settings()
