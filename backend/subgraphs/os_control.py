"""
OS Control Subgraph
Provides system-level control over Windows OS
- Registry operations
- Service management
- Process control
- Network configuration
"""

import os
import subprocess
import psutil
from typing import TypedDict, Literal, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langchain_groq import ChatGroq
from safety_guard import safety_guard

client = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))

class OSControlState(TypedDict):
    query: str
    workflow: list[str]
    result: Optional[str]

def generate_os_commands(state: OSControlState):
    """Use LLM to determine which OS operation to perform"""
    query = state["query"]
    
    messages = [
        {
            "role": "system",
            "content": """You are an OS control agent for Windows.
            
            Available commands:
            - list_processes → Show running processes
            - kill_process → Terminate a process (requires process name)
            - list_services → Show Windows services
            - start_service → Start a Windows service
            - stop_service → Stop a Windows service
            - get_network_info → Show network configuration
            - check_wifi_speed → Test Wi-Fi download speed
            - read_registry → Read Windows Registry key
            - write_registry → Write to Windows Registry
            - change_power_plan → Change Windows Power Plan (e.g., "high performance", "balanced", "power saver")
            
            User Query: {query}
            
            Output Format (JSON):
            {{
                "workflow": ["command1"],
                "target": "process_name or service_name or registry_key"
            }}
            
            IMPORTANT: 
            1. NO deletion or destructive operations
            2. Return a valid JSON object
            3. If unsure, use ["list_processes"]
            """
        }
    ]
    
    messages.append({"role": "user", "content": f"User Query: {query}"})
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages
        ).choices[0].message.content
        
        import json
        data = json.loads(response)
        workflow = data.get("workflow", ["list_processes"])
        target = data.get("target", "")
        
        return {"workflow": workflow, "result": f"Target: {target}"}
    except Exception as e:
        return {"workflow": ["list_processes"], "result": f"Error parsing command: {e}"}

def list_processes(state: OSControlState):
    """List all running processes"""
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append(f"{proc.info['name']} (PID: {proc.info['pid']}) - CPU: {proc.info['cpu_percent']}%")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        result = "\n".join(processes[:20])  # Limit to top 20
        return {"result": f"Running Processes:\n{result}"}
    except Exception as e:
        return {"result": f"Error listing processes: {e}"}

def kill_process(state: OSControlState):
    """Terminate a process (with safety check)"""
    query = state["query"]
    
    # Safety check
    is_safe, reason = safety_guard.is_safe_operation("kill_process", query)
    if not is_safe:
        return {"result": f"Blocked: {reason}"}
    
    # Extract process name from query
    process_name = query.split("kill")[-1].strip()
    
    try:
        for proc in psutil.process_iter(['name']):
            if process_name.lower() in proc.info['name'].lower():
                proc.terminate()
                return {"result": f"Terminated process: {proc.info['name']}"}
        
        return {"result": f"Process not found: {process_name}"}
    except Exception as e:
        return {"result": f"Error killing process: {e}"}

