
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import os

def get_spotify_client():
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://localhost:8888/callback")
    
    if not client_id or not client_secret:
        return None
        
    try:
        scope = "user-modify-playback-state"
        sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            scope=scope
        ))
        return sp
    except:
        return None

def play_music(query: str) -> dict:
    sp = get_spotify_client()
    if not sp:
        return {"error": "Spotify credentials missing or invalid"}
        
    try:
        # Search for track
        results = sp.search(q=query, limit=1, type='track')
        if not results['tracks']['items']:
            return {"error": "No track found"}
            
        track_uri = results['tracks']['items'][0]['uri']
        song_name = results['tracks']['items'][0]['name']
        
        # Start playback
        try:
            sp.start_playback(uris=[track_uri])
        except spotipy.exceptions.SpotifyException as e:
            if "No active device found" in str(e):
                # Try to open the URI which might wake up the app and start playback on some systems
                # or at least show the song
                import os
                os.system(f"start {track_uri}")
                return {"status": f"No active device found, but sent {song_name} to Spotify app."}
            raise e
            
        return {"status": f"Playing {song_name}"}
    except Exception as e:
        return {"error": str(e)}
