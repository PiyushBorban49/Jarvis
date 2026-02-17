from typing import Literal, Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
import os
import ast
from langchain_groq import ChatGroq
from services.memory_service import memory_service

class MemoryState(TypedDict):
    workflow: Optional[list[str]]
    query: Optional[str]
    result: Optional[str]

def generate_commands(state: MemoryState):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are the Memory Controller for Jarvis.
    Your job is to decide whether to STORE information or RETRIEVE information based on the user's query.
    
    User Query: {query}
    
    Determine if the user wants to:
    - store_memory: Save a new fact/preference
    - retrieve_memory: Recall something previously stored
    - search_memory: Search through conversation history
    
    Examples:
    "Remember that I like pizza" → store_memory
    "What do I like to eat?" → retrieve_memory
    "When did we talk about the project?" → search_memory
    
    Return JSON:
    {{
        "workflow": ["store_memory" or "retrieve_memory" or "search_memory"],
        "fact": "the thing to remember" (for store),
        "query": "what to search for" (for retrieve/search)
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
        return {"workflow": workflow}
    except:
        return {"workflow": []}

def router(state: MemoryState) -> Command[Literal["store_memory", "retrieve_memory", "search_memory", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return Command(goto=END)
    
    curr = lt[0]
    remaining = lt[1:]
    
    valid = ["store_memory", "retrieve_memory", "search_memory"]
    if curr in valid:
        return Command(goto=curr, update={"workflow": remaining})
    
    return Command(goto=END)

def store_memory(state: MemoryState):
    query = state.get("query")
    if not query:
        return {"result": "Nothing to remember."}
        
    print(f"Storing memory: {query}")
    # We store the raw query as the document. 
    # In a real app, we might extract the specific fact first.
    try:
        memory_service.store_fact(query)
        return {"result": f"🧠 Memory Stored: I've remembered that."}
    except Exception as e:
        return {"result": f"Error storing memory: {e}"}

def retrieve_memory(state: MemoryState):
    query = state.get('query', '')
    
    # Use semantic search
    facts = memory_service.retrieve_facts(query, n=5)
    
    if not facts:
        return {"result": "I don't recall anything about that."}
    
    result = "Here's what I remember:\n"
    for i, fact in enumerate(facts, 1):
        result += f"{i}. {fact}\n"
    
    return {"result": result}

def search_memory(state: MemoryState):
    """Search through conversation history"""
    query = state.get('query', '')
    
    # Search conversation history
    history = memory_service.search_history(query, n=5)
    
    if not history:
        return {"result": "No relevant conversations found."}
    
    result = "Found these relevant conversations:\n"
    for i, conv in enumerate(history, 1):
        result += f"{i}. {conv[:150]}...\n\n"
    
    return {"result": result}

def review(state: MemoryState) -> Command[Literal["router", "__end__"]]:
    lt = state.get('workflow', [])
    if len(lt) > 0:
        return Command(goto="router")
    return Command(goto="__end__")

def build_memory_graph():
    graph = StateGraph(MemoryState)
    
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("store_memory", store_memory)
    graph.add_node("retrieve_memory", retrieve_memory)
    graph.add_node("search_memory", search_memory)
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    graph.add_edge("store_memory", "review")
    graph.add_edge("retrieve_memory", "review")
        
    graph.add_edge("review", END)
    
    return graph.compile()
