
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

def resolve_to_absolute_path(path: str) -> str:
    if not path:
        return os.getcwd()
    path = path.strip().lower()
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


def router(state: fileOperation)->Command[Literal["create_file","read_file","write_file","update_file","delete_file","create_directory","delete_directory","zip_file","unzip_file","__end__"]]:
    lt = state.get('command', [])
    if not lt:
        return Command(goto="__end__")
    
    curr = lt[0]
    remaining = lt[1:]
    
    # Map 'write_file' if it was missing in original router but likely intended
    if curr in ["create_file", "read_file", "write_file", "update_file", 
                "delete_file", "create_directory", "delete_directory", 
                "zip_file", "unzip_file"]:
        return Command(goto=curr, update={"command": remaining})
    
    return Command(goto="__end__") # Handle unknown commands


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


def review(state: fileOperation)->Command[Literal["router","__end__"]]:
    lt = state.get('command', [])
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
    graph.add_node("review",review)

    graph.add_edge(START,"generate_commands")
    graph.add_edge("generate_commands", "router")
    
    for node in ["create_file","read_file","write_file","update_file",
                 "delete_file","create_directory","delete_directory",
                 "zip_file","unzip_file"]:
        graph.add_edge(node, "review")

    graph.add_edge("review", END)

    return graph.compile()
