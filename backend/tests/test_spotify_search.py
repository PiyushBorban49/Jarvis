
import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv

load_dotenv()

def test_search(query):
    client_id = os.getenv('SPOTIFY_Client_ID')
    client_secret = os.getenv('SPOTIFY_Client_Secret')
    callback = "http://127.0.0.1:8888/callback"
    scope = "user-modify-playback-state user-read-playback-state"

    if not client_id or not client_secret:
        print("Error: SPOTIFY_Client_ID or SPOTIFY_Client_Secret not found.")
        return

    try:
        sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=client_id,
                client_secret=client_secret,
                redirect_uri=callback,
                scope=scope
            )
        )
        
        # Clean query like in music_control.py
        import re
        clean_query = re.sub(r'(?i)\bplay\b', '', query)
        clean_query = re.sub(r'(?i)\bon spotify\b', '', clean_query)
        clean_query = clean_query.strip()
        print(f"Searching for: '{clean_query}'")
        
        result = sp.search(q=clean_query, limit=5, type='track')
        tracks = result['tracks']['items']
        
        if not tracks:
            print("No tracks found.")
            return

        for i, track in enumerate(tracks):
            print(f"{i+1}. {track['name']} by {track['artists'][0]['name']} (URI: {track['uri']})")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    queries = [
        "Play Bones by imagine dragon on spotify",
        "Bones by imagine dragon",
        "Bones imagine dragon"
    ]
    for q in queries:
        print(f"\n--- Query: {q} ---")
        test_search(q)
