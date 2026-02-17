"""
Notion advanced integration
"""
import os
import requests
from typing import Optional, List, Dict
from utils.logging_config import logger
from utils.error_handling import retry_with_backoff

class NotionClient:
    def __init__(self):
        self.token = os.getenv("NOTION_API_KEY")
        self.base_url = "https://api.notion.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }
    
    @retry_with_backoff(max_retries=3)
    def create_page(self, database_id: str, properties: Dict) -> dict:
        """Create a new page in database"""
        if not self.token:
            return {"error": "Notion not authenticated"}
        
        try:
            url = f"{self.base_url}/pages"
            payload = {
                "parent": {"database_id": database_id},
                "properties": properties
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                return {"status": "success", "page_id": data.get("id", "")}
            else:
                return {"error": f"Status {response.status_code}: {response.text}"}
        except Exception as e:
            logger.error(f"Notion create page error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def query_database(self, database_id: str, filter_obj: Optional[Dict] = None) -> dict:
        """Query database with optional filter"""
        if not self.token:
            return {"error": "Notion not authenticated"}
        
        try:
            url = f"{self.base_url}/databases/{database_id}/query"
            payload = {}
            if filter_obj:
                payload["filter"] = filter_obj
            
            response = requests.post(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                return {"status": "success", "results": data.get("results", [])}
            else:
                return {"error": f"Status {response.status_code}"}
        except Exception as e:
            logger.error(f"Notion query error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def update_page(self, page_id: str, properties: Dict) -> dict:
        """Update page properties"""
        if not self.token:
            return {"error": "Notion not authenticated"}
        
        try:
            url = f"{self.base_url}/pages/{page_id}"
            payload = {"properties": properties}
            
            response = requests.patch(url, headers=self.headers, json=payload)
            
            if response.status_code == 200:
                return {"status": "success"}
            else:
                return {"error": f"Status {response.status_code}"}
        except Exception as e:
            logger.error(f"Notion update error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def add_task(self, database_id: str, title: str, status: str = "Not started") -> dict:
        """Add task to Notion database"""
        properties = {
            "Name": {"title": [{"text": {"content": title}}]},
            "Status": {"select": {"name": status}}
        }
        return self.create_page(database_id, properties)
    
    @retry_with_backoff(max_retries=3)
    def get_tasks(self, database_id: str, status: Optional[str] = None) -> dict:
        """Get tasks from database"""
        filter_obj = None
        if status:
            filter_obj = {
                "property": "Status",
                "select": {"equals": status}
            }
        return self.query_database(database_id, filter_obj)

# Singleton
notion_client = NotionClient()
