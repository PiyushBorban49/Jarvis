import json
import asyncio
import os
from typing import TypedDict, Literal, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langchain_groq import ChatGroq
from dotenv import load_dotenv

from config import config_manager
from integrations import whatsapp, email_client, spotify_client, youtube, notion_sync, linear_task

load_dotenv()

class IntegrationState(TypedDict):
    query: str
    workflow: list[str]  # Required by graph signature
    result: Optional[str]

# Initialize LLM
llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))

def extract_params(query: str, schema: dict) -> dict:
    """Helper to extract parameters using LLM"""
    prompt = f"""
    Extract parameters from the user query based on the schema.
    Query: "{query}"
    Schema: {json.dumps(schema)}
    
    Return ONLY a valid JSON object matching the schema. 
    If a field cannot be found, use null.
    """
    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        # Clean potential markdown
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
            
        return json.loads(content)
    except Exception as e:
        print(f"LLM Extraction failed: {e}")
        return {}

def check_integrations(state: IntegrationState):
    settings = config_manager.load_settings()
    integrations = settings.get("integrations", {})
    query = state["query"].lower()
    
    # Identify service from query keywords
    service_handler_map = {
        "whatsapp": "handle_whatsapp",
        "email": "handle_email",
        "gmail": "handle_email",
        "spotify": "handle_spotify",
        "play": "handle_spotify",
        "youtube": "handle_youtube",
        "video": "handle_youtube",
        "notion": "handle_notion",
        "linear": "handle_linear",
        "ticket": "handle_linear",
        "issue": "handle_linear"
    }
    
    goto_node = None
    
    for keyword, handler in service_handler_map.items():
        if keyword in query:
            goto_node = handler
            break
            
    if goto_node:
        return Command(goto=goto_node)
            
    # Default to Moltbot for general browsing
    # We default to true/active if not explicitly disabled for now
    if integrations.get("moltbot", True):
        return Command(goto="delegate_to_moltbot")
    
    return Command(goto="no_integration_active")

def delegate_to_moltbot(state: IntegrationState):
    query = state["query"]
    print(f"Delegating to Moltbot subprocess with query: {query}")
    try:
        from services.moltbot_service import moltbot_service
        if not moltbot_service.is_running():
            print("Starting Moltbot subprocess...")
            if not moltbot_service.start():
                return {"result": "Failed to start Moltbot."}
        
        response = moltbot_service.send_task(query)
        if "error" in response:
            return {"result": f"Moltbot error: {response['error']}"}
            
        result = response.get("response") or response.get("message") or str(response)
        return {"result": f"Moltbot says: {result}"}
    except Exception as e:
        return {"result": f"Failed to connect to Moltbot: {e}"}

def handle_whatsapp(state: IntegrationState):
    query = state["query"]
    print(f"Processing WhatsApp request: {query}")
    
    params = extract_params(query, {
        "phone_number": "string (international format with +)",
        "recipient_name": "string (name of the person)",
        "message": "string",
        "image_path": "string (path to image file if requested)"
    })
    
    phone = params.get("phone_number")
    name = params.get("recipient_name")
    msg = params.get("message")
    image_path = params.get("image_path")
    
    # Check if there's a temp image from vision_control
    if not image_path and os.path.exists("temp_vision.jpg") and ("screenshot" in query.lower() or "image" in query.lower() or "picture" in query.lower()):
        image_path = os.path.abspath("temp_vision.jpg")
    
    if not phone and name:
        result = asyncio.run(whatsapp.send_whatsapp_to_name(name, msg, image_path=image_path))
        if "error" in result:
             return {"result": f"Failed to send WhatsApp browser message: {result['error']}"}
        return {"result": f"WhatsApp message {'with image ' if image_path else ''}sent to contact '{name}' via browser."}
        
    if not phone or not msg:
        return {"result": "I couldn't understand who to message or what to say. Please specify a phone number or contact name and message."}
        
    result = whatsapp.send_whatsapp_message(phone, msg) # pywhatkit doesn't easily support images via this simple call without more params
    if "error" in result:
        return {"result": f"Failed to send WhatsApp: {result['error']}"}
        
    return {"result": f"WhatsApp message sent to {phone}."}

def handle_email(state: IntegrationState):
    query = state["query"]
    print(f"Processing Email request: {query}")

    params = extract_params(query, {
        "recipient_email": "string",
        "subject": "string",
        "body": "string"
    })
    
    to_email = params.get("recipient_email")
    subject = params.get("subject") or "Message from Jarvis"
    body = params.get("body")
    
    if not to_email or not body:
         return {"result": "I need a recipient email and a message body to send an email."}

    result = email_client.send_email(to_email, subject, body)
    if "error" in result:
        return {"result": f"Failed to send email: {result['error']}"}
        
    return {"result": f"Email sent to {to_email}."}

def handle_spotify(state: IntegrationState):
    query = state["query"]
    import re
    # Remove 'play', 'spotify', 'on spotify' case-insensitively
    clean_query = re.sub(r'(?i)\bplay\b', '', query)
    clean_query = re.sub(r'(?i)\bon\b\s+spotify', '', clean_query)
    clean_query = re.sub(r'(?i)\bspotify\b', '', clean_query)
    clean_query = clean_query.strip()
    
    if not clean_query:
        return {"result": "What song would you like to play?"}
        
    res = spotify_client.play_music(clean_query)
    if "error" in res:
         return {"result": f"Spotify Error: {res['error']}"}
    return {"result": res["status"]}

def handle_youtube(state: IntegrationState):
    query = state["query"]
    clean_query = query.lower().replace("youtube", "").replace("search", "").replace("play", "").strip()
    result = youtube.youtube_control.search_and_play(clean_query)
    return {"result": result}

def handle_notion(state: IntegrationState):
    query = state["query"]
    params = extract_params(query, {
        "title": "string",
        "content": "string"
    })
    title = params.get("title") or "New Note from Jarvis"
    content = params.get("content") or f"Automatically synced: {query}"
    result = notion_sync.notion_control.create_page(title, content)
    return {"result": result}

def handle_linear(state: IntegrationState):
    query = state["query"]
    params = extract_params(query, {
        "title": "string",
        "description": "string"
    })
    title = params.get("title") or f"Task: {query}"
    desc = params.get("description") or "Auto-generated from Jarvis"
    result = linear_task.linear_control.create_issue(title, desc)
    return {"result": result}

def no_integration_active(state: IntegrationState):
    return {"result": "No active integrations found."}

def review(state: IntegrationState) -> Command[Literal["__end__"]]:
    return Command(goto="__end__")

def build_integration_graph():
    graph = StateGraph(IntegrationState)
    
    graph.add_node("check_integrations", check_integrations)
    graph.add_node("delegate_to_moltbot", delegate_to_moltbot)
    graph.add_node("handle_whatsapp", handle_whatsapp)
    graph.add_node("handle_email", handle_email)
    graph.add_node("handle_spotify", handle_spotify)
    graph.add_node("handle_youtube", handle_youtube)
    graph.add_node("handle_notion", handle_notion)
    graph.add_node("handle_linear", handle_linear)
    graph.add_node("no_integration_active", no_integration_active)
    
    graph.add_edge(START, "check_integrations")
    graph.add_edge("delegate_to_moltbot", END)
    graph.add_edge("handle_whatsapp", END)
    graph.add_edge("handle_email", END)
    graph.add_edge("handle_spotify", END)
    graph.add_edge("handle_youtube", END)
    graph.add_edge("handle_notion", END)
    graph.add_edge("handle_linear", END)
    graph.add_edge("no_integration_active", END)
    
    return graph.compile()
