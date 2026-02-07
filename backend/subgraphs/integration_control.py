
import os
import requests
from typing import TypedDict, Literal, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from config import config_manager

class IntegrationState(TypedDict):
    query: str
    workflow: list[str]
    result: Optional[str]

def check_integrations(state: IntegrationState):
    settings = config_manager.load_settings()
    integrations = settings.get("integrations", {})
    query = state["query"].lower()
    
    # Identify service from query keywords
    service_map = {
        "whatsapp": "whatsapp",
        "email": "email",
        "gmail": "email",
        "twitter": "twitter",
        "linkedin": "linkedin",
        "notion": "notion",
        "spotify": "spotify"
    }
    
    requested_service = None
    for keyword, service in service_map.items():
        if keyword in query:
            requested_service = service
            break
            
    # If a specific service is requested, check if it's enabled
    if requested_service:
        if integrations.get(requested_service):
            return Command(goto="delegate_to_moltbot")
        else:
            return Command(goto="no_integration_active", update={"result": f"The {requested_service} integration is not enabled. Please enable it in Settings."})
            
    # Default to Moltbot if generic browser task or moltbot enabled
    if integrations.get("moltbot"):
        return Command(goto="delegate_to_moltbot")
    
    return Command(goto="no_integration_active")

def delegate_to_moltbot(state: IntegrationState):
    query = state["query"]
    settings = config_manager.load_settings()
    
    print(f"Delegating to Moltbot subprocess with query: {query}")
    
    try:
        # Use Moltbot subprocess service
        from services.moltbot_service import moltbot_service
        
        # Ensure Moltbot is running
        if not moltbot_service.is_running():
            print("Starting Moltbot subprocess...")
            if not moltbot_service.start():
                return {"result": "Failed to start Moltbot. Please run: python backend/install_moltbot.py (or manually: npm install -g moltbot)"}
        
        # Send task to Moltbot
        response = moltbot_service.send_task(query)
        
        if "error" in response:
            return {"result": f"Moltbot error: {response['error']}"}
        
        result = response.get("response") or response.get("message") or str(response)
        return {"result": f"Moltbot says: {result}"}
            
    except Exception as e:
        return {"result": f"Failed to connect to Moltbot: {e}"}

def no_integration_active(state: IntegrationState):
    result = state.get("result") or "No active integrations found. Please enable them in Settings."
    return {"result": result}

def review(state: IntegrationState) -> Command[Literal["__end__"]]:
    return Command(goto="__end__")

def build_integration_graph():
    graph = StateGraph(IntegrationState)
    
    graph.add_node("check_integrations", check_integrations)
    graph.add_node("delegate_to_moltbot", delegate_to_moltbot)
    graph.add_node("no_integration_active", no_integration_active)
    graph.add_node("review", review)
    
    graph.add_edge(START, "check_integrations")
    graph.add_edge("delegate_to_moltbot", "review")
    graph.add_edge("no_integration_active", "review")
    graph.add_edge("review", END)
    
    return graph.compile()
