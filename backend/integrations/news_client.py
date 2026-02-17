import os
import requests
from typing import Optional, List

class NewsClient:
    def __init__(self):
        self.api_key = os.getenv("NEWS_API_KEY")
        self.base_url = "https://newsapi.org/v2"
    
    def get_top_headlines(self, category: Optional[str] = None, country: str = "us", max_results: int = 5) -> dict:
        """
        Get top headlines
        
        Args:
            category: business, entertainment, general, health, science, sports, technology
            country: Country code (us, gb, etc.)
            max_results: Number of articles to return
        """
        if not self.api_key:
            return {"error": "News API key not configured"}
        
        url = f"{self.base_url}/top-headlines"
        params = {
            "apiKey": self.api_key,
            "country": country,
            "pageSize": max_results
        }
        
        if category:
            params["category"] = category
        
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                articles = data.get("articles", [])
                
                return {
                    "status": "success",
                    "count": len(articles),
                    "articles": [
                        {
                            "title": article["title"],
                            "description": article.get("description", ""),
                            "source": article["source"]["name"],
                            "url": article["url"],
                            "published_at": article["publishedAt"]
                        }
                        for article in articles
                    ]
                }
            else:
                return {"error": f"Failed to fetch news: {response.json().get('message', 'Unknown error')}"}
        except Exception as e:
            return {"error": str(e)}
    
    def search_news(self, query: str, max_results: int = 5) -> dict:
        """
        Search for news articles
        
        Args:
            query: Search query
            max_results: Number of articles to return
        """
        if not self.api_key:
            return {"error": "News API key not configured"}
        
        url = f"{self.base_url}/everything"
        params = {
            "apiKey": self.api_key,
            "q": query,
            "pageSize": max_results,
            "sortBy": "publishedAt"
        }
        
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                articles = data.get("articles", [])
                
                return {
                    "status": "success",
                    "count": len(articles),
                    "articles": [
                        {
                            "title": article["title"],
                            "description": article.get("description", ""),
                            "source": article["source"]["name"],
                            "url": article["url"]
                        }
                        for article in articles
                    ]
                }
            else:
                return {"error": f"Failed to search news: {response.json().get('message', 'Unknown error')}"}
        except Exception as e:
            return {"error": str(e)}

# Singleton
news_client = NewsClient()
