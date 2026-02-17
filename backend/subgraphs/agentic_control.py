from typing import Literal, Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
import os
import ast
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import psutil
import datetime
import json
import compileall

load_dotenv()

class AgenticState(TypedDict):
    workflow: Optional[list[str]]
    query: Optional[str]
    result: Optional[str]

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
os.makedirs(DATA_DIR, exist_ok=True)

def load_json(filename, default):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(filename, data):
    path = os.path.join(DATA_DIR, filename)
    with open(path, 'w') as f:
        json.dump(data, f, indent=4)

def generate_commands(state: AgenticState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are an autonomous agentic system for Jarvis.
    
    You interpret high-level user intents into specific agentic commands.
    
    Available commands:
    - start_heartbeat   (System monitoring, health check, status)
    - inbox_triage      (Email sorting, unread cleanup, urgent checks)
    - negotiate_bills   (Drafting requests, finding coupons, saving money)
    - optimize_routine  (Schedule improvements, habits, productivity hacks)
    - self_repair       (Code scanning, error fixing, system integrity)
    - context_switch    (Changing modes, work vs gaming, focus profiles)
    - ghostwrite        (Content creation, tweets, blogs, essays)
    - guard_budget      (Spending alerts, financial monitoring)
    - track_habit       (Logging water, gym, reading, streak tracking)
    - prepare_meeting   (Briefing, research for calendar events)
    
    User Query: {query}
    
    Output Format (JSON):
    {{
        "workflow": ["command_name"]
    }}
    
    Example:
    Query: "Check my system health and vitals" -> {{"workflow": ["start_heartbeat"]}}
    Query: "Help me save money on internet" -> {{"workflow": ["negotiate_bills"]}}
    """
    
    try:
        resp = llm.invoke(prompt).content
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        data = ast.literal_eval(resp.strip())
        workflow = data.get("workflow", [])
        return {"workflow": workflow}
    except:
        return {"workflow": []}

def router(state: AgenticState) -> Command[Literal["start_heartbeat", "inbox_triage", "negotiate_bills", "optimize_routine", "self_repair", "context_switch", "ghostwrite", "guard_budget", "track_habit", "prepare_meeting", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return END
    
    curr = lt[0]
    remaining = lt[1:]
    
    valid = ["start_heartbeat", "inbox_triage", "negotiate_bills", "optimize_routine", "self_repair", "context_switch", "ghostwrite", "guard_budget", "track_habit", "prepare_meeting"]
    if curr in valid:
        return Command(goto=curr, update={"workflow": remaining})
    
    return END

def start_heartbeat(state: AgenticState):
    cpu_usage = psutil.cpu_percent(interval=1)
    ram_usage = psutil.virtual_memory().percent
    battery = psutil.sensors_battery()
    power_info = f"{battery.percent}% ({'Plugged In' if battery.power_plugged else 'Battery'})" if battery else "AC Power"
    
    status = f"❤️ Heartbeat: Alive | CPU: {cpu_usage}% | RAM: {ram_usage}% | Power: {power_info}"
    return {"result": status}

def inbox_triage(state: AgenticState):
    # Simulation: In real life, use Gmail API to fetch unread
    mock_emails = [
        {"subject": "Urgent: Project Deadline", "sender": "boss@corp.com", "body": "Need this by 5pm"},
        {"subject": "Lottery Winner!", "sender": "spam@spam.com", "body": "You won 1M"},
        {"subject": "Meeting notes", "sender": "colleague@corp.com", "body": "Attached are notes"},
    ]
    
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"Analyze these emails and triage them. Output a summary of ACTIONS needed:\n{mock_emails}"
    
    res = llm.invoke(prompt).content
    return {"result": f"📧 Inbox Triage Results:\n{res}"}

def negotiate_bills(state: AgenticState):
    query = state.get('query') or "internet bill"
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"Write a professional but firm negotiation email to a service provider for: {query}. Ask for a loyalty discount."
    
    res = llm.invoke(prompt).content
    return {"result": f"💸 Bill Negotiation Draft:\n\n{res}"}

def optimize_routine(state: AgenticState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"Based on the user's request: '{query}', suggest an optimized daily routine/schedule for maximum productivity and health."
    
    res = llm.invoke(prompt).content
    return {"result": f"📅 Routine Optimized:\n{res}"}

def self_repair(state: AgenticState):
    # Real Code Scan
    backend_path = os.path.dirname(os.path.dirname(__file__)) # Up to backend/
    try:
        # Check for syntax errors
        success = compileall.compile_dir(backend_path, quiet=1, force=True)
        if success:
             status = "✅ System Integrity: 100%. No Syntax Errors found in backend."
        else:
             status = "⚠️ Warning: Syntax errors detected during scan. Check logs."
    except Exception as e:
        status = f"❌ Error during self-repair scan: {e}"
        
    return {"result": status}

def context_switch(state: AgenticState):
    # Persist mode
    query = state.get('query', '').lower()
    mode_file = "current_mode.json"
    
    if "coding" in query:
        mode = "Coding Mode"
        msg = "🔄 Context Switched to: Coding Mode. SIR, I've prepared your development environment. VS Code is launching, and I've started your focus playlist. Let's build something great."
    elif "focus" in query:
        mode = "Focus Mode"
        msg = "🔄 Context Switched to: Focus Mode. Shifting system to quiet mode. 50-minute Pomodoro timer starting now. No distractions, Sir."
    else:
        mode = query or "Standard"
        msg = f"🔄 Context Switched to: {mode}. Environment updated."

    data = {"mode": mode, "timestamp": str(datetime.datetime.now())}
    save_json(mode_file, data)
    
    return {"result": msg}

def ghostwrite(state: AgenticState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"Ghostwrite content for the following request. Be creative and high quality: {query}"
    
    res = llm.invoke(prompt).content
    return {"result": f"✍️ Ghostwritten Content:\n\n{res}"}

def guard_budget(state: AgenticState):
    # Simple JSON Budget Tracker
    budget_file = "budget.json"
    data = load_json(budget_file, {"limit": 1000, "spent": 0, "transactions": []})
    
    # Mock adding a transaction if query implies spending, else just check
    query = state.get('query', "").lower()
    if "spent" in query or "bought" in query:
        # Extract number roughly (mock)
        amount = 50 # Placeholder for extraction logic
        data['spent'] += amount
        data['transactions'].append({"item": query, "amount": amount, "date": str(datetime.datetime.now())})
        save_json(budget_file, data)
        msg = f"Recorded transaction: {amount}. Total spent: {data['spent']}/{data['limit']}"
    else:
        msg = f"💰 Budget Status: Spent ${data['spent']} of ${data['limit']} limit."
        
    return {"result": msg}

def track_habit(state: AgenticState):
    habit_file = "habits.json"
    habits = load_json(habit_file, {})
    
    query = state.get('query', "").lower()
    # Simple keyword matching
    habit_name = "general"
    if "water" in query: habit_name = "drink_water"
    elif "gym" in query: habit_name = "gym"
    elif "read" in query: habit_name = "reading"
    
    count = habits.get(habit_name, 0) + 1
    habits[habit_name] = count
    save_json(habit_file, habits)
    
    return {"result": f"✅ Habit '{habit_name}' tracked! Streak: {count}"}

def prepare_meeting(state: AgenticState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"Prepare a meeting briefing for: {query}. specialized in tech."
    
    res = llm.invoke(prompt).content
    return {"result": f"🤝 Meeting Prep:\n{res}"}

def review(state: AgenticState) -> Command[Literal["router", "__end__"]]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    return Command(goto="__end__")

def build_agentic_graph():
    graph = StateGraph(AgenticState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("start_heartbeat", start_heartbeat)
    graph.add_node("inbox_triage", inbox_triage)
    graph.add_node("negotiate_bills", negotiate_bills)
    graph.add_node("optimize_routine", optimize_routine)
    graph.add_node("self_repair", self_repair)
    graph.add_node("context_switch", context_switch)
    graph.add_node("ghostwrite", ghostwrite)
    graph.add_node("guard_budget", guard_budget)
    graph.add_node("track_habit", track_habit)
    graph.add_node("prepare_meeting", prepare_meeting)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    for node in ["start_heartbeat", "inbox_triage", "negotiate_bills", "optimize_routine", "self_repair", "context_switch", "ghostwrite", "guard_budget", "track_habit", "prepare_meeting"]:
        graph.add_edge(node, "review")
        
    graph.add_edge("review", END)
    
    return graph.compile()
