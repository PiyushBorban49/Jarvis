
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import Literal, Optional, TypedDict
import os
import subprocess
import psutil
import pygetwindow as gw
import pyautogui
import time
from dotenv import load_dotenv
import ast

load_dotenv()

class appControl(TypedDict):
    workflow: Optional[list[str]]
    appName: Optional[str]
    query: Optional[str]
    content: Optional[str]
    status: Optional[str]
    vol_level: Optional[int]
    steps_data: Optional[list[dict]] # New: per-step parameters


def generate_commands(state: appControl):
    query = state['query']
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are an automation agent controlling applications on Windows.
    Your task is to convert the user's query into a sequence of commands and extract parameters for EACH step.
    
    Available commands:
    - open_app: Open a specific application.
    - close_app: Close a specific application.
    - restart_app: Close and then open an application.
    - focus_app: Bring an application window to the front.
    - type_in_app: Type text into the currently focused application.
    - app_screenshot: Take a screenshot of the current screen.
    - system_health: Check CPU/Memory usage.
    - volume_control: Set or adjust system volume.
    - disk_alert: Check disk space.
    - clean_downloads: Clean up old files in Downloads.
    - screen_recording: Record screen (mock/setup).
    - kill_task: Force kill a process.
    
    User Query: {query}
    
    Output Format (Valid JSON ONLY):
    {{
        "workflow": ["command1", "command2"],
        "steps_data": [
            {{"appName": "notepad"}},
            {{"content": "Hello World"}}
        ]
    }}
    
    IMPORTANT: 
    1. If the query asks for multiple apps or steps, be precise in 'steps_data'.
    2. 'appName' should be the common name (e.g., 'notepad', 'chrome', 'calc').
    """
    
    try:
        response = llm.invoke(prompt)
        content_resp = response.content.strip()
        
        if "```" in content_resp:
            content_resp = content_resp.split("```")[1]
            if content_resp.startswith("json"):
                content_resp = content_resp[4:]
            elif content_resp.startswith("python"):
                content_resp = content_resp[6:]
        
        # Use json.loads to handle JSON correctly
        import json
        data = json.loads(content_resp.strip())
        
        workflow = data.get("workflow", [])
        steps_data = data.get("steps_data", [])
        
        # Fallback for old queries if steps_data is flat
        if not steps_data and workflow:
             steps_data = [data] * len(workflow)

        return {"workflow": workflow, "steps_data": steps_data}
    except Exception as e:
        print(f"Failed to parse workflow: {e}")
        return {"workflow": []}


def router(state: appControl) -> Command[Literal["open_app", "close_app", "restart_app", "focus_app", "type_in_app", "app_screenshot", "system_health", "volume_control", "disk_alert", "clean_downloads", "screen_recording", "kill_task", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt: 
        return Command(goto="__end__")
        
    curr_task = lt[0]
    remaining = lt[1:]
    
    # Update step data
    steps_data = state.get("steps_data", [])
    updates = {"workflow": remaining}
    
    if steps_data:
        curr_params = steps_data[0]
        remaining_params = steps_data[1:]
        updates["steps_data"] = remaining_params
        updates.update(curr_params) # Inject current step params into state

    return Command(goto=curr_task, update=updates)


def get_running_apps():
    lt = []
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            lt.append(proc.info['name'].lower())
        except:
            pass
    return lt


def system_health(state: appControl):
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory().percent
    try:
        battery = psutil.sensors_battery().percent
    except:
        battery = "N/A"
    
    res = f"System Health: CPU {cpu}%, Memory {mem}%, Battery {battery}%"
    print(res)
    return {"status": res}

def volume_control(state: appControl):
    # Uses pycaw or similar, but for now using simple sending keys or placeholder
    # For actual volume control on windows, pycaw is best. here we simulate or use keys
    vol = state.get('vol_level')
    if vol is not None:
        # Placeholder for specific level
        print(f"Setting volume to {vol}% (Mock)")
    else:
        # Toggle mute or default
        pyautogui.press('volumemute')
    return state

def disk_alert(state: appControl):
    du = psutil.disk_usage('/')
    free_gb = du.free / (1024**3)
    percent = du.percent
    res = f"Disk Usage: {percent}% used. Free space: {free_gb:.2f} GB"
    print(res)
    if free_gb < 10:
        res += " WARNING: Low Disk Space!"
    return {"status": res}

def clean_downloads(state: appControl):
    dl_path = os.path.join(os.path.expanduser("~"), "Downloads")
    now = time.time()
    deleted = 0
    try:
        for f in os.listdir(dl_path):
            f_path = os.path.join(dl_path, f)
            if os.path.isfile(f_path):
                if os.stat(f_path).st_mtime < now - 7 * 86400: # 7 days
                    os.remove(f_path)
                    deleted += 1
        res = f"Cleaned {deleted} old files from Downloads."
    except Exception as e:
        res = f"Error cleaning downloads: {e}"
    print(res)
    return {"status": res}

def screen_recording(state: appControl):
    # pyscreenrec or ffmpeg required. Mocking for now.
    duration = 10 
    print(f"Recording screen for {duration} seconds... (Simulated)")
    time.sleep(2)
    return {"status": "Screen recording saved."}

def kill_task(state: appControl):
    app = state.get('appName')
    if app:
        try:
             os.system(f"taskkill /f /im {app}.exe")
             res = f"Killed task {app}"
        except Exception as e:
             res = f"Error killing task: {e}"
    return {"status": res}



def open_app(state: appControl):
    app = state.get('appName')
    if app:
        # Common mapping
        mapping = {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "calc": "calc.exe",
            "edge": "msedge.exe",
            "chrome": "chrome.exe",
            "paint": "mspaint.exe"
        }
        exe = mapping.get(app.lower(), app)
        
        try:
            print(f"Attempting to launch: {exe}")
            subprocess.Popen(exe, shell=True)
            time.sleep(1) # Wait for launch
        except Exception as e:
            print(f"Fallback to win search for {app}: {e}")
            pyautogui.press('win')
            time.sleep(1)
            pyautogui.write(app)
            time.sleep(1)
            pyautogui.press('enter')
    return state


def close_app(state: appControl):
    app = state.get('appName')
    if app:
        try:
            os.system(f"taskkill /f /im {app}.exe")
        except Exception as e:
            print(f"Error closing app: {e}")
    return state


def restart_app(state: appControl):
    close_app(state)
    time.sleep(2)
    open_app(state)
    return state


def focus_app(state: appControl):
    app_name = state.get('appName')
    if app_name:
        try:
            wins = gw.getWindowsWithTitle(app_name)
            if wins:
                wins[0].activate()
            else:
                print(f"Window '{app_name}' not found.")
        except Exception as e:
            print(f"Error focusing app: {e}")
    return state


def type_in_app(state: appControl):
    content = state.get('content')
    if content:
        try:
            pyautogui.write(content, interval=0.05)
        except Exception as e:
            print(f"Error typing: {e}")
    return state


def app_screenshot(state: appControl):
    try:
        timestamp = int(time.time())
        filename = f"screenshot_{timestamp}.png"
        pyautogui.screenshot(filename)
        print(f"Screenshot saved as {filename}")
    except Exception as e:
        print(f"Error taking screenshot: {e}")
    return state


def review(state: appControl) -> Command[Literal['router', '__end__']]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    else:
        return Command(goto="__end__")


def build_app_graph():
    graph = StateGraph(appControl)

    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router",router)
    graph.add_node("open_app",open_app)
    graph.add_node("close_app",close_app)
    graph.add_node("restart_app",restart_app)
    graph.add_node("focus_app",focus_app)
    graph.add_node("type_in_app",type_in_app)
    graph.add_node("app_screenshot",app_screenshot)
    graph.add_node("system_health",system_health)
    graph.add_node("volume_control",volume_control)
    graph.add_node("disk_alert",disk_alert)
    graph.add_node("clean_downloads",clean_downloads)
    graph.add_node("screen_recording",screen_recording)
    graph.add_node("kill_task",kill_task)
    graph.add_node("review",review)

    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    graph.add_edge("open_app", "review")
    graph.add_edge("close_app", "review")
    graph.add_edge("restart_app", "review")
    graph.add_edge("focus_app", "review")
    graph.add_edge("type_in_app", "review")
    graph.add_edge("app_screenshot", "review")
    graph.add_edge("system_health", "review")
    graph.add_edge("volume_control", "review")
    graph.add_edge("disk_alert", "review")
    graph.add_edge("clean_downloads", "review")
    graph.add_edge("screen_recording", "review")
    graph.add_edge("kill_task", "review")
    
    graph.add_edge("review", END)

    return graph.compile()
