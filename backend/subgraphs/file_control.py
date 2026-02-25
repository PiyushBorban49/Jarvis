import os
import uuid
import shutil
import datetime
from pathlib import Path
from zipfile import ZipFile
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_community.tools.file_management import (
    CopyFileTool,
    DeleteFileTool,
    FileSearchTool,
    ListDirectoryTool,
    MoveFileTool,
    ReadFileTool,
    WriteFileTool,
)
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# ── Special folder shortcuts ──────────────────────────────────────
SPECIAL_FOLDERS = {
    "desktop": "Desktop",
    "documents": "Documents",
    "downloads": "Downloads",
    "pictures": "Pictures",
    "videos": "Videos",
    "music": "Music",
}


def _resolve_path(path: str) -> str:
    """Resolve friendly names like 'desktop' to absolute paths."""
    if not path:
        return os.getcwd()
    path = str(path).strip()
    lower = path.lower()
    home = Path.home()

    for key, folder in SPECIAL_FOLDERS.items():
        if lower.startswith(key):
            remainder = lower[len(key):].lstrip("/\\")
            return str((home / folder / remainder).resolve())

    if os.path.isabs(path):
        return path
    return str(Path(os.getcwd()).joinpath(path).resolve())


# ── Custom tools (capabilities not in langchain file tools) ───────
@tool
def create_directory(directory_path: str) -> str:
    """Creates a new directory (folder) at the specified path.
    Supports shortcuts like 'desktop', 'documents', etc."""
    try:
        resolved = _resolve_path(directory_path)
        os.makedirs(resolved, exist_ok=True)
        return f"Successfully created directory: {resolved}"
    except Exception as e:
        return f"Error creating directory: {str(e)}"


@tool
def delete_directory(directory_path: str) -> str:
    """Deletes a directory and all its contents at the specified path.
    Supports shortcuts like 'desktop', 'documents', etc."""
    try:
        resolved = _resolve_path(directory_path)
        shutil.rmtree(resolved)
        return f"Successfully deleted directory: {resolved}"
    except Exception as e:
        return f"Error deleting directory: {str(e)}"


@tool
def zip_files(source_path: str, zip_name: str = "") -> str:
    """Zips a file or directory into a .zip archive.
    If zip_name is empty, the archive is named after the source."""
    try:
        resolved = _resolve_path(source_path)
        target = Path(resolved)
        if not target.exists():
            return f"Source does not exist: {resolved}"

        zip_path = zip_name if zip_name else str(target) + ".zip"
        with ZipFile(zip_path, "w") as zipf:
            if target.is_dir():
                for root, dirs, files in os.walk(target):
                    for file in files:
                        file_path = os.path.join(root, file)
                        zipf.write(file_path, os.path.relpath(file_path, target.parent))
            else:
                zipf.write(target, target.name)
        return f"Successfully zipped to: {zip_path}"
    except Exception as e:
        return f"Error zipping: {str(e)}"


@tool
def unzip_files(zip_path: str, extract_to: str = "") -> str:
    """Extracts a .zip archive. If extract_to is empty, extracts next to the zip."""
    try:
        resolved = _resolve_path(zip_path)
        if not resolved.endswith(".zip"):
            resolved += ".zip"
        dest = extract_to if extract_to else str(Path(resolved).parent / Path(resolved).stem)
        with ZipFile(resolved, "r") as zipf:
            zipf.extractall(dest)
        return f"Successfully unzipped to: {dest}"
    except Exception as e:
        return f"Error unzipping: {str(e)}"


@tool
def backup_files(source_path: str) -> str:
    """Backs up a file or directory to ~/Desktop/JARVIS_Backups with a timestamp."""
    try:
        resolved = _resolve_path(source_path)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = os.path.join(os.path.expanduser("~"), "Desktop", "JARVIS_Backups")
        os.makedirs(backup_dir, exist_ok=True)

        if os.path.isfile(resolved):
            filename = os.path.basename(resolved)
            backup_path = os.path.join(backup_dir, f"{filename}.{timestamp}.bak")
            shutil.copy2(resolved, backup_path)
        elif os.path.isdir(resolved):
            dirname = os.path.basename(resolved)
            backup_path = os.path.join(backup_dir, f"{dirname}_{timestamp}")
            shutil.copytree(resolved, backup_path)
        else:
            return f"Path not found: {resolved}"

        return f"Successfully backed up to: {backup_path}"
    except Exception as e:
        return f"Error backing up: {str(e)}"


@tool
def resolve_path(path: str) -> str:
    """Resolves a friendly path (like 'desktop', 'documents') to an absolute path.
    Use this before other file tools to get the correct absolute path."""
    return _resolve_path(path)


# ── Assemble all tools ────────────────────────────────────────────
tools = [
    CopyFileTool(),
    DeleteFileTool(),
    FileSearchTool(),
    ListDirectoryTool(),
    MoveFileTool(),
    ReadFileTool(),
    WriteFileTool(),
    create_directory,
    delete_directory,
    zip_files,
    unzip_files,
    backup_files,
    resolve_path,
]

# ── LLM ───────────────────────────────────────────────────────────
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    groq_api_key=GROQ_API_KEY,
    temperature=0,
)

# ── System prompt ─────────────────────────────────────────────────
SYSTEM_PROMPT = (
    "You are Jarvis, a helpful file management assistant. "
    "You can list, read, write, copy, move, delete, search for, zip, unzip, and back up files and directories. "
    "Respond concisely and confirm actions once completed.\n\n"
    "IMPORTANT RULES:\n"
    "1. When the user mentions locations like 'desktop', 'documents', 'downloads', etc., "
    "use the resolve_path tool FIRST to get the absolute path, then use that path with other tools.\n"
    f"2. The user's home directory is: {Path.home()}\n"
    f"3. Desktop path is: {Path.home() / 'Desktop'}\n"
    "4. Always use absolute paths when calling file tools.\n"
    "5. If you need to create a file with content, use the write_file tool.\n"
    "6. If you need to append content, read the file first, then write the combined content.\n"
    "7. When the user provides actual content to write (like research data, summaries, etc.), "
    "use that exact content — never use placeholders."
)


# ── File Agent class ──────────────────────────────────────────────
class FileAgent:
    def __init__(self):
        self.thread_id = str(uuid.uuid4())
        self.checkpointer = InMemorySaver()
        self.agent = create_react_agent(
            model=llm,
            tools=tools,
            checkpointer=self.checkpointer,
            prompt=SYSTEM_PROMPT,
        )

    async def chat(self, user_input: str) -> str:
        config = {"configurable": {"thread_id": self.thread_id}}
        result = await self.agent.ainvoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=config,
        )
        return result["messages"][-1].content


# ── Module-level agent instance (reused across calls) ─────────────
_file_agent = FileAgent()


async def run_file_agent(query: str) -> str:
    """Entry point called by main.py's file_function."""
    return await _file_agent.chat(query)


# ── Legacy-compatible builder (returns the raw react graph) ───────
def build_file_graph():
    """Returns the compiled react agent graph for direct invocation."""
    agent = FileAgent()
    return agent.agent
