
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import Literal, Optional, TypedDict
from pathlib import Path
import os
import shutil
from zipfile import ZipFile
import json
from dotenv import load_dotenv

load_dotenv()

class fileOperation(TypedDict):
    command: list[str]
    filePath: Optional[str]
    fileName: Optional[str]
    fileContent: Optional[str]
    folderName: Optional[str]
    folderPath: Optional[str]
    errorMessage: Optional[str]
    comformationMessage: Optional[str]
    query: Optional[str]
    result: Optional[str]

SPECIAL_FOLDERS = {
    "desktop": "Desktop",
    "documents": "Documents",
    "downloads": "Downloads",
    "pictures": "Pictures",
    "videos": "Videos",
    "music": "Music",
}

def resolve_to_absolute_path(path: any) -> str:
    if not path:
        return os.getcwd()
    
    # Handle cases where path might be a list (common LLM extraction quirk)
    if isinstance(path, list):
        path = path[0] if len(path) > 0 else "."
        
    path = str(path).strip().lower()
    # Special case for "user's desktop" or similar variations
    if "desktop" in path:
        path = "desktop"
    
    home = Path.home()

    if path in SPECIAL_FOLDERS:
        return str(home / SPECIAL_FOLDERS[path])

    for key in SPECIAL_FOLDERS:
        if path.startswith(key):
            remainder = path[len(key):].lstrip("/\\")
            return str((home / SPECIAL_FOLDERS[key] / remainder).resolve())

    if os.path.isabs(path):
        return path
        
    return str(Path(os.getcwd()).joinpath(path).resolve())

