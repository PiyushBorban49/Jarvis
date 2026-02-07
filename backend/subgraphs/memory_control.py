from typing import Literal, Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
import os
import ast
import chromadb
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import uuid

load_dotenv()

# Initialize ChromaDB (Persistent)
# This will create a folder 'jarvis_memory' in the backend directory
db_path = os.path.join(os.path.dirname(__file__), "../jarvis_memory")
client = chromadb.PersistentClient(path=db_path)
collection = client.get_or_create_collection(name="jarvis_facts")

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
    
    Available commands:
    - store_memory: Save a fact about the user (e.g. "I love pizza", "My name is Bob").
    - retrieve_memory: Search for facts (e.g. "What is my name?", "What do I like?").
    
    Rules:
    1. If the user is stating a fact ("My birthday is in June"), return ["store_memory"].
    2. If the user is asking about themselves ("When is my birthday?"), return ["retrieve_memory"].
    3. If neither, return [].
    
    Output Format (JSON):
    {{
        "workflow": ["command_name"]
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

def router(state: MemoryState) -> Command[Literal["store_memory", "retrieve_memory", "__end__"]]:
    lt = state.get('workflow', [])
    if not lt:
        return END
    
    curr = lt[0]
    remaining = lt[1:]
    
    valid = ["store_memory", "retrieve_memory"]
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
        collection.add(
            documents=[query],
            ids=[str(uuid.uuid4())],
            metadatas=[{"source": "user_chat"}]
        )
        return {"result": f"🧠 Memory Stored: I've remembered that."}
    except Exception as e:
        return {"result": f"Error storing memory: {e}"}

def retrieve_memory(state: MemoryState):
    query = state.get("query")
    print(f"Retrieving memory for: {query}")
    try:
        results = collection.query(
            query_texts=[query],
            n_results=3
        )
        
        documents = results['documents'][0]
        if not documents:
             return {"result": "I don't recall anything about that."}
             
        facts = "\n".join([f"- {doc}" for doc in documents])
        return {"result": f"🧠 Memory Recall:\n{facts}"}
        
    except Exception as e:
        return {"result": f"Error retrieving memory: {e}"}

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
    graph.add_node("review", review)
    
    graph.add_edge(START, "generate_commands")
    graph.add_edge("generate_commands", "router")
    
    graph.add_edge("store_memory", "review")
    graph.add_edge("retrieve_memory", "review")
        
    graph.add_edge("review", END)
    
    return graph.compile()
