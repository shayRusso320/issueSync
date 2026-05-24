"""
Shared FastAPI dependencies injected via Depends().
"""
from fastapi import Depends

from app.config import Settings, get_settings


def get_config(settings: Settings = Depends(get_settings)) -> Settings:
    """Dependency that yields the application settings."""
    return settings
