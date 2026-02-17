import os
import requests

class NotionIntegration:
    def __init__(self):
        self.token = os.getenv("NOTION_TOKEN")
        self.database_id = os.getenv("NOTION_DATABASE_ID")

    def create_page(self, title, content=""):
        if not self.token or not self.database_id:
            return "Notion API keys missing. Please set NOTION_TOKEN and NOTION_DATABASE_ID."

        url = "https://api.notion.com/v1/pages"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }
        
        data = {
            "parent": {"database_id": self.database_id},
            "properties": {
                "Title": {
                    "title": [
                        {"text": {"content": title}}
                    ]
                }
            },
            "children": [
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": content}}]
                    }
                }
            ]
        }

        try:
            response = requests.post(url, headers=headers, json=data)
            if response.status_code == 200:
                return f"Successfully created Notion page: '{title}'"
            else:
                return f"Notion Error: {response.text}"
        except Exception as e:
            return f"Notion Exception: {e}"

# Singleton
notion_control = NotionIntegration()
