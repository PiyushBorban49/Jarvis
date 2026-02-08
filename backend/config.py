
import json
import os
from typing import Dict, Any

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "settings.json")

DEFAULT_SETTINGS = {
    "llm": {
        "model": "llama-3.3-70b-versatile",
        "temperature": 0.7
    },
    "voice": {
        "volume": 1.0,
        "speed": 1.0
    },
    
    "integrations": {
        "moltbot": True,
        "home_assistant": False,
        "whatsapp": True,
        "email": True,
        "twitter": False,
        "linkedin": False,
        "notion": False,
        "spotify": True
    },
    "api_keys": {
        "moltbot_url": "http://localhost:3000"
    }
}

class ConfigManager:
    def __init__(self):
        self.settings_file = SETTINGS_FILE
        self._ensure_settings_exist()

    def _ensure_settings_exist(self):
        os.makedirs(os.path.dirname(self.settings_file), exist_ok=True)
        if not os.path.exists(self.settings_file):
            self.save_settings(DEFAULT_SETTINGS)

    def load_settings(self) -> Dict[str, Any]:
        try:
            with open(self.settings_file, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading settings: {e}")
            return DEFAULT_SETTINGS

    def save_settings(self, settings: Dict[str, Any]):
        try:
            # Merge with existing so we don't lose keys if partial update
            current = self.load_settings()
            current.update(settings)
            
            with open(self.settings_file, "w") as f:
                json.dump(current, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def get(self, key: str, default=None):
        settings = self.load_settings()
        return settings.get(key, default)

config_manager = ConfigManager()
