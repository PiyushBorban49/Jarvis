
import langchain
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import Literal, Optional, TypedDict
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import os
from dotenv import load_dotenv
import pyautogui
import ast
from langchain_groq import ChatGroq
from integrations import spotify_client

class Spotify:
    def __init__(self):
        load_dotenv()
        self.client_ID = os.getenv('SPOTIFY_Client_ID')
        self.client_secret = os.getenv('SPOTIFY_Client_Secret')
        
        if not self.client_ID or not self.client_secret:
            print("Error: SPOTIFY_Client_ID or SPOTIFY_Client_Secret not found.")
            self.sp = None
            return

        self.callback = "http://127.0.0.1:8888/callback"
        self.scope = "user-modify-playback-state user-read-playback-state"

        try:
            self.sp = spotipy.Spotify(
                auth_manager=SpotifyOAuth(
                    client_id=self.client_ID,
                    client_secret=self.client_secret,
                    redirect_uri=self.callback,
                    scope=self.scope
                )
            )
        except Exception as e:
            print(f"Error initializing Spotify: {e}")
            self.sp = None

    def play_pause_music(self):
        pyautogui.press('playpause')
        return "Toggled Play/Pause."

    def next_track(self):
        pyautogui.press('nexttrack')
        return "Skipped to next track."

    def prev_track(self):
        pyautogui.press('prevtrack')
        return "Went back to previous track."
    
    def search_and_play(self, query):
        if not self.sp:
            return "Error: Spotify client not initialized."
            
        try:
            # Clean query more robustly: remove 'play', 'on spotify', etc. case-insensitively
            import re
            clean_query = re.sub(r'(?i)\bplay\b', '', query)
            clean_query = re.sub(r'(?i)\bon spotify\b', '', clean_query)
            clean_query = clean_query.strip()
            
            if not clean_query:
                return "Error: No song specified in query."
                
            res = spotify_client.play_music(clean_query)
            if "error" in res:
                return f"Spotify Error: {res['error']}"
            return res["status"]
        except Exception as e:
            return f"Error: {str(e)}"


class EntertainmentState(TypedDict):
    workflow: list[str]
    query: str
    result: Optional[str]
    topic: Optional[str]
    genre: Optional[str]

def generate_commands(state: EntertainmentState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are an entertainment agent.
    
    Available commands:
    - search_spotify
    - play_pause
    - next_track
    - prev_track
    - recommend_movie
    - tell_story
    - trivia_quiz
    - gaming_copilot
    - generate_art
    - tell_joke
    - get_lyrics
    - voice_change
    - summarize_podcast
    
    User Query: {query}
    
    IMPORTANT: For 'search_spotify', extract ONLY the song name and artist into the 'topic' field. Remove words like 'play' or 'on spotify'.
    
    Output Format (JSON):
    {{
        "workflow": ["command1"],
        "topic": "song_name by artist",
        "genre": "extracted_genre"
    }}
    """
    
    try:
        resp = llm.invoke(prompt).content
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        data = ast.literal_eval(resp.strip())
        workflow = data.get("workflow", [])
        topic = data.get("topic") or data.get("song_name") # Fallback
        genre = data.get("genre")
        
        # Pass topic/song as query if needed or keep original
        # For spotify, topic usually is song name
        if topic:
             state['query'] = topic # Update query to be specific for search
             
        return {"workflow": workflow, "topic": topic, "genre": genre}
    except:
        return {"workflow": []}


def router(state: EntertainmentState) -> Command[Literal["search_spotify", "play_pause", "next_track", "prev_track", "recommend_movie", "tell_story", "trivia_quiz", "gaming_copilot", "generate_art", "tell_joke", "get_lyrics", "voice_change", "summarize_podcast", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return END
    
    curr = lt[0]
    remaining = lt[1:]
    
    valid_nodes = ["search_spotify", "play_pause", "next_track", "prev_track", "recommend_movie", "tell_story", "trivia_quiz", "gaming_copilot", "generate_art", "tell_joke", "get_lyrics", "voice_change", "summarize_podcast"]
    if curr in valid_nodes:
        return Command(goto=curr, update={"workflow": remaining})
    
    return END

def search_spotify(state: EntertainmentState):
    spotify = Spotify()
    query = state['query']
    result = spotify.search_and_play(query)
    print(result)
    return {"result": result}

def next_track(state: EntertainmentState):
    spotify = Spotify()
    result = spotify.next_track()
    print(result)
    return {"result": result}

def play_pause(state: EntertainmentState):
    spotify = Spotify()
    result = spotify.play_pause_music()
    print(result)
    return {"result": result}

def prev_track(state: EntertainmentState):
    spotify = Spotify()
    result = spotify.prev_track()
    print(result)
    return {"result": result}

def recommend_movie(state: EntertainmentState):
    genre = state.get('genre') or "Action"
    return {"result": f"Recommended Movie ({genre}): Inception (8.8/10)"}

def tell_story(state: EntertainmentState):
    topic = state.get('topic') or "adventure"
    return {"result": f"Once upon a time, a hero went on a {topic}..."}

def trivia_quiz(state: EntertainmentState):
    return {"result": "Trivia: What is the capital of France? A) London B) Paris"}

def gaming_copilot(state: EntertainmentState):
    return {"result": "Gaming Copilot: Enemy detected on the left flank! (Mock)"}

def generate_art(state: EntertainmentState):
    return {"result": "Generating Art... [Image Created]"}

def tell_joke(state: EntertainmentState):
    return {"result": "Why did the developer go broke? Because he used up all his cache."}

def get_lyrics(state: EntertainmentState):
    song = state.get('topic') or "Current Song"
    return {"result": f"Lyrics for {song}: [La la la...]"}

def voice_change(state: EntertainmentState):
    return {"result": "Voice changed to: Robot Mode"}

def summarize_podcast(state: EntertainmentState):
    return {"result": "Podcast Summary: Discussed AI trends in 2026."}

def review(state: EntertainmentState) -> Command[Literal["router", "__end__"]]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    return Command(goto="__end__")

def build_music_graph():
    graph = StateGraph(EntertainmentState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("search_spotify", search_spotify)
    graph.add_node("next_track", next_track)
    graph.add_node("play_pause", play_pause)
    graph.add_node("prev_track", prev_track)
    graph.add_node("recommend_movie", recommend_movie)
    graph.add_node("tell_story", tell_story)
    graph.add_node("trivia_quiz", trivia_quiz)
    graph.add_node("gaming_copilot", gaming_copilot)
    graph.add_node("generate_art", generate_art)
    graph.add_node("tell_joke", tell_joke)
    graph.add_node("get_lyrics", get_lyrics)
    graph.add_node("voice_change", voice_change)
    graph.add_node("summarize_podcast", summarize_podcast)
    graph.add_node("review", review)

    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    for node in ["search_spotify", "next_track", "play_pause", "prev_track", "recommend_movie", "tell_story", "trivia_quiz", "gaming_copilot", "generate_art", "tell_joke", "get_lyrics", "voice_change", "summarize_podcast"]:
        graph.add_edge(node, "review")
    
    graph.add_edge("review", END)

    return graph.compile()