def generate_commands(state: fileOperation):
    query = state['query']
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a file system management agent.
    Convert the user query into a sequence of commands and extract the necessary parameters.
    
    CRITICAL: If the user query or the 'Previous Progress/Context' contains research findings, data, or a summary, you MUST extract that information and put it in the 'fileContent' field. Do NOT use generic placeholders like 'extracted summary' or 'RESEARCH_DATA'. Use the actual facts and text provided.
    
    Available commands:
    - create_file
    - read_file
    - write_file (overwrite content)
    - update_file (append content)
    - delete_file
    - create_directory
    - delete_directory
    - zip_file
    - unzip_file
    - search_files (search for files by name or content)
    - backup_files (backup files to a specified location)
    
    User Query: {query}
    
    Output Format:
    Return a JSON dictionary (stringified) with keys:
    - workflow: list of strings (commands)
    - fileName: str or None
    - filePath: str or None (Folder path or full file path)
    - fileContent: str or None (Content to write/append)
    - folderName: str or None
    - folderPath: str or None
    
    Logic:
    - If user says "create file named test.txt in documents", filePath="documents", fileName="test.txt", workflow=["create_file"]
    - If user says "delete folder logs", folderName="logs", workflow=["delete_directory"]
    - IMPORTANT: Extract the actual substantive content from the user query/context to put in 'fileContent'. Do not use placeholders.
    
    Example output structure:
    {{
        "workflow": ["create_file"],
        "fileName": "test.txt",
        "filePath": "documents"
    }}
    """
    
    extract_resp = llm.invoke(prompt).content
    
    try:
        if "```" in extract_resp:
            extract_resp = extract_resp.split("```")[1].strip()
            if extract_resp.startswith("json"):
                extract_resp = extract_resp[4:].strip()
        
        # Use json.loads instead of ast.literal_eval to handle JSON null values
        data = json.loads(extract_resp)
        if isinstance(data, dict):
            # Map 'workflow' from LLM to 'command' in state
            commands = data.get("workflow", [])
            print(f"Extracted commands: {commands}")
            return {
                "command": commands,
                "fileName": data.get("fileName"),
                "filePath": data.get("filePath"),
                "fileContent": data.get("fileContent"),
                "folderName": data.get("folderName"),
                "folderPath": data.get("folderPath")
            }
    except Exception as e:
        print(f"Error parsing LLM response: {extract_resp}")
        print(f"Exception: {e}")
    
    return {"command": []}


def router(state: fileOperation)->Command[Literal["create_file","read_file","write_file","update_file","delete_file","create_directory","delete_directory","zip_file","unzip_file","search_files","backup_files","__end__"]]:
    lt = state.get('command') or []
    if not lt:
        return Command(goto="__end__")
    
    curr = lt[0]
    remaining = lt[1:]
    
    if curr in ["create_file", "read_file", "write_file", "update_file", 
                "delete_file", "create_directory", "delete_directory", 
                "zip_file", "unzip_file", "search_files", "backup_files"]:
        return Command(goto=curr, update={"command": remaining})
    
    return Command(goto="__end__")


def create_file(state: fileOperation):
    # Depending on how LLM returns, filePath might be dir or full path.
    # Logic: if fileName is present, join with filePath.
    f_path = state.get('filePath', '.')
    f_name = state.get('fileName')
    
    base = resolve_to_absolute_path(f_path)
    if f_name:
        full_path = Path(base) / f_name
    else:
        # assume filePath is the file
        full_path = Path(base)
    
    try:
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.touch(exist_ok=True)
        print(f"Created file: {full_path}")
    except Exception as e:
        print(f"Error creating file: {e}")
        
    return state


def read_file(state: fileOperation):
    f_path = state.get('filePath', '.')
    f_name = state.get('fileName')
    
    base = resolve_to_absolute_path(f_path)
    if f_name:
        full_path = Path(base) / f_name
    else:
        full_path = Path(base)
        
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
            print(f"Read Content: {content[:100]}...") # truncated log
            state['fileContent'] = content
    except Exception as e:
        print(f"Error reading file: {e}")
        
    return state


def write_file(state: fileOperation):
    f_path = state.get('filePath', '.')
    f_name = state.get('fileName')
    content = state.get('fileContent', "")
    
    base = resolve_to_absolute_path(f_path)
    if f_name:
        full_path = Path(base) / f_name
    else:
        full_path = Path(base)
        
    try:
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
            print(f"Wrote to file: {full_path}")
    except Exception as e:
        print(f"Error writing file: {e}")
    return state


def update_file(state: fileOperation):
    # Append mode
    f_path = state.get('filePath', '.')
    f_name = state.get('fileName')
    content = state.get('fileContent', "")
    
    base = resolve_to_absolute_path(f_path)
    if f_name:
        full_path = Path(base) / f_name
    else:
        full_path = Path(base)
        
    try:
        with open(full_path, 'a', encoding='utf-8') as f:
            f.write(content)
            print(f"Appended to file: {full_path}")
    except Exception as e:
        print(f"Error updating file: {e}")
    return state


def delete_file(state: fileOperation):
    f_path = state.get('filePath', '.')
    f_name = state.get('fileName')
    
    base = resolve_to_absolute_path(f_path)
    if f_name:
        full_path = Path(base) / f_name
    else:
        full_path = Path(base)
        
    try:
        os.remove(full_path)
        print(f"Deleted file: {full_path}")
    except Exception as e:
        print(f"Error deleting file: {e}")
    return state


def create_directory(state: fileOperation):
    f_name = state.get('folderName')
    f_path = state.get('folderPath', state.get('filePath', '.')) # Fallback
    
    base = resolve_to_absolute_path(f_path)
    if f_name:
        full_path = Path(base) / f_name
    else:
        full_path = Path(base)
        
    try:
        full_path.mkdir(parents=True, exist_ok=True)
        print(f"Created directory: {full_path}")
    except Exception as e:
        print(f"Error creating directory: {e}")
    return state


def delete_directory(state: fileOperation):
    f_name = state.get('folderName')
    f_path = state.get('folderPath', state.get('filePath', '.'))
    
    base = resolve_to_absolute_path(f_path)
    if f_name:
        full_path = Path(base) / f_name
    else:
        full_path = Path(base)
        
    try:
        shutil.rmtree(full_path)
        print(f"Deleted directory: {full_path}")
    except Exception as e:
        print(f"Error deleting directory: {e}")
    return state


def zip_file(state: fileOperation):
    f_name = state.get('fileName') # The file or folder to zip
    # Destination? Assume same place
    if not f_name: 
        return state
        
    # We need full path logic again. Use filePath if provided
    base_path = state.get('filePath', '.')
    base = resolve_to_absolute_path(base_path)
    target = Path(base) / f_name
    
    if not target.exists():
        print(f"Does not exist: {target}")
        return state
        
    zip_name = str(target) + ".zip"
    
    try:
        with ZipFile(zip_name, 'w') as zipf:
            if target.is_dir():
                for root, dirs, files in os.walk(target):
                    for file in files:
                        file_path = os.path.join(root, file)
                        zipf.write(file_path, os.path.relpath(file_path, target.parent))
            else:
                zipf.write(target, target.name)
        print(f"Zipped to: {zip_name}")
    except Exception as e:
        print(f"Error zipping: {e}")
    return state


def unzip_file(state: fileOperation):
    f_name = state.get('fileName') # The zip file name
    base_path = state.get('filePath', '.')
    base = resolve_to_absolute_path(base_path)
    
    zip_path = Path(base) / (f_name if f_name.endswith('.zip') else f_name + ".zip")
    extract_to = zip_path.parent / zip_path.stem
    
    try:
        with ZipFile(zip_path, 'r') as zipf:
            zipf.extractall(extract_to)
        print(f"Unzipped to: {extract_to}")
    except Exception as e:
        print(f"Error unzipping: {e}")
    return state

def search_files(state: fileOperation):
    """Search for files by name or content using grep"""
    query = state.get('query', '')
    search_path = state.get('folderPath') or state.get('filePath') or os.getcwd()
    search_path = resolve_to_absolute_path(search_path)
    
    # Extract search term from query
    import re
    # Try to find quoted search term
    quoted_match = re.search(r'["\']([^"\']+ )["\']', query)
    if quoted_match:
        search_term = quoted_match.group(1)
    else:
        # Use words after 'search', 'find', 'for'
        words = query.lower().replace('search', '').replace('find', '').replace('for', '').strip()
        search_term = words.split()[0] if words else ''
    
    if not search_term:
        print("No search term found")
        return state
    
    results = []
    
    # Search by filename
    for root, dirs, files in os.walk(search_path):
        for file in files:
            if search_term.lower() in file.lower():
                results.append(f"File: {os.path.join(root, file)}")
    
    # Search by content (grep-like)
    try:
        for root, dirs, files in os.walk(search_path):
            for file in files:
                if file.endswith(('.py', '.js', '.txt', '.md', '.json', '.yaml', '.yml')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            for line_num, line in enumerate(f, 1):
                                if search_term.lower() in line.lower():
                                    results.append(f"{file_path}:{line_num}: {line.strip()[:80]}")
                                    if len(results) >= 50:  # Limit results
                                        break
                    except:
                        pass
                if len(results) >= 50:
                    break
    except Exception as e:
        print(f"Content search error: {e}")
    
    result_text = f"Found {len(results)} results for '{search_term}':\n" + "\n".join(results[:20])
    print(result_text)
    state['result'] = result_text
    return state

def backup_files(state: fileOperation):
    """Backup files to a timestamped backup location"""
    source_path = state.get('filePath') or state.get('folderPath')
    if not source_path:
        print("No source path specified for backup")
        return state
    
    source_path = resolve_to_absolute_path(source_path)
    
    # Create backup directory
    import datetime
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.join(os.path.expanduser("~"), "Desktop", "JARVIS_Backups")
    os.makedirs(backup_dir, exist_ok=True)
    
    if os.path.isfile(source_path):
        # Backup single file
        filename = os.path.basename(source_path)
        backup_path = os.path.join(backup_dir, f"{filename}.{timestamp}.bak")
        shutil.copy2(source_path, backup_path)
        result = f"Backed up file to: {backup_path}"
    elif os.path.isdir(source_path):
        # Backup directory
        dirname = os.path.basename(source_path)
        backup_path = os.path.join(backup_dir, f"{dirname}_{timestamp}")
        shutil.copytree(source_path, backup_path)
        result = f"Backed up directory to: {backup_path}"
    else:
        result = f"Path not found: {source_path}"
    
    print(result)
    state['result'] = result
    return state


def review(state: fileOperation)->Command[Literal["router","__end__"]]:
    lt = state.get('command') or []
    if len(lt) > 0:
        return Command(goto="router")
    else:
        # Set a result message before ending
        result_msg = "File operations completed successfully"
        return Command(goto="__end__", update={"result": result_msg})


def build_file_graph():
    graph = StateGraph(fileOperation)

    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router",router)
    graph.add_node("create_file",create_file)
    graph.add_node("read_file",read_file)
    graph.add_node("write_file",write_file)
    graph.add_node("update_file",update_file)
    graph.add_node("delete_file",delete_file)
    graph.add_node("create_directory",create_directory)
    graph.add_node("delete_directory",delete_directory)
    graph.add_node("zip_file",zip_file)
    graph.add_node("unzip_file",unzip_file)
    graph.add_node("search_files", search_files)
    graph.add_node("backup_files", backup_files)
    graph.add_node("review",review)

    graph.add_edge(START,"generate_commands")
    graph.add_edge("generate_commands", "router")
    
    for node in ["create_file","read_file","write_file","update_file",
                 "delete_file","create_directory","delete_directory",
                 "zip_file","unzip_file","search_files","backup_files"]:
        graph.add_edge(node, "review")

    graph.add_edge("review", END)

    return graph.compile()
