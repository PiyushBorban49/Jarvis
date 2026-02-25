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
    folder_structure: Optional[list[str]]
    mission_text: Optional[str]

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
    print("--- Generating Dev Commands ---")
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a Developer Control Agent. Your task is to plan a sequence of commands to satisfy the user's request.
    
    Available Commands:
    - init_project: For "initialize", "create project", "setup new project", "build me a...", "develop...".
    - git_status: For "git status", "check repo status".
    - git_branch: For "new branch", "checkout branch", "create branch".
    - git_commit: For "git commit", "save changes to git", "commit files".
    - git_push: For "git push", "upload to github".
    - install_package: For "pip install", "npm install", "add dependency".
    - run_tests: For "run tests", "execute tests", "pytest", "jest".
    - code_review: For "review code", "analyze code", "check code quality".
    - run_command: For any other shell/terminal commands.
    - launch_antigravity: Opens the project in Antigravity AI coding agent with a mission.
    
    CRITICAL RULES:
    1. When user asks to "build", "create", "develop", or "make" a project/app/tool, ALWAYS use:
       workflow: ["init_project", "launch_antigravity"]
    2. The mission_text MUST contain a detailed, comprehensive description of what to build.
       Include features, tech stack preferences, UI requirements, and all details the user mentioned.
       This mission_text will be written to a mission.md file that the Antigravity agent reads.
    3. project_name should be a clean folder-safe name (lowercase, hyphens ok, no spaces).
    4. project_type should be "python", "node", or "react" depending on context.
    
    Few-Shot Examples:
    1. Query: "Build me a todo app in React"
       Output: {{"workflow": ["init_project", "launch_antigravity"], "project_name": "todo-app", "project_type": "react", "mission_text": "Build a modern Todo App using React with the following features:\n- Add, edit, delete, and mark tasks as complete\n- Filter by all/active/completed\n- Clean, modern UI with smooth animations\n- Local storage persistence\n- Responsive design"}}
    2. Query: "Create a python CLI tool for file organization"
       Output: {{"workflow": ["init_project", "launch_antigravity"], "project_name": "file-organizer", "project_type": "python", "mission_text": "Build a Python CLI tool for organizing files in directories:\n- Scan a directory and sort files by extension into categorized folders\n- Support custom rules via config file\n- Provide dry-run mode\n- Display progress and summary after organizing"}}
    3. Query: "Check git status"
       Output: {{"workflow": ["git_status"]}}
    
    User Query: {query}
    
    Output JSON (only):
    {{
        "workflow": ["command1", "command2"],
        "project_name": "name",
        "project_type": "python|node|react",
        "branch": "branch-name",
        "cwd": "path",
        "mission_text": "detailed requirements for what to build"
    }}
    """
    
    try:
        from groq import Groq
        g_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        try:
            response = g_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
                response_format={"type": "json_object"}
            )
        except Exception as groq_err:
            if "rate_limit" in str(groq_err).lower() or "limit reached" in str(groq_err).lower():
                print("Rate limit hit in dev, falling back to llama-3.1-8b-instant")
                response = g_client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    model="llama-3.1-8b-instant",
                    response_format={"type": "json_object"}
                )
            else:
                raise groq_err
                
        content_resp = response.choices[0].message.content.strip()
        print(f"DEBUG: Raw Dev LLM Response: {content_resp}")
        # Try JSON first for better compatibility
        import json
        try:
            data = json.loads(content_resp)
        except:
            # Fallback for literal eval if it's not strictly JSON
            data = ast.literal_eval(content_resp)
            
        if not isinstance(data, dict):
             # Try to find a dict in the response if it returned text + json
             if "{" in content_resp and "}" in content_resp:
                 content_resp = content_resp[content_resp.find("{"):content_resp.rfind("}")+1]
                 data = json.loads(content_resp)
             else:
                 return {"workflow": []}

        # Ensure workflow items match valid_nodes
        valid_nodes = ["init_project", "git_status", "git_branch", "git_commit", "git_push", "install_package", "run_command", "run_tests", "code_review", "debug_code", "db_query", "monitor_logs", "test_api", "vm_control", "ssh_connect", "network_map", "launch_antigravity"]
        workflow_cleaned = []
        workflow = data.get("workflow", [])
        for item in workflow:
            # Map "git branch ..." to "git_branch"
            item_clean = item.split(" ")[0].lower().replace("-", "_")
            if "git" in item_clean and "_" not in item_clean:
                 # Try to match git_status, git_branch etc
                 for v in valid_nodes:
                     if v.startswith(item_clean):
                         item_clean = v
                         break
            if item_clean in valid_nodes:
                workflow_cleaned.append(item_clean)
            elif "git" in item.lower():
                # Specific check for git variants
                if "branch" in item.lower(): workflow_cleaned.append("git_branch")
                elif "commit" in item.lower(): workflow_cleaned.append("git_commit")
                elif "status" in item.lower(): workflow_cleaned.append("git_status")
            elif "antigravity" in item.lower():
                workflow_cleaned.append("launch_antigravity")
        
        # Handle Windows paths in cwd if LLM returns Linux style
        cwd = data.get("cwd")
        if cwd and "/" in cwd and ":" not in cwd:
             # If it looks like /home/user/Project, and we are on Windows
             if os.name == 'nt':
                 # Maybe it's a relative path in the current project or Desktop
                 if "Desktop" in cwd:
                     from pathlib import Path
                     cwd = str(Path.home() / "Desktop" / data.get("project_name", ""))
                 else:
                     cwd = data.get("project_name") # Just use project name in current dir
        
        print(f"Dev Workflow Extracted: {workflow_cleaned}")
        return {
            "workflow": workflow_cleaned,
            "project_name": data.get("project_name"),
            "project_type": data.get("project_type"),
            "package_name": data.get("package_name"),
            "target_url": data.get("target_url"),
            "cwd": cwd,
            "folder_structure": data.get("folder_structure", []),
            "branch": data.get("branch"),
            "mission_text": data.get("mission_text")
        }
    except Exception as e:
        print(f"Dev command generation crash: {e}")
        return {"workflow": []}

def router(state: DeveloperState) -> Command[Literal["init_project", "git_status", "git_commit", "git_push", "install_package", "run_command", "debug_code", "db_query", "monitor_logs", "test_api", "vm_control", "ssh_connect", "network_map", "launch_antigravity", "cleanup"]]:
    workflow = state.get("workflow", [])
    if not workflow:
        return Command(goto="cleanup")
        
    curr = workflow[0]
    remaining = workflow[1:]
    
    valid_nodes = ["init_project", "git_status", "git_branch", "git_commit", "git_push", "install_package", "run_command", "debug_code", "db_query", "monitor_logs", "test_api", "vm_control", "ssh_connect", "network_map", "launch_antigravity"]
    if curr in valid_nodes:
        return Command(goto=curr, update={"workflow": remaining})
    
    return Command(goto="cleanup")

# -------------------- FUNCTIONS --------------------

def init_project(state: DeveloperState):
    print(f"--- Entering Init Project: {state.get('project_name')} ({state.get('project_type')}) ---")
    name = state.get("project_name", "new_project")
    kind = state.get("project_type", "python").lower()
    mission = state.get("mission_text", "")
    folder_structure = state.get("folder_structure", [])
    
    from pathlib import Path
    home = Path.home()
    
    # Always create projects on Desktop
    desktop = str(home / "Desktop")
    path = os.path.join(desktop, name)
    
    try:
        if kind == "react":
            # If the directory exists and has files (e.g. from file_function), clear it so Vite doesn't prompt for overwrite
            import shutil
            if os.path.exists(path) and os.listdir(path):
                print(f"Clearing existing directory {path} to avoid Vite overwrite prompts.")
                try:
                    shutil.rmtree(path)
                except Exception:
                    pass
            print(f"Running React Init (Vite) at {path}...")
            res = run_shell_command(f"npx -y create-vite@latest {name} --template react", cwd=desktop)
            print(f"React Init Output: {res}")
            result = f"Initialized React project '{name}' at {path} using Vite."
            os.makedirs(path, exist_ok=True)
        elif kind == "node":
            os.makedirs(path, exist_ok=True)
            run_shell_command("npm init -y", cwd=path)
            result = f"Initialized Node project '{name}' at {path}."
        elif kind == "python":
            os.makedirs(path, exist_ok=True)
            main_py = os.path.join(path, "main.py")
            with open(main_py, "w") as f:
                f.write("# Entry point\nif __name__ == '__main__':\n    print('Hello World')")
            run_shell_command("python -m venv .venv", cwd=path)
            result = f"Initialized Python project '{name}' at {path}."
        else:
            os.makedirs(path, exist_ok=True)
            result = f"Created generic folder '{name}' at {path}."

        run_shell_command("git init", cwd=path)
        
        # ── Write mission.md with the full project requirements ──────
        if mission:
            mission_path = os.path.join(path, "mission.md")
            with open(mission_path, "w", encoding="utf-8") as f:
                f.write(f"# Project Mission: {name}\n\n")
                f.write(f"## Requirements\n\n{mission}\n\n")
                f.write(f"## Project Type\n\n{kind}\n\n")
                f.write(f"## Instructions\n\n")
                f.write(f"Implement all the requirements listed above.\n")
                f.write(f"Follow best practices for {kind} development.\n")
                f.write(f"Create a clean, well-structured codebase.\n")
            print(f"Created mission.md at {mission_path}")

        # Create additional folders
        if folder_structure:
            for folder in folder_structure:
                folder_path = os.path.join(path, folder)
                os.makedirs(folder_path, exist_ok=True)
            result += f" Created structure: {', '.join(folder_structure)}"
        
        # Store the resolved cwd so launch_antigravity knows where to open
        return {"command_output": result, "cwd": path}
            
    except Exception as e:
        result = f"Error creating project: {str(e)}"
        
    return {"command_output": result, "cwd": path}

def git_status(state: DeveloperState):
    cwd = state.get("cwd") or os.getcwd()
    status = run_shell_command("git status", cwd=cwd)
    return {"command_output": status}

def git_branch(state: DeveloperState):
    cwd = state.get("cwd") or os.getcwd()
    branch = state.get("branch") or "feature-branch"
    # Check if branch exists
    check = run_shell_command(f"git branch --list {branch}", cwd=cwd)
    if branch in check:
        res = run_shell_command(f"git checkout {branch}", cwd=cwd)
    else:
        res = run_shell_command(f"git checkout -b {branch}", cwd=cwd)
    return {"command_output": res}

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
    cmd = state.get("query")
    res = run_shell_command(cmd)
    return {"command_output": res}

def run_tests(state: DeveloperState):
    """Execute tests based on project type"""
    cwd = state.get("cwd") or os.getcwd()
    
    # Detect project type
    if os.path.exists(os.path.join(cwd, "pytest.ini")) or os.path.exists(os.path.join(cwd, "setup.py")):
        # Python project
        res = run_shell_command("pytest -v", cwd=cwd)
        project_type = "Python (pytest)"
    elif os.path.exists(os.path.join(cwd, "package.json")):
        # Node project
        res = run_shell_command("npm test", cwd=cwd)
        project_type = "Node.js (npm test)"
    else:
        # Try pytest as default
        res = run_shell_command("pytest -v", cwd=cwd)
        project_type = "Unknown (trying pytest)"
    
    return {"command_output": f"Running tests for {project_type}:\n{res}"}

def code_review(state: DeveloperState):
    """Use LLM to review code quality"""
    cwd = state.get("cwd") or os.getcwd()
    query = state.get("query", "")
    
    # Extract file path from query or use current directory
    import re
    file_match = re.search(r'[\w/\\.-]+\.(py|js|ts|jsx|tsx|java|cpp|c|go)', query)
    
    if file_match:
        file_path = file_match.group(0)
        full_path = os.path.join(cwd, file_path) if not os.path.isabs(file_path) else file_path
        
        if os.path.exists(full_path):
            with open(full_path, 'r', encoding='utf-8') as f:
                code = f.read()
        else:
            return {"command_output": f"File not found: {file_path}"}
    else:
        # No specific file, review recent changes
        git_diff = run_shell_command("git diff HEAD", cwd=cwd)
        if "Error" in git_diff or not git_diff.strip():
            return {"command_output": "No file specified and no git changes found. Specify a file like 'review main.py'"}
        code = git_diff
    
    # LLM code review
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"""You are a senior code reviewer. Analyze this code for:
1. Bugs and potential errors
2. Code quality and best practices
3. Performance issues
4. Security vulnerabilities
5. Suggestions for improvement

