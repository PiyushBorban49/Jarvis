
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from config import config_manager

router = APIRouter()

class SettingsUpdate(BaseModel):
    llm: Optional[Dict[str, Any]] = None
    voice: Optional[Dict[str, Any]] = None
    integrations: Optional[Dict[str, bool]] = None
    api_keys: Optional[Dict[str, str]] = None

@router.get("/settings")
def get_settings():
    return config_manager.load_settings()

@router.post("/settings")
def update_settings(settings: SettingsUpdate):
    # Convert pydantic model to dict, excluding None
    update_data = settings.dict(exclude_unset=True)
    config_manager.save_settings(update_data)
    return {"status": "success", "settings": config_manager.load_settings()}
