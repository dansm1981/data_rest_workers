"""
Configuration settings for the UK Restaurants Data Platform.
"""

from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
        case_sensitive=False
    )
    
    # Application
    app_name: str = "UK Restaurants Data Platform"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    
    # Supabase Configuration
    supabase_url: str = Field(..., env="SUPABASE_URL")
    supabase_key: str = Field(..., env="SUPABASE_KEY")
    database_url: Optional[str] = Field(None, env="DATABASE_URL")
    
    # Redis Configuration
    redis_url: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    
    # AWS/S3 Configuration
    aws_access_key_id: Optional[str] = Field(None, env="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: Optional[str] = Field(None, env="AWS_SECRET_ACCESS_KEY")
    s3_bucket: Optional[str] = Field(None, env="S3_BUCKET")
    s3_region: str = Field(default="eu-west-2", env="S3_REGION")
    
    # API Configuration
    api_prefix: str = "/api/v1"
    allowed_origins: List[str] = Field(
        default=["http://localhost:3000", "https://localhost:3000"],
        env="ALLOWED_ORIGINS"
    )
    
    # Security
    secret_key: str = Field(..., env="SECRET_KEY")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Crawling Configuration
    crawl_delay_ms: int = Field(default=1000, env="CRAWL_DELAY_MS")
    max_concurrent_crawls: int = Field(default=5, env="MAX_CONCURRENT_CRAWLS")
    user_agent: str = Field(
        default="UK-Restaurants-Data-Platform/1.0 (+https://your-domain.com/bot)",
        env="USER_AGENT"
    )
    
    # Geocoding
    geocoding_provider: str = Field(default="nominatim", env="GEOCODING_PROVIDER")
    geocoding_api_key: Optional[str] = Field(None, env="GEOCODING_API_KEY")
    
    # LLM Configuration (for extraction)
    llm_provider: str = Field(default="openai", env="LLM_PROVIDER")
    llm_api_key: Optional[str] = Field(None, env="LLM_API_KEY")
    llm_model: str = Field(default="gpt-3.5-turbo", env="LLM_MODEL")
    
    # Monitoring
    sentry_dsn: Optional[str] = Field(None, env="SENTRY_DSN")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Rate Limiting
    rate_limit_requests: int = Field(default=60, env="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(default=60, env="RATE_LIMIT_WINDOW")


# Create settings instance with error handling
try:
    settings = Settings()
except Exception as e:
    print(f"⚠️  Configuration Error: {e}")
    print("📋 Required Environment Variables:")
    print("   SUPABASE_URL - Your Supabase project URL")
    print("   SUPABASE_KEY - Your Supabase service role key") 
    print("   SECRET_KEY - A secret key for JWT tokens")
    print("")
    print("📋 Optional Environment Variables:")
    print("   DATABASE_URL - Your PostgreSQL database URL (optional)")
    print("\n🔧 Set these in Railway → Service → Variables")
    raise
