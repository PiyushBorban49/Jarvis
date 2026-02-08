from typing import Literal, Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
import os
import ast
import pyautogui
import time
from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()

# SAFETY: Fail-safe to abort if mouse is in corner (default is True)
pyautogui.FAILSAFE = True

class ComputerState(TypedDict):
    workflow: Optional[list[str]]
    query: Optional[str]
    result: Optional[str]
    last_action: Optional[str]

def generate_commands(state: ComputerState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are the Computer Control agent for Jarvis.
    You have control over the mouse and keyboard.
    
    User Query: {query}
    
    Available commands:
    - screen_info       (Get screen resolution)
    - mouse_move        (Move mouse to x, y coordinates)
    - mouse_click       (Click current position)
    - mouse_double_click (Double click current position)
    - mouse_right_click (Right click current position)
    - type_text         (Type text)
    - press_key         (Press a specific key e.g., 'enter', 'esc', 'win')
    - scroll            (Scroll up or down)
    - computer_terminate (Emergency stop)
    
    Rules:
    1. Return a PYTHON LIST of commands.
    2. Example for "Click the start button": ["screen_info", "mouse_move", "mouse_click"] (assuming you guess coords or just click, for now we assume blind control or centered).
    3. Example for "Type hello": ["type_text"]
    
    For "Move mouse to center", use logic in the node or assume 960, 540.
    
    Output Format (JSON):
    {{
        "workflow": ["command_name"],
        "params": {{ "text": "hello", "x": 100, "y": 100, "key": "enter" }}
    }}
    """
    
    try:
        resp = llm.invoke(prompt).content
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        data = ast.literal_eval(resp.strip())
        workflow = data.get("workflow", [])
        params = data.get("params", {})
        
        # Inject params into state for downstream nodes to use
        # (A bit hacky in TypedDict without a generic 'params' field, using 'last_action' to piggyback or just rely on re-parsing in nodes? 
        # Better: let's simple store params in a global-ish way or parse in nodes. 
        # For this v1, checking if we can pass params. The state has no params field.
        # Let's simple parse query in nodes or add params to state.)
        
        return {"workflow": workflow, "result": str(params)} 
    except:
        return {"workflow": []}

def router(state: ComputerState) -> Command[Literal["screen_info", "mouse_move", "mouse_click", "mouse_double_click", "mouse_right_click", "type_text", "press_key", "scroll", "computer_terminate", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return Command(goto=END)
    
    curr = lt[0]
    remaining = lt[1:]
    
    valid = ["screen_info", "mouse_move", "mouse_click", "mouse_double_click", "mouse_right_click", "type_text", "press_key", "scroll", "computer_terminate"]
    if curr in valid:
        return Command(goto=curr, update={"workflow": remaining})
    
    return Command(goto=END)

def screen_info(state: ComputerState):
    w, h = pyautogui.size()
    return {"result": f"Screen Resolution: {w}x{h}"}

def mouse_move(state: ComputerState):
    # Primitive: Parsing params from the 'result' field (which we hacked earlier) or just defaulting
    # In a real implementation, we'd add 'params' to State.
    # For now, let's just move to center if no coords.
    w, h = pyautogui.size()
    
    try:
        params = ast.literal_eval(state.get("result", "{}"))
        x = params.get("x", w // 2)
        y = params.get("y", h // 2)
    except:
        x, y = w // 2, h // 2
        
    pyautogui.moveTo(x, y, duration=0.5)
    return {"last_action": f"Moved to {x}, {y}"}

def mouse_click(state: ComputerState):
    pyautogui.click()
    return {"last_action": "Clicked"}

def mouse_double_click(state: ComputerState):
    pyautogui.doubleClick()
    return {"last_action": "Double Clicked"}

def mouse_right_click(state: ComputerState):
    pyautogui.rightClick()
    return {"last_action": "Right Clicked"}

def type_text(state: ComputerState):
    try:
        params = ast.literal_eval(state.get("result", "{}"))
        text = params.get("text", "")
    except:
        text = ""
        
    if not text:
        # Fallback to query if extraction failed
        text = state.get("query", "")
        
    pyautogui.write(text, interval=0.1)
    return {"last_action": f"Typed: {text}"}

def press_key(state: ComputerState):
    try:
        params = ast.literal_eval(state.get("result", "{}"))
        key = params.get("key", "enter")
    except:
        key = "enter"
        
    pyautogui.press(key)
    return {"last_action": f"Pressed: {key}"}

def scroll(state: ComputerState):
    pyautogui.scroll(-500) # Scroll down
    return {"last_action": "Scrolled down"}

def computer_terminate(state: ComputerState):
    return {"result": "Terminated computer control."}

def review(state: ComputerState) -> Command[Literal["router", "__end__"]]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    return Command(goto="__end__")

def build_computer_graph():
    graph = StateGraph(ComputerState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("screen_info", screen_info)
    graph.add_node("mouse_move", mouse_move)
    graph.add_node("mouse_click", mouse_click)
    graph.add_node("mouse_double_click", mouse_double_click)
    graph.add_node("mouse_right_click", mouse_right_click)
    graph.add_node("type_text", type_text)
    graph.add_node("press_key", press_key)
    graph.add_node("scroll", scroll)
    graph.add_node("computer_terminate", computer_terminate)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    for node in ["screen_info", "mouse_move", "mouse_click", "mouse_double_click", "mouse_right_click", "type_text", "press_key", "scroll", "computer_terminate"]:
        graph.add_edge(node, "review")
        
    graph.add_edge("review", END)
    
    return graph.compile()
