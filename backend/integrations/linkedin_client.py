"""
LinkedIn automation integration
"""
import os
import requests
from typing import Optional, List, Dict
from utils.logging_config import logger
from utils.error_handling import retry_with_backoff

class LinkedInClient:
    def __init__(self):
        self.access_token = os.getenv("LINKEDIN_ACCESS_TOKEN")
        self.base_url = "https://api.linkedin.com/v2"
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
        }
    
    @retry_with_backoff(max_retries=3)
    def get_profile(self) -> dict:
        """Get user profile"""
        if not self.access_token:
            return {"error": "LinkedIn not authenticated"}
        
        try:
            url = f"{self.base_url}/me"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "success",
                    "name": f"{data.get('localizedFirstName', '')} {data.get('localizedLastName', '')}",
                    "id": data.get('id', '')
                }
            else:
                return {"error": f"Status {response.status_code}"}
        except Exception as e:
            logger.error(f"LinkedIn profile error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def post_update(self, text: str, visibility: str = "PUBLIC") -> dict:
        """Post a status update"""
        if not self.access_token:
            return {"error": "LinkedIn not authenticated"}
        
        try:
            # Get user ID first
            profile = self.get_profile()
            if "error" in profile:
                return profile
            
            user_id = profile["id"]
            
            url = f"{self.base_url}/ugcPosts"
            payload = {
                "author": f"urn:li:person:{user_id}",
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": text
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": visibility
                }
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 201:
                return {"status": "success", "post_id": response.json().get("id", "")}
            else:
                return {"error": f"Status {response.status_code}: {response.text}"}
        except Exception as e:
            logger.error(f"LinkedIn post error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def send_message(self, recipient_id: str, message: str) -> dict:
        """Send a direct message"""
        if not self.access_token:
            return {"error": "LinkedIn not authenticated"}
        
        try:
            profile = self.get_profile()
            if "error" in profile:
                return profile
            
            user_id = profile["id"]
            
            url = f"{self.base_url}/messages"
            payload = {
                "recipients": [f"urn:li:person:{recipient_id}"],
                "subject": "Message from JARVIS",
                "body": message,
                "sender": f"urn:li:person:{user_id}"
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 201:
                return {"status": "success"}
            else:
                return {"error": f"Status {response.status_code}"}
        except Exception as e:
            logger.error(f"LinkedIn message error: {e}")
            return {"error": str(e)}

# Singleton
linkedin_client = LinkedInClient()