def list_services(state: OSControlState):
    """List Windows services"""
    try:
        result = subprocess.run(
            ["sc", "query", "state=", "all"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        services = result.stdout[:1000]  # Limit output
        return {"result": f"Windows Services:\n{services}"}
    except Exception as e:
        return {"result": f"Error listing services: {e}"}

def start_service(state: OSControlState):
    """Start a Windows service"""
    query = state["query"]
    service_name = query.split("start")[-1].strip()
    
    try:
        result = subprocess.run(
            ["sc", "start", service_name],
            capture_output=True,
            text=True,
            timeout=10
        )
        return {"result": f"Service start result:\n{result.stdout}"}
    except Exception as e:
        return {"result": f"Error starting service: {e}"}

def stop_service(state: OSControlState):
    """Stop a Windows service"""
    query = state["query"]
    service_name = query.split("stop")[-1].strip()
    
    try:
        result = subprocess.run(
            ["sc", "stop", service_name],
            capture_output=True,
            text=True,
            timeout=10
        )
        return {"result": f"Service stop result:\n{result.stdout}"}
    except Exception as e:
        return {"result": f"Error stopping service: {e}"}

def get_network_info(state: OSControlState):
    """Get network configuration"""
    try:
        result = subprocess.run(
            ["ipconfig", "/all"],
            capture_output=True,
            text=True,
            timeout=10
        )
        return {"result": f"Network Configuration:\n{result.stdout[:1500]}"}
    except Exception as e:
        return {"result": f"Error getting network info: {e}"}

def check_wifi_speed(state: OSControlState):
    """Test Wi-Fi download speed (simplified)"""
    try:
        import requests
        import time
        
        # Simple download test from a small file
        url = "http://speedtest.tele2.net/10MB.zip"
        start_time = time.time()
        response = requests.get(url, stream=True, timeout=10)
        total_size = 0
        
        # Limit test to 5 seconds
        for chunk in response.iter_content(chunk_size=1024*1024):
            total_size += len(chunk)
            if time.time() - start_time > 5:
                break
        
        duration = time.time() - start_time
        speed_mbps = (total_size * 8) / (duration * 1024 * 1024)
        
        return {"result": f"📡 Wi-Fi Speed Test: Approx. {speed_mbps:.2f} Mbps"}
    except Exception as e:
        return {"result": f"Error checking Wi-Fi speed: {e}"}

def change_power_plan(state: OSControlState):
    """Change Windows Power Plan"""
    query = state["query"].lower()
    
    try:
        # Get active power plans
        result = subprocess.run(["powercfg", "/list"], capture_output=True, text=True)
        plans_output = result.stdout
        
        target_guid = None
        if "high performance" in query:
            # Search for High Performance GUID
            for line in plans_output.splitlines():
                if "high performance" in line.lower():
                    target_guid = line.split(":")[1].split("(")[0].strip()
                    break
        elif "power saver" in query:
             for line in plans_output.splitlines():
                if "power saver" in line.lower():
                    target_guid = line.split(":")[1].split("(")[0].strip()
                    break
        elif "balanced" in query:
             for line in plans_output.splitlines():
                if "balanced" in line.lower():
                    target_guid = line.split(":")[1].split("(")[0].strip()
                    break
                    
        if target_guid:
            subprocess.run(["powercfg", "/setactive", target_guid])
            return {"result": f"⚡ Power Plan switched to: {query}"}
        else:
            return {"result": f"Could not find matching power plan for: {query}"}
            
    except Exception as e:
        return {"result": f"Error changing power plan: {e}"}

def read_registry(state: OSControlState):
    """Read Windows Registry key"""
    query = state["query"]
    
    try:
        # Extract registry path from query
        # Example: "read registry HKEY_CURRENT_USER\\Software\\Microsoft"
        parts = query.split("registry")[-1].strip().split("\\")
        
        result = subprocess.run(
            ["reg", "query", query.split("registry")[-1].strip()],
            capture_output=True,
            text=True,
            timeout=10
        )
        return {"result": f"Registry Value:\n{result.stdout[:1000]}"}
    except Exception as e:
        return {"result": f"Error reading registry: {e}"}

def router(state: OSControlState) -> Command[
    Literal[
        "list_processes", "kill_process", "list_services",
        "start_service", "stop_service", "get_network_info",
        "check_wifi_speed", "change_power_plan",
        "read_registry", "__end__"
    ]
]:
    workflow = state.get("workflow", [])
    if not workflow:
        return Command(goto=END)
    
    command = workflow[0]
    return Command(goto=command)

def review(state: OSControlState) -> Command[Literal["__end__"]]:
    return Command(goto=END)

def build_os_control_graph():
    graph = StateGraph(OSControlState)
    
    graph.add_node("generate_os_commands", generate_os_commands)
    graph.add_node("router", router)
    graph.add_node("list_processes", list_processes)
    graph.add_node("kill_process", kill_process)
    graph.add_node("list_services", list_services)
    graph.add_node("start_service", start_service)
    graph.add_node("stop_service", stop_service)
    graph.add_node("get_network_info", get_network_info)
    graph.add_node("check_wifi_speed", check_wifi_speed)
    graph.add_node("change_power_plan", change_power_plan)
    graph.add_node("read_registry", read_registry)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_os_commands")
    graph.add_edge("generate_os_commands", "router")
    graph.add_edge("list_processes", "review")
    graph.add_edge("kill_process", "review")
    graph.add_edge("list_services", "review")
    graph.add_edge("start_service", "review")
    graph.add_edge("stop_service", "review")
    graph.add_edge("get_network_info", "review")
    graph.add_edge("check_wifi_speed", "review")
    graph.add_edge("change_power_plan", "review")
    graph.add_edge("read_registry", "review")
    graph.add_edge("review", END)
    
    return graph.compile()
