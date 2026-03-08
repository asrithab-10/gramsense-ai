"""Application configuration using Pydantic settings."""

from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application
    app_name: str = Field(default="GramSense AI", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=False, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    # API
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000"],
        alias="CORS_ORIGINS"
    )
    
    # AWS Configuration
    aws_region: str = Field(default="ap-south-1", alias="AWS_REGION")
    aws_access_key_id: Optional[str] = Field(default=None, alias="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: Optional[str] = Field(default=None, alias="AWS_SECRET_ACCESS_KEY")
    
    # AWS Services
    aws_s3_bucket: str = Field(default="gramsense-data", alias="AWS_S3_BUCKET")
    aws_secrets_manager_secret_name: str = Field(
        default="gramsense/prod/secrets",
        alias="AWS_SECRETS_MANAGER_SECRET_NAME"
    )
    aws_cloudwatch_log_group: str = Field(
        default="/aws/gramsense/backend",
        alias="AWS_CLOUDWATCH_LOG_GROUP"
    )
    aws_sagemaker_endpoint_yield: str = Field(
        default="yield-predictor-endpoint",
        alias="AWS_SAGEMAKER_ENDPOINT_YIELD"
    )
    aws_sagemaker_endpoint_water: str = Field(
        default="water-predictor-endpoint",
        alias="AWS_SAGEMAKER_ENDPOINT_WATER"
    )
    aws_sagemaker_endpoint_income: str = Field(
        default="income-predictor-endpoint",
        alias="AWS_SAGEMAKER_ENDPOINT_INCOME"
    )
    
    # SageMaker Configuration
    sagemaker_role_arn: Optional[str] = Field(default=None, alias="SAGEMAKER_ROLE_ARN")
    
    @property
    def SAGEMAKER_YIELD_ENDPOINT(self) -> str:
        """Get yield predictor endpoint name"""
        return self.aws_sagemaker_endpoint_yield
    
    @property
    def SAGEMAKER_WATER_ENDPOINT(self) -> str:
        """Get water predictor endpoint name"""
        return self.aws_sagemaker_endpoint_water
    
    @property
    def SAGEMAKER_INCOME_ENDPOINT(self) -> str:
        """Get income predictor endpoint name"""
        return self.aws_sagemaker_endpoint_income
    
    @property
    def AWS_REGION(self) -> str:
        """Get AWS region"""
        return self.aws_region
    
    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:password@localhost:5432/gramsense",
        alias="DATABASE_URL"
    )
    database_pool_size: int = Field(default=20, alias="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=10, alias="DATABASE_MAX_OVERFLOW")
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    redis_ttl: int = Field(default=3600, alias="REDIS_TTL")
    
    # Security
    secret_key: str = Field(default="change-me-in-production", alias="SECRET_KEY")
    algorithm: str = Field(default="HS256", alias="ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=1440,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    
    # AWS Cognito
    cognito_user_pool_id: Optional[str] = Field(default=None, alias="COGNITO_USER_POOL_ID")
    cognito_client_id: Optional[str] = Field(default=None, alias="COGNITO_CLIENT_ID")
    cognito_region: str = Field(default="ap-south-1", alias="COGNITO_REGION")
    
    # External APIs
    imd_api_url: str = Field(
        default="https://api.imd.gov.in",
        alias="IMD_API_URL"
    )
    imd_api_key: Optional[str] = Field(default=None, alias="IMD_API_KEY")
    agmarknet_api_url: str = Field(
        default="https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
        alias="AGMARKNET_API_URL"
    )
    agmarknet_api_key: Optional[str] = Field(default=None, alias="AGMARKNET_API_KEY")
    
    # Feature Flags
    enable_cloudwatch_logging: bool = Field(
        default=True,
        alias="ENABLE_CLOUDWATCH_LOGGING"
    )
    enable_sagemaker_inference: bool = Field(
        default=False,
        alias="ENABLE_SAGEMAKER_INFERENCE"
    )
    enable_bias_monitoring: bool = Field(
        default=True,
        alias="ENABLE_BIAS_MONITORING"
    )
    
    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment.lower() == "development"


# Global settings instance
settings = Settings()
