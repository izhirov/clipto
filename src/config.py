from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Database settings
    database_path: str = "data/app.db"
    
    # Worker settings
    job_retention_days: int = 7
    
    # Logging settings
    log_level: str = "INFO"
    log_format: str = "json"  # json or text
    
    # Application settings
    app_name: str = "Async Worker Project"
    debug: bool = False