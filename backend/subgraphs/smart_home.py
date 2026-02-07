from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import Literal, Optional, TypedDict
import os
import ast
from dotenv import load_dotenv

load_dotenv()

class SmartHomeState(TypedDict):
    workflow: Optional[list[Literal["control_light", "control_climate", "security_check"]]]
    query: Optional[str]
    device: Optional[str]
    action: Optional[str]
    result: Optional[str]

def generate_commands(state: SmartHomeState):
    query = state['query']
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a smart home control agent.
    Your task is to convert the user's query into a sequence of commands.
    
    Available commands:
    - control_light: Turn lights on/off or dim them.
    - control_climate: Set AC or thermostat.
    - security_check: Check locks/sensors.
    
    User Query: {query}
    
    Output Format:
    ["control_light"]
    """
    
    response = llm.invoke(prompt)
    content_resp = response.content.strip()
    
    workflow = []
    try:
        if "```" in content_resp:
            content_resp = content_resp.split("```")[1].strip()
        workflow = ast.literal_eval(content_resp)
        if not isinstance(workflow, list):
            workflow = []
    except:
        workflow = []
        
    return {"workflow": workflow}

def router(state: SmartHomeState) -> Command[Literal["control_light", "control_climate", "security_check", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return END
    
    curr_task = lt[0]
    remaining = lt[1:]
    return Command(goto=curr_task, update={"workflow": remaining})


def control_light(state: SmartHomeState):
    # Mock implementation
    return {"result": f"Simulating: Lights adjusted based on '{state.get('query')}'"}

def control_climate(state: SmartHomeState):
    # Mock implementation
    return {"result": f"Simulating: Climate adjusted based on '{state.get('query')}'"}

def security_check(state: SmartHomeState):
    # Mock implementation
    return {"result": "Security Status: All systems nominal. Doors locked."}

def review(state: SmartHomeState) -> Command[Literal['router', '__end__']]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    else:
        return Command(goto="__end__")

def build_home_graph():
    graph = StateGraph(SmartHomeState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("control_light", control_light)
    graph.add_node("control_climate", control_climate)
    graph.add_node("security_check", security_check)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    graph.add_edge("control_light", "review")
    graph.add_edge("control_climate", "review")
    graph.add_edge("security_check", "review")
    
    graph.add_edge("review", END)
    
    return graph.compile()
