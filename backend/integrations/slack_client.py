"""
Complete Slack integration
"""
import os
import requests
from typing import Optional, List, Dict
from utils.logging_config import logger
from utils.error_handling import retry_with_backoff

class SlackClient:
    def __init__(self):
        self.token = os.getenv("SLACK_BOT_TOKEN")
        self.base_url = "https://slack.com/api"
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    @retry_with_backoff(max_retries=3)
    def send_message(self, channel: str, text: str, blocks: Optional[List[Dict]] = None) -> dict:
        """Send a message to Slack channel"""
        if not self.token:
            return {"error": "Slack token not configured"}
        
        url = f"{self.base_url}/chat.postMessage"
        payload = {
            "channel": channel,
            "text": text
        }
        
        if blocks:
            payload["blocks"] = blocks
        
        try:
            response = requests.post(url, headers=self.headers, json=payload)
            data = response.json()
            
            if data.get("ok"):
                return {"status": "success", "ts": data.get("ts")}
            else:
                return {"error": data.get("error", "Unknown error")}
        except Exception as e:
            logger.error(f"Slack send message error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def list_channels(self) -> dict:
        """List all channels"""
        if not self.token:
            return {"error": "Slack token not configured"}
        
        url = f"{self.base_url}/conversations.list"
        
        try:
            response = requests.get(url, headers=self.headers)
            data = response.json()
            
            if data.get("ok"):
                channels = [
                    {"id": ch["id"], "name": ch["name"]}
                    for ch in data.get("channels", [])
                ]
                return {"status": "success", "channels": channels}
            else:
                return {"error": data.get("error", "Unknown error")}
        except Exception as e:
            logger.error(f"Slack list channels error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def get_messages(self, channel: str, limit: int = 10) -> dict:
        """Get recent messages from channel"""
        if not self.token:
            return {"error": "Slack token not configured"}
        
        url = f"{self.base_url}/conversations.history"
        params = {
            "channel": channel,
            "limit": limit
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            data = response.json()
            
            if data.get("ok"):
                messages = [
                    {
                        "text": msg.get("text", ""),
                        "user": msg.get("user", ""),
                        "ts": msg.get("ts", "")
                    }
                    for msg in data.get("messages", [])
                ]
                return {"status": "success", "messages": messages}
            else:
                return {"error": data.get("error", "Unknown error")}
        except Exception as e:
            logger.error(f"Slack get messages error: {e}")
            return {"error": str(e)}

# Singleton
slack_client = SlackClient()
