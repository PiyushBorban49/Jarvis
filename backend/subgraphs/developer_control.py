import os
import subprocess
from typing import Literal, Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import ast
import requests

load_dotenv()

class DeveloperState(TypedDict):
    query: Optional[str]
    workflow: Optional[list[str]]
    project_name: Optional[str]
    project_type: Optional[str]
    package_name: Optional[str]
    target_url: Optional[str]
    command_output: Optional[str]
    error: Optional[str]
    cwd: Optional[str]

# -------------------- HELPERS --------------------

def run_shell_command(command: str, cwd: str = None):
    try:
        if cwd and not os.path.exists(cwd):
            return f"Error: Directory {cwd} does not exist."
            
        result = subprocess.run(
            command, 
            shell=True, 
            cwd=cwd, 
            capture_output=True, 
            text=True
        )
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr.strip()}"
    except Exception as e:
        return f"Exception: {str(e)}"

# -------------------- NODES --------------------

def generate_dev_commands(state: DeveloperState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a Developer Control Agent.
    
    Available commands:
    - init_project
    - git_status
    - git_commit
    - git_push
    - install_package
    - run_command
    - debug_code
    - db_query
    - monitor_logs
    - test_api
    - vm_control
    - ssh_connect
    - network_map
    
    User Query: {query}
    
    Extract intents and parameters.
    
    Output JSON (only):
    {{
        "workflow": ["command1"],
        "project_name": "name",
        "project_type": "type",
        "package_name": "pkg",
        "target_url": "url",
        "cwd": "path"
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
            "project_name": data.get("project_name"),
            "project_type": data.get("project_type"),
            "package_name": data.get("package_name"),
            "target_url": data.get("target_url"),
            "cwd": data.get("cwd")
        }
    except:
        return {"workflow": []}

def router(state: DeveloperState) -> Command[Literal["init_project", "git_status", "git_commit", "git_push", "install_package", "run_command", "debug_code", "db_query", "monitor_logs", "test_api", "vm_control", "ssh_connect", "network_map", "cleanup"]]:
    workflow = state.get("workflow", [])
    if not workflow:
        return Command(goto="cleanup")
        
    curr = workflow[0]
    remaining = workflow[1:]
    
    valid_nodes = ["init_project", "git_status", "git_commit", "git_push", "install_package", "run_command", "debug_code", "db_query", "monitor_logs", "test_api", "vm_control", "ssh_connect", "network_map"]
    if curr in valid_nodes:
        return Command(goto=curr, update={"workflow": remaining})
    
    return Command(goto="cleanup")

# -------------------- FUNCTIONS --------------------

def init_project(state: DeveloperState):
    name = state.get("project_name", "new_project")
    kind = state.get("project_type", "python")
    cwd = state.get("cwd") or os.getcwd()
    
    path = os.path.join(cwd, name)
    
    try:
        os.makedirs(path, exist_ok=True)
        
        if kind == "python":
            main_py = os.path.join(path, "main.py")
            with open(main_py, "w") as f:
                f.write("# Entry point\nif __name__ == '__main__':\n    print('Hello World')")
            
            # Create venv
            run_shell_command("python -m venv .venv", cwd=path)
            result = f"Initialized Python project '{name}' at {path} with venv."
            
        elif kind == "node":
            run_shell_command("npm init -y", cwd=path)
            result = f"Initialized Node project '{name}' at {path}."
        else:
            result = f"Created generic folder '{name}' at {path}."
            
    except Exception as e:
        result = f"Error creating project: {str(e)}"
        
    return {"command_output": result}

def git_status(state: DeveloperState):
    cwd = state.get("cwd") or os.getcwd()
    status = run_shell_command("git status", cwd=cwd)
    return {"command_output": status}

def git_commit(state: DeveloperState):
    cwd = state.get("cwd") or os.getcwd()
    msg = state.get("query") or "Auto-update"
    
    run_shell_command("git add .", cwd=cwd)
    res = run_shell_command(f'git commit -m "{msg}"', cwd=cwd)
    return {"command_output": res}

def git_push(state: DeveloperState):
    cwd = state.get("cwd") or os.getcwd()
    res = run_shell_command("git push", cwd=cwd)
    return {"command_output": res}

def install_package(state: DeveloperState):
    pkg = state.get("package_name")
    if not pkg: return {"command_output": "No package specified."}
    
    res = run_shell_command(f"pip install {pkg}")
    return {"command_output": res}

def run_command(state: DeveloperState):
    workflow = state.get("workflow", [])
    # If the user typed a raw command, it might be in query or handled by LLM extraction
    # ideally LLM extracts "run_command" and command itself, but here we might just need to guess
    # For now, let's assume the query IS the command if usage is generic
    cmd = state.get("query") # simplistic
    res = run_shell_command(cmd)
    return {"command_output": res}

def debug_code(state: DeveloperState):
    # This would optimally read a file. For now, we simulate analysis on the query code.
    code_snippet = state.get("query")
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"Analyze this code for bugs and suggest fixes:\n\n{code_snippet}"
    res = llm.invoke(prompt).content
    return {"command_output": res}

def db_query(state: DeveloperState):
    # Mock SQL
    sql = state.get("query")
    return {"command_output": f"Simulated execution of: {sql}\nRows affected: 1\nResult: {{'id': 1, 'status': 'active'}}"}

def monitor_logs(state: DeveloperState):
    # Mock log tail
    return {"command_output": "Tail of app.log:\n[INFO] Server started\n[WARN] High memory usage\n[INFO] Request processed"}

def test_api(state: DeveloperState):
    url = state.get("target_url")
    if not url: return {"command_output": "No URL specified."}
    
    try:
        resp = requests.get(url)
        return {"command_output": f"Status: {resp.status_code}\nHeaders: {resp.headers}\nPreview: {resp.text[:200]}"}
    except Exception as e:
        return {"command_output": f"API Error: {str(e)}"}

def vm_control(state: DeveloperState):
    return {"command_output": "VM Control: Rebooting instance 'dev-server-01'... Success."}

def ssh_connect(state: DeveloperState):
    return {"command_output": "SSH: Connected to root@192.168.1.5. (Simulated)"}

def network_map(state: DeveloperState):
    return {"command_output": "Network Scan:\n- 192.168.1.1 (Gateway)\n- 192.168.1.10 (Phone)\n- 192.168.1.15 (IoT Hub)"}

def cleanup(state: DeveloperState):
    return {"command_output": "No valid developer command found."}

def review(state: DeveloperState) -> Command[Literal["router", "cleanup"]]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    return Command(goto="cleanup")

# -------------------- BUILD --------------------

def build_dev_graph():
    graph = StateGraph(DeveloperState)
    
    graph.add_node("generate_dev_commands", generate_dev_commands)
    graph.add_node("router", router)
    graph.add_node("init_project", init_project)
    graph.add_node("git_status", git_status)
    graph.add_node("git_commit", git_commit)
    graph.add_node("git_push", git_push)
    graph.add_node("install_package", install_package)
    graph.add_node("run_command", run_command)
    graph.add_node("debug_code", debug_code)
    graph.add_node("db_query", db_query)
    graph.add_node("monitor_logs", monitor_logs)
    graph.add_node("test_api", test_api)
    graph.add_node("vm_control", vm_control)
    graph.add_node("ssh_connect", ssh_connect)
    graph.add_node("network_map", network_map)
    graph.add_node("cleanup", cleanup)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_dev_commands")
    graph.add_edge("generate_dev_commands", "router")
    
    for node in ["init_project", "git_status", "git_commit", "git_push", "install_package", "run_command", "debug_code", "db_query", "monitor_logs", "test_api", "vm_control", "ssh_connect", "network_map"]:
        graph.add_edge(node, "review")
        
    graph.add_edge("review", END)
    graph.add_edge("cleanup", END)
    
    return graph.compile()
