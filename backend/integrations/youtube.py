import os
from googleapiclient.discovery import build
import webbrowser

class YouTubeIntegration:
    def __init__(self):
        self.api_key = os.getenv("YOUTUBE_API_KEY")
        if self.api_key:
            self.youtube = build("youtube", "v3", developerKey=self.api_key)
        else:
            self.youtube = None

    def search_and_play(self, query):
        if not self.youtube:
            # Fallback to simple web search if no API key
            url = f"https://www.youtube.com/results?search_query={query}"
            webbrowser.open(url)
            return f"Searched YouTube for '{query}' and opened results in browser."

        try:
            request = self.youtube.search().list(
                q=query,
                part="snippet",
                maxResults=1,
                type="video"
            )
            response = request.execute()
            
            if response['items']:
                video_id = response['items'][0]['id']['videoId']
                title = response['items'][0]['snippet']['title']
                url = f"https://www.youtube.com/watch?v={video_id}"
                webbrowser.open(url)
                return f"Playing '{title}' on YouTube."
            else:
                return "No videos found for that query."
        except Exception as e:
            return f"YouTube API Error: {e}"

# Singleton
youtube_control = YouTubeIntegration()
