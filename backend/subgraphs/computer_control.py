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
    steps_data: Optional[list[dict]] # New: per-step parameters
    query: Optional[str]
    result: Optional[str]
    last_action: Optional[str]
    # Current step params (injected by router)
    x: Optional[int]
    y: Optional[int]
    text: Optional[str]
    key: Optional[str]
    clicks: Optional[int]
    button: Optional[str]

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
    - mouse_click       (Click current position. Params: button='left'|'right', clicks=1)
    - mouse_double_click (Double click current position)
    - mouse_right_click (Right click current position)
    - type_text         (Type text. Params: text)
    - press_key         (Press a specific key e.g., 'enter', 'esc', 'win'. Params: key)
    - scroll            (Scroll up or down. Params: amount)
    - computer_terminate (Emergency stop)
    
    Rules:
    1. Return a JSON object with 'workflow' and 'steps_data'.
    2. 'steps_data' MUST contain a dictionary for EACH command in 'workflow', even if empty.
    
    Example for "Move mouse to 500, 500 and click":
    {{
        "workflow": ["mouse_move", "mouse_click"],
        "steps_data": [
            {{ "x": 500, "y": 500 }},
            {{ "button": "left", "clicks": 1 }}
        ]
    }}
    
    Output Format (Valid JSON ONLY):
    {{
        "workflow": ["command_name"],
        "steps_data": [ {{ "param_key": "value" }} ]
    }}
    """
    
    try:
        resp = llm.invoke(prompt).content.strip()
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        import json
        data = json.loads(resp)
        workflow = data.get("workflow", [])
        steps_data = data.get("steps_data", [])
        
        # Fallback if LLM provides params at top level instead of per-step
        if not steps_data and workflow and "params" in data:
             steps_data = [data["params"]] * len(workflow)
        elif not steps_data and workflow:
             steps_data = [{}] * len(workflow)
             
        return {"workflow": workflow, "steps_data": steps_data}
    except Exception as e:
        print(f"Computer command extraction error: {e}")
        return {"workflow": []}

def router(state: ComputerState) -> Command[Literal["screen_info", "mouse_move", "mouse_click", "mouse_double_click", "mouse_right_click", "type_text", "press_key", "scroll", "computer_terminate", "__end__"]]:
    workflow = state.get('workflow', [])
    if not workflow:
        return Command(goto=END)
    
    curr = workflow[0]
    remaining = workflow[1:]
    
    # Handle per-step parameters
    steps_data = state.get("steps_data", [])
    updates = {"workflow": remaining}
    
    if steps_data and len(steps_data) > 0:
        curr_params = steps_data[0]
        remaining_params = steps_data[1:]
        updates["steps_data"] = remaining_params
        # Inject params directly into state for nodes to see
        updates.update(curr_params)
    
    valid = ["screen_info", "mouse_move", "mouse_click", "mouse_double_click", "mouse_right_click", "type_text", "press_key", "scroll", "computer_terminate"]
    if curr in valid:
        return Command(goto=curr, update=updates)
    
    return Command(goto=END)

def screen_info(state: ComputerState):
    w, h = pyautogui.size()
    return {"result": f"Screen Resolution: {w}x{h}"}

def mouse_move(state: ComputerState):
    w, h = pyautogui.size()
    x = state.get("x", w // 2)
    y = state.get("y", h // 2)
    pyautogui.moveTo(x, y, duration=0.5)
    return {"last_action": f"Moved to {x}, {y}"}

def mouse_click(state: ComputerState):
    button = state.get("button", "left")
    clicks = state.get("clicks", 1)
    pyautogui.click(button=button, clicks=clicks)
    return {"last_action": f"Clicked {button} {clicks} times"}

def mouse_double_click(state: ComputerState):
    pyautogui.doubleClick()
    return {"last_action": "Double Clicked"}

def mouse_right_click(state: ComputerState):
    pyautogui.rightClick()
    return {"last_action": "Right Clicked"}

def type_text(state: ComputerState):
    text = state.get("text")
    if not text:
        # Fallback
        text = state.get("query", "")
        
    pyautogui.write(text, interval=0.1)
    return {"last_action": f"Typed: {text}"}

def press_key(state: ComputerState):
    key = state.get("key", "enter")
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
