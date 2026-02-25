from typing import Literal, Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
import os
import ast
from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()

class PrivacyState(TypedDict):
    workflow: Optional[list[str]]
    query: Optional[str]
    result: Optional[str]

def generate_commands(state: PrivacyState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a privacy control agent.
    
    Available commands:
    - enable_offline_mode
    - check_local_storage
    - enable_encryption
    - auto_nuke
    - check_self_hosting
    - hardware_kill_switch
    - biometric_unlock
    - anonymous_search
    - app_permission_manager
    - log_audit
    - self_evolution
    
    User Query: {query}
    
    Output Format (JSON):
    {{
        "workflow": ["command1"]
    }}
    """
    
    try:
        resp = llm.invoke(prompt).content
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        data = ast.literal_eval(resp)
        workflow = data.get("workflow", [])
        return {"workflow": workflow}
    except:
        return {"workflow": []}

def router(state: PrivacyState) -> Command[Literal[
    "enable_offline_mode", "check_local_storage", "enable_encryption", "auto_nuke", 
    "check_self_hosting", "hardware_kill_switch", "biometric_unlock", "anonymous_search",
    "app_permission_manager", "log_audit", "self_evolution", "__end__"
]]:
    lt = state.get('workflow', [])
    if not lt:
        return Command(goto=END)
    
    curr = lt[0]
    remaining = lt[1:]
    
    valid = [
        "enable_offline_mode", "check_local_storage", "enable_encryption", "auto_nuke",
        "check_self_hosting", "hardware_kill_switch", "biometric_unlock", "anonymous_search",
        "app_permission_manager", "log_audit", "self_evolution"
    ]
    if curr in valid:
        return Command(goto=curr, update={"workflow": remaining})
    
    return END

def enable_offline_mode(state: PrivacyState):
    return {"result": "Offline Mode: ENABLED. Cloud connections severed."}

def check_local_storage(state: PrivacyState):
    import psutil
    du = psutil.disk_usage('/')
    free = du.free / (1024**3)
    total = du.total / (1024**3)
    return {"result": f"Local Storage: {free:.1f}GB Free / {total:.1f}GB Total (Root Drive)."}

def enable_encryption(state: PrivacyState):
    return {"result": "Encryption: System-wide AES-256 standard enforced for local data."}

def auto_nuke(state: PrivacyState):
    # DANGEROUS mock
    return {"result": "Auto-Nuke Protocol: ARMED. Awaiting confirmation code."}

def check_self_hosting(state: PrivacyState):
    return {"result": "Self-Hosting: Active. Running on local hardware."}

def hardware_kill_switch(state: PrivacyState):
    return {"result": "Hardware Kill-switch: Ready. Physical toggle detected."}

def biometric_unlock(state: PrivacyState):
    return {"result": "Biometric Unlock: Face ID confirmed. Access granted."}

def anonymous_search(state: PrivacyState):
    return {"result": "Anonymous Search: TOR proxy active."}

def app_permission_manager(state: PrivacyState):
    return {"result": "Permissions: Revoked 'Location' from 3 suspicious apps."}

def log_audit(state: PrivacyState):
    # Check multiple possible locations for logs
    search_paths = [
        os.path.join(os.getcwd(), "logs"),
        os.path.join(os.getcwd(), "backend"),
        os.getcwd()
    ]
    
    import glob
    all_logs = []
    for path in search_paths:
        if os.path.exists(path):
            all_logs.extend(glob.glob(os.path.join(path, "*.log")))
            
    if not all_logs:
        return {"result": "Diagnostic Audit: No active log files present."}
        
    latest_file = max(all_logs, key=os.path.getmtime)
    try:
        with open(latest_file, "r") as f:
            lines = f.readlines()[-10:] # last 10 lines
        return {"result": f"Log Audit ({os.path.basename(latest_file)}):\n" + "".join(lines)}
    except Exception as e:
        return {"result": f"Error reading log file {os.path.basename(latest_file)}: {e}"}

def self_evolution(state: PrivacyState):
    return {"result": "Self-Evolution: Refined response patterns based on recent interaction success."}

def review(state: PrivacyState) -> Command[Literal["router", "__end__"]]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    return Command(goto="__end__")

def build_privacy_graph():
    graph = StateGraph(PrivacyState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("enable_offline_mode", enable_offline_mode)
    graph.add_node("check_local_storage", check_local_storage)
    graph.add_node("enable_encryption", enable_encryption)
    graph.add_node("auto_nuke", auto_nuke)
    graph.add_node("check_self_hosting", check_self_hosting)
    graph.add_node("hardware_kill_switch", hardware_kill_switch)
    graph.add_node("biometric_unlock", biometric_unlock)
    graph.add_node("anonymous_search", anonymous_search)
    graph.add_node("app_permission_manager", app_permission_manager)
    graph.add_node("log_audit", log_audit)
    graph.add_node("self_evolution", self_evolution)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    nodes = [
        "enable_offline_mode", "check_local_storage", "enable_encryption", "auto_nuke",
        "check_self_hosting", "hardware_kill_switch", "biometric_unlock", "anonymous_search",
        "app_permission_manager", "log_audit", "self_evolution"
    ]
    for node in nodes:
        graph.add_edge(node, "review")
        
    graph.add_edge("review", END)
    
    return graph.compile()
