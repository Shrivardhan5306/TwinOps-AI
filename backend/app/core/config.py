from typing import Optional, List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application & Environment Settings
    APP_NAME: str = "TwinOps AI"
    ENVIRONMENT: str = "development"
    APP_ENV: Optional[str] = None
    DEBUG: bool = True
    DEMO_MODE: bool = True

    # Server Settings
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8001

    # Database Settings
    DATABASE_URL: str = "postgresql+psycopg2://twinops_user:twinops_password@127.0.0.1:5433/twinops_db"
    POSTGRES_HOST: str = "127.0.0.1"
    POSTGRES_PORT: int = 5433
    POSTGRES_DB: str = "twinops_db"
    POSTGRES_USER: str = "twinops_user"
    POSTGRES_PASSWORD: str = "twinops_password"

    # Neo4j Settings
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_USERNAME: Optional[str] = None
    NEO4J_PASSWORD: str = "twinops_password"

    # AWS Credentials
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"
    AWS_SESSION_TOKEN: Optional[str] = None

    # Azure Credentials
    AZURE_TENANT_ID: Optional[str] = None
    AZURE_CLIENT_ID: Optional[str] = None
    AZURE_CLIENT_SECRET: Optional[str] = None
    AZURE_SUBSCRIPTION_ID: Optional[str] = None

    # GCP Credentials
    GCP_PROJECT_ID: Optional[str] = None
    GCP_CREDENTIALS_FILE: Optional[str] = None
    GCP_REGION: str = "us-central1"

    # LLM Provider Configuration
    LLM_PROVIDER: str = "mock"
    LLM_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gpt-4o-mini"

    # Security & CORS Configuration
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000,http://localhost:8001,http://127.0.0.1:8001,http://localhost:8000,http://127.0.0.1:8000"

    @property
    def active_env(self) -> str:
        return self.APP_ENV or self.ENVIRONMENT

    @property
    def active_neo4j_user(self) -> str:
        return self.NEO4J_USERNAME or self.NEO4J_USER or "neo4j"

    @property
    def is_aws_configured(self) -> bool:
        if not self.AWS_ACCESS_KEY_ID or not self.AWS_SECRET_ACCESS_KEY:
            return False
        if "your_" in self.AWS_ACCESS_KEY_ID.lower() or "your_" in self.AWS_SECRET_ACCESS_KEY.lower():
            return False
        return True

    @property
    def is_azure_configured(self) -> bool:
        if not all([self.AZURE_TENANT_ID, self.AZURE_CLIENT_ID, self.AZURE_CLIENT_SECRET, self.AZURE_SUBSCRIPTION_ID]):
            return False
        if any("your_" in str(val).lower() for val in [self.AZURE_TENANT_ID, self.AZURE_CLIENT_ID, self.AZURE_CLIENT_SECRET, self.AZURE_SUBSCRIPTION_ID]):
            return False
        return True

    @property
    def is_gcp_configured(self) -> bool:
        if not self.GCP_PROJECT_ID or not self.GCP_CREDENTIALS_FILE:
            return False
        if "your_" in self.GCP_PROJECT_ID.lower():
            return False
        return True

    @property
    def cors_origins_list(self) -> List[str]:
        if not self.CORS_ORIGINS:
            return ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8001", "http://127.0.0.1:8001"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