Code:
```
{code[:4000]}  # Limit to avoid token limits
```

Provide a concise review with specific actionable feedback."""
    
    review = llm.invoke(prompt).content
    return {"command_output": f"Code Review:\n{review}"}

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

def launch_antigravity(state: DeveloperState):
    """Open Antigravity AI agent in the project folder with mission.md"""
    cwd = state.get("cwd", os.getcwd())
    mission = state.get("mission_text")
    project_name = state.get("project_name", "project")
    
    # Resolve Desktop path if cwd is not absolute
    from pathlib import Path
    if not os.path.isabs(cwd):
        cwd = str(Path.home() / "Desktop" / project_name)
    
    try:
        # Ensure project directory exists
        os.makedirs(cwd, exist_ok=True)
            
        # Write mission.md if not already created (by init_project)
        mission_path = os.path.join(cwd, "mission.md")
        if mission and not os.path.exists(mission_path):
            with open(mission_path, "w", encoding="utf-8") as f:
                f.write(f"# Project Mission: {project_name}\n\n")
                f.write(f"## Requirements\n\n{mission}\n\n")
                f.write(f"## Instructions\n\n")
                f.write(f"Implement all the requirements listed above.\n")
            print(f"Created mission.md at {mission_path}")
        
        # Launch Antigravity with the correct CLI command
        # antigravity chat -n -m agent "Read mission.md and implement everything in it"
        antigravity_prompt = "Read the mission.md file in this project. It contains the full project requirements. Implement everything described in it step by step."
        
        # Use Start-Process to pop open a new visible PowerShell window running Antigravity
        ps_cmd = (
            f"Start-Process -FilePath 'powershell' "
            f"-ArgumentList '-NoExit', '-Command', \"antigravity chat -n -m agent '{antigravity_prompt}'\" "
            f"-WorkingDirectory '{cwd}'"
        )
        
        print(f"Launching Antigravity in {cwd}")
        print(f"PS Command: {ps_cmd}")
        subprocess.Popen(["powershell", "-c", ps_cmd], cwd=cwd)
        
        return {"command_output": f"Launched Antigravity Agent in {cwd} with mission.md. The AI agent is now building the project."}
            
    except Exception as e:
        return {"command_output": f"Failed to launch Antigravity: {str(e)}"}

def cleanup(state: DeveloperState):
    if state.get("command_output"):
        return {}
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
    graph.add_node("git_branch", git_branch)
    graph.add_node("git_commit", git_commit)
    graph.add_node("git_push", git_push)
    graph.add_node("install_package", install_package)
    graph.add_node("run_command", run_command)
    graph.add_node("run_tests", run_tests)
    graph.add_node("code_review", code_review)
    graph.add_node("debug_code", debug_code)
    graph.add_node("db_query", db_query)
    graph.add_node("monitor_logs", monitor_logs)
    graph.add_node("test_api", test_api)
    graph.add_node("vm_control", vm_control)
    graph.add_node("ssh_connect", ssh_connect)
    graph.add_node("network_map", network_map)
    graph.add_node("launch_antigravity", launch_antigravity)
    graph.add_node("cleanup", cleanup)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_dev_commands")
    graph.add_edge("generate_dev_commands", "router")
    
    for node in ["init_project", "git_status", "git_branch", "git_commit", "git_push", "install_package", "run_command", "run_tests", "code_review", "debug_code", "db_query", "monitor_logs", "test_api", "vm_control", "ssh_connect", "network_map", "launch_antigravity"]:
        graph.add_edge(node, "review")
        
    graph.add_edge("review", END)
    graph.add_edge("cleanup", END)
    
    return graph.compile()
