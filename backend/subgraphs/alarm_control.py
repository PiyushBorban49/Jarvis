
import os
import json
import time # For timestamping
from typing import TypedDict, Literal, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import ast

load_dotenv()

class AlarmState(TypedDict):
    workflow: Optional[list[Literal["set_alarm", "set_timer", "list_alarms", "delete_alarm"]]]
    query: Optional[str]
    time: Optional[str]
    duration: Optional[str] # for timers
    label: Optional[str]
    result: Optional[str]

def generate_alarm_commands(state: AlarmState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are an alarm and timer agent.
    
    Available commands:
    - set_alarm: Set an alarm for a specific time (e.g., "3:00 PM").
    - set_timer: Set a timer for a duration (e.g., "10 minutes").
    - list_alarms: Show all active alarms/timers.
    - delete_alarm: Remove an alarm or timer.
    
    User Query: {query}
    
    Output Format (JSON):
    {{
        "workflow": ["command1"],
        "time": "3:00 PM or None",
        "duration": "10 minutes or None",
        "label": "reminder label or None"
    }}
    """
    
    try:
        resp = llm.invoke(prompt).content
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        data = ast.literal_eval(resp)
        return {
            "workflow": data.get("workflow", []),
            "time": data.get("time"),
            "duration": data.get("duration"),
            "label": data.get("label")
        }
    except:
        return {"workflow": []}

def router(state: AlarmState) -> Command[Literal["set_alarm", "set_timer", "list_alarms", "delete_alarm", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return Command(goto="__end__")
    
    curr = lt[0]
    remaining = lt[1:]
    
    if curr in ["set_alarm", "set_timer", "list_alarms", "delete_alarm"]:
        return Command(goto=curr, update={"workflow": remaining})
    
    return Command(goto="__end__")

def get_alarm_file():
    data_dir = os.path.join(os.getcwd(), "data")
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "alarms.json")

def set_alarm(state: AlarmState):
    alarm_time = state.get("time")
    label = state.get("label") or "Alarm"
    
    # Open Windows Clock app
    os.system("start ms-clock:alarm")
    
    # Persist
    file = get_alarm_file()
    alarms = []
    if os.path.exists(file):
        try:
            with open(file, "r") as f:
                alarms = json.load(f)
        except: pass
        
    alarms.append({
        "type": "alarm",
        "time": alarm_time,
        "label": label,
        "created_at": time.time()
    })
    
    with open(file, "w") as f:
        json.dump(alarms, f, indent=4)
        
    return {"result": f"Opening Windows Alarm app. Record saved locally: {label} at {alarm_time}."}

def set_timer(state: AlarmState):
    duration = state.get("duration")
    label = state.get("label") or "Timer"
    
    os.system("start ms-clock:timer")
    
    file = get_alarm_file()
    alarms = []
    if os.path.exists(file):
        try:
            with open(file, "r") as f:
                alarms = json.load(f)
        except: pass
        
    alarms.append({
        "type": "timer",
        "duration": duration,
        "label": label,
        "created_at": time.time()
    })
    
    with open(file, "w") as f:
        json.dump(alarms, f, indent=4)
        
    return {"result": f"Opening Windows Timer app. Record saved locally: {label} for {duration}."}

def list_alarms(state: AlarmState):
    file = get_alarm_file()
    if not os.path.exists(file):
        return {"result": "No active alarms or timers."}
        
    try:
        with open(file, "r") as f:
            alarms = json.load(f)
    except:
        return {"result": "Error reading alarms file."}
        
    if not alarms:
        return {"result": "No active alarms or timers."}
        
    res = "Active Alarms/Timers:\n"
    for i, a in enumerate(alarms):
        if a['type'] == 'alarm':
            res += f"{i+1}. [Alarm] {a['time']} - {a['label']}\n"
        else:
            res += f"{i+1}. [Timer] {a['duration']} - {a['label']}\n"
            
    return {"result": res}

def delete_alarm(state: AlarmState):
    query = state.get("query", "").lower()
    file = get_alarm_file()
    if not os.path.exists(file):
        return {"result": "No alarms to delete."}
        
    try:
        with open(file, "r") as f:
            alarms = json.load(f)
    except:
        return {"result": "Error reading alarms file."}

    if "all" in query:
        os.remove(file)
        return {"result": "All alarms and timers cleared locally."}
    
    # Try to find by label or index
    new_alarms = []
    found = False
    
    # Very simple match: if query contains a label
    for a in alarms:
        label = a.get("label", "").lower()
        if label and label in query:
            found = True
            continue # skip this one
        new_alarms.append(a)
        
    if found:
        with open(file, "w") as f:
            json.dump(new_alarms, f, indent=4)
        return {"result": "Successfully removed matching alarm(s) from local records."}

    return {"result": "Could not identify which alarm to delete from query. Try specifying the label."}

def review(state: AlarmState) -> Command[Literal["router", "__end__"]]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    return Command(goto="__end__")

def build_alarm_graph():
    graph = StateGraph(AlarmState)
    
    graph.add_node("generate_alarm_commands", generate_alarm_commands)
    graph.add_node("router", router)
    graph.add_node("set_alarm", set_alarm)
    graph.add_node("set_timer", set_timer)
    graph.add_node("list_alarms", list_alarms)
    graph.add_node("delete_alarm", delete_alarm)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_alarm_commands")
    graph.add_edge("generate_alarm_commands", "router")
    
    for node in ["set_alarm", "set_timer", "list_alarms", "delete_alarm"]:
        graph.add_edge(node, "review")
        
    graph.add_edge("review", END)
    
    return graph.compile()
