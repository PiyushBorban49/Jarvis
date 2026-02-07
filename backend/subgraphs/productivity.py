from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import Literal, Optional, TypedDict
import os
import ast
from dotenv import load_dotenv

load_dotenv()

class ProductivityState(TypedDict):
    workflow: Optional[list[Literal["manage_calendar", "manage_email", "take_note", "check_conflicts", "draft_email", "track_project", "daily_briefing", "rag_search", "manage_todo", "block_distractions"]]]
    query: Optional[str]
    result: Optional[str]
    date: Optional[str]
    recipient: Optional[str]
    content: Optional[str]

def generate_commands(state: ProductivityState):
    query = state['query']
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a productivity agent.
    
    Available commands:
    - manage_calendar: Check or add events.
    - manage_email: Read emails.
    - draft_email: Write an email.
    - check_conflicts: Check for overlapping events.
    - take_note: Create or recall notes.
    - track_project: Jira/Trello updates.
    - daily_briefing: Summary of day.
    - rag_search: Search long-term memory.
    - manage_todo: Add/Check items on grocery/todo list.
    - block_distractions: Focus mode.
    
    User Query: {query}
    
    Output Format (JSON):
    {{
        "workflow": ["command1"],
        "date": "tomorrow/today/etc",
        "recipient": "person_name",
        "content": "message_body_or_note_content"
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
        return {
            "workflow": workflow,
            "date": data.get("date"),
            "recipient": data.get("recipient"),
            "content": data.get("content")
        }
    except:
         return {"workflow": []}

def router(state: ProductivityState) -> Command[Literal["manage_calendar", "manage_email", "take_note", "check_conflicts", "draft_email", "track_project", "daily_briefing", "rag_search", "manage_todo", "block_distractions", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return END
    
    curr_task = lt[0]
    remaining = lt[1:]
    
    valid_nodes = ["manage_calendar", "manage_email", "take_note", "check_conflicts", "draft_email", "track_project", "daily_briefing", "rag_search", "manage_todo", "block_distractions"]
    if curr_task in valid_nodes:
        return Command(goto=curr_task, update={"workflow": remaining})
    
    return Command(goto="__end__")

def manage_calendar(state: ProductivityState):
    return {"result": f"Calendar checked/updated for: {state.get('query')}"}

def manage_email(state: ProductivityState):
    return {"result": f"Email checked for: {state.get('query')}"}
    
def draft_email(state: ProductivityState):
    recipient = state.get("recipient") or "Unknown"
    content = state.get("content") or "No content"
    draft = f"To: {recipient}\nBody: {content}"
    return {"result": f"Draft created:\n{draft}"}

def check_conflicts(state: ProductivityState):
    return {"result": "No conflicts found for the requested time."}

def take_note(state: ProductivityState):
    note = state.get("content") or state.get("query")
    with open("notes.txt", "a") as f:
        f.write(f"\n{note}")
    return {"result": "Note saved."}

def track_project(state: ProductivityState):
    return {"result": "Project status updated in Jira (Mock)."}

def daily_briefing(state: ProductivityState):
    # Retrieve weather, news, etc.
    return {"result": "Good morning! Weather is 72F. You have 3 meetings today."}

def rag_search(state: ProductivityState):
    query = state.get("query")
    # Simple grep
    if os.path.exists("notes.txt"):
        with open("notes.txt", "r") as f:
            content = f.read()
            if query in content:
                found = "Found in notes."
            else:
                found = "Not found in notes."
    else:
        found = "No notes file."
    return {"result": f"Memory Search: {found}"}

def manage_todo(state: ProductivityState):
    item = state.get("content") or state.get("query")
    with open("todo.txt", "a") as f:
        f.write(f"\n[ ] {item}")
    return {"result": f"Added to To-Do: {item}"}

def block_distractions(state: ProductivityState):
    return {"result": "Focus Mode ON. Social media blocked."}

def review(state: ProductivityState) -> Command[Literal['router', '__end__']]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    else:
        return Command(goto="__end__")

def build_productivity_graph():
    graph = StateGraph(ProductivityState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("manage_calendar", manage_calendar)
    graph.add_node("manage_email", manage_email)
    graph.add_node("take_note", take_note)
    graph.add_node("draft_email", draft_email)
    graph.add_node("check_conflicts", check_conflicts)
    graph.add_node("track_project", track_project)
    graph.add_node("daily_briefing", daily_briefing)
    graph.add_node("rag_search", rag_search)
    graph.add_node("manage_todo", manage_todo)
    graph.add_node("block_distractions", block_distractions)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    for node in ["manage_calendar", "manage_email", "take_note", "draft_email", "check_conflicts", "track_project", "daily_briefing", "rag_search", "manage_todo", "block_distractions"]:
        graph.add_edge(node, "review")
    
    graph.add_edge("review", END)
    
    return graph.compile()
