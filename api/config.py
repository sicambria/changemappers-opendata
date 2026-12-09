"""
API Configuration
"""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    app_name: str = "ChangeMappers OpenData API"
    app_version: str = "2.0.0"
    app_description: str = "REST API for accessing the ChangeMappers knowledge graph"
    
    data_dir: Path = Path(__file__).parent.parent / "data" / "entities"
    schemas_dir: Path = Path(__file__).parent.parent / "schemas" / "entities"
    
    
    cors_origins: list[str] = ["*"]
    
    debug: bool = False
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
