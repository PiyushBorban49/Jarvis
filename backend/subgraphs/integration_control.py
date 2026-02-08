
import os
import requests
import json
from typing import TypedDict, Literal, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langchain_groq import ChatGroq
from dotenv import load_dotenv

from config import config_manager
from integrations import whatsapp, email_client, spotify_client

load_dotenv()

class IntegrationState(TypedDict):
    query: str
    workflow: list[str]  # Required by graph signature
    result: Optional[str]

# Initialize LLM
llm = ChatGroq(model_name="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))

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
        "music": "handle_spotify",
        "play": "handle_spotify"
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
        "message": "string"
    })
    
    phone = params.get("phone_number")
    msg = params.get("message")
    
    if not phone or not msg:
        return {"result": "I couldn't understand who to message or what to say. Please specify a phone number and message."}
        
    result = whatsapp.send_whatsapp_message(phone, msg)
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
    clean_query = query.replace("play", "").replace("spotify", "").strip()
    
    if not clean_query:
        return {"result": "What song would you like to play?"}
        
    res = spotify_client.play_music(clean_query)
    if "error" in res:
         return {"result": f"Spotify Error: {res['error']}"}
    return {"result": res["status"]}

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
    graph.add_node("no_integration_active", no_integration_active)
    
    graph.add_edge(START, "check_integrations")
    graph.add_edge("delegate_to_moltbot", END)
    graph.add_edge("handle_whatsapp", END)
    graph.add_edge("handle_email", END)
    graph.add_edge("handle_spotify", END)
    graph.add_edge("no_integration_active", END)
    
    return graph.compile()
