
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import TypedDict, Optional, Literal
from groq import Groq
import os
import ast
from ability.listen import listen_from_microphone
from ability.speak import speak_text
from dotenv import load_dotenv
from subgraphs.app_control import build_app_graph
from subgraphs.file_control import build_file_graph
from subgraphs.web_control import build_web_graph
from subgraphs.music_control import build_music_graph
from subgraphs.developer_control import build_dev_graph
from subgraphs.vision_control import build_vision_graph
from subgraphs.productivity import build_productivity_graph
from subgraphs.agentic_control import build_agentic_graph
from subgraphs.agentic_control import build_agentic_graph
from subgraphs.privacy_control import build_privacy_graph
from subgraphs.privacy_control import build_privacy_graph
from subgraphs.computer_control import build_computer_graph
from subgraphs.memory_control import build_memory_graph
import sys
import asyncio

# Ensure Windows uses Proactor loop for Playwright/Subprocesses
if sys.platform == "win32":
    print(f"DEBUG: main.py policy: {type(asyncio.get_event_loop_policy()).__name__}")
    if isinstance(asyncio.get_event_loop_policy(), asyncio.WindowsSelectorEventLoopPolicy):
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        print(f"DEBUG: main.py updated policy to: {type(asyncio.get_event_loop_policy()).__name__}")

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)


class JarvisState(TypedDict):
    userQuery: Optional[str]
    chat_history: list[dict]
    workflow: Optional[list[Literal[
        "app_function",
        "file_function",
        "web_function",
        "music_function",
        "dev_function",
        "vision_function",
        "productivity_function",
        "agentic_function",
        "privacy_function",
        "conversation_function",
        "computer_function",
        "memory_function",
        "integration_function",
        "os_control_function"
    ]]]
    response: Optional[str] 


def take_user_input(state: JarvisState):
    if state.get('userQuery'):
        print(f"Processing Text Input: {state['userQuery']}")
        return {} 

    print("Listening...")
    try:
        query = listen_from_microphone()
    except Exception as e:
        print(f"Mic Error: {e}")
        query = ""

    if not query:
        print("No audio detected.")
        query = ""
    print(f"User Query: {query}")
    return {'userQuery': query}


def make_command(state: JarvisState):
    query = state.get('userQuery', "")
    history = state.get('chat_history', [])
    
    if not query:
         return {"workflow": []}

    # Construct messages with history
    messages = [
            {
                "role": "system",
                "content": """
                            You are Jarvis, an advanced AI assistant.
                            Your task is to analyze the user's query and break it down into a sequence of high-level steps.
                            
                            Available functions:
                            - app_function      → App control & System (open, close, volume, health)
                            - file_function     → File & directory operations
                            - web_function      → Web browsing, searching, tracking
                            - music_function    → Entertainment, Music, Movies, Fun
                            - dev_function      → Developer tools, debugging, git, coding
                            - vision_function   → Webcam analysis, object detection
                            - productivity_function → Calendar, email, notes, memory
                            - privacy_function  → Security, offline mode, encryption
                            - integration_function → External agents (Moltbot), Smart Home (Home Assistant)
                            - os_control_function → System control (processes, services, registry, network)
                            - conversation_function → General chat, advice, asking "how are you", non-action queries
                            - computer_function → Control mouse, keyboard, type text, click, scroll (e.g. "type hello", "move mouse")
                            - memory_function   → Store facts forever or retrieve them (e.g. "Remember I like pizza", "What is my name?")
                            
                            Rules:
                            1. If user asks to "ask moltbot" or "use home assistant", use ["integration_function"].
                            2. If the user query is a general conversation or question that doesn't need a specific tool, use ["conversation_function"].
                            3. Return a PYTHON LIST of function names.
                            4. Output must be a valid list of strings, e.g. ["web_function", "music_function"].
                            5. NO explanations.
                            6. Maintain the logical order of steps.
                            """
            }
        ]
    
    # Add recent history
    messages.extend(history[-10:])
    
    messages.append({
        "role": "user",
        "content": f"User Query: {query}"
    })

    model = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages
    )

    result = model.choices[0].message.content.strip()
    print(f"Router decided: {result}")
    
    try:
        if "```" in result:
             result = result.split("```")[1].strip()
        workflow = ast.literal_eval(result)
        if not isinstance(workflow, list):
            workflow = [result] if result else []
    except:
        if result.startswith('"') or result.startswith("'"):
             result = result.strip('"').strip("'")
             workflow = [result]
        else:
             workflow = []
        
    valid_workflows = [
        "app_function", "file_function", "web_function", "music_function", 
        "dev_function", "vision_function", "productivity_function",
        "agentic_function", "privacy_function", "conversation_function",
        "computer_function", "memory_function", "integration_function", "os_control_function"
    ]
    workflow = [w for w in workflow if w in valid_workflows]

    # Update history
    new_history = history + [{"role": "user", "content": query}]

    return {
        "workflow": workflow,
        "chat_history": new_history
    }


def router(state: JarvisState) -> Command[
    Literal[
        "app_function", "file_function", "web_function", "music_function", 
        "dev_function", "vision_function", "productivity_function",
        "agentic_function", "privacy_function", "conversation_function", 
        "computer_function", "memory_function", "integration_function", "os_control_function", "__end__"
    ]
]:
    workflow = state.get("workflow", [])
    if not workflow:
        return Command(goto=END)

    func = workflow[0]
    return Command(goto=func)


def main_review(state: JarvisState) -> Command[Literal["router", "__end__"]]:
    workflow = state.get("workflow", [])
    history = state.get("chat_history", [])
    response = state.get("response")

    if response:
        history.append({"role": "assistant", "content": str(response)})

    if not workflow:
         return Command(goto="__end__", update={"chat_history": history, "response": None})
         
    workflow.pop(0) 
    
    if workflow:
        return Command(goto="router", update={"workflow": workflow, "chat_history": history, "response": None})
    else:
        return Command(goto="__end__", update={"chat_history": history, "response": None})


def app_function(state: JarvisState):
    print("--- Entering App Control ---")
    app = build_app_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "App task completed")}

def file_function(state: JarvisState):
    print("--- Entering File Control ---")
    app = build_file_graph()
    res = app.invoke({'command': [], 'query': state['userQuery']})
    return {"response": res.get("result", "File task completed")}

async def web_function(state: JarvisState):
    print("--- Entering Web Control ---")
    app = build_web_graph()
    res = await app.ainvoke({'workflow': [], 'query': state['userQuery']})
    return {"response": f"Web task completed. Results: {res.get('context_results', 'No results')}"}

def music_function(state: JarvisState):
    print("--- Entering Music Control ---")
    app = build_music_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "Music task completed")}

def dev_function(state: JarvisState):
    print("--- Entering Dev Control ---")
    try:
        app = build_dev_graph()
        res = app.invoke({'workflow': [], 'query': state['userQuery']})
        return {"response": f"Dev task completed. Output: {res.get('command_output', 'Done')}"}
    except Exception as e:
        print(f"Dev function error: {e}")
        return {"response": f"Dev function error: {str(e)}"}

def vision_function(state: JarvisState):
    print("--- Entering Vision Control ---")
    app = build_vision_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "Vision task completed")}

def productivity_function(state: JarvisState):
    print("--- Entering Productivity Control ---")
    app = build_productivity_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "Productivity task completed")}

def agentic_function(state: JarvisState):
    print("--- Entering Agentic Core ---")
    app = build_agentic_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "Agentic task completed")}

def privacy_function(state: JarvisState):
    print("--- Entering Privacy Shield ---")
    app = build_privacy_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "Privacy task completed")}

def computer_function(state: JarvisState):
    print("--- Entering Computer Control ---")
    app = build_computer_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result") or res.get("last_action", "Computer task completed")}

def memory_function(state: JarvisState):
    print("--- Entering Memory Mode ---")
    app = build_memory_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "Memory task completed")}

def integration_function(state: JarvisState):
    print("--- Entering Integration Hub ---")
    from subgraphs.integration_control import build_integration_graph
    app = build_integration_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']}) # Ensure IntegrationState matches
    return {"response": res.get("result", "Integration task completed")}

def os_control_function(state: JarvisState):
    print("--- Entering OS Control ---")
    from subgraphs.os_control import build_os_control_graph
    app = build_os_control_graph()
    res = app.invoke({'workflow': [], 'query': state['userQuery']})
    return {"response": res.get("result", "OS control task completed")}



def conversation_function(state: JarvisState):
    print("--- Entering Conversation Mode ---")
    query = state.get("userQuery")
    history = state.get("chat_history", [])
    
    messages = [
        {
            "role": "system",
            "content": "You are Jarvis, a helpful AI assistant. Engage in natural, concise conversation with the user."
        }
    ]
    messages.extend(history[-10:])
    messages.append({"role": "user", "content": query})
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages
        ).choices[0].message.content
        return {"response": response}
    except Exception as e:
        return {"response": f"Error in conversation: {e}"}


def mainGraph():
    graph = StateGraph(JarvisState)

    graph.add_node("take_user_input", take_user_input)
    graph.add_node("make_command", make_command)
    graph.add_node("router", router)
    graph.add_node("main_review", main_review)
    graph.add_node("app_function", app_function)
    graph.add_node("file_function", file_function)
    graph.add_node("web_function", web_function)
    graph.add_node("music_function", music_function)
    graph.add_node("dev_function", dev_function)
    graph.add_node("vision_function", vision_function)
    graph.add_node("productivity_function", productivity_function)
    graph.add_node("agentic_function", agentic_function)
    graph.add_node("privacy_function", privacy_function)
    graph.add_node("conversation_function", conversation_function)
    graph.add_node("computer_function", computer_function)
    graph.add_node("memory_function", memory_function)
    graph.add_node("integration_function", integration_function)
    graph.add_node("os_control_function", os_control_function)

    graph.add_edge(START, "take_user_input")
    graph.add_edge("take_user_input", "make_command")
    graph.add_edge("make_command", "router")
    graph.add_edge("app_function", "main_review")
    graph.add_edge("file_function", "main_review")
    graph.add_edge("web_function", "main_review")
    graph.add_edge("music_function", "main_review")
    graph.add_edge("dev_function", "main_review")
    graph.add_edge("vision_function", "main_review")
    graph.add_edge("productivity_function", "main_review")
    graph.add_edge("agentic_function", "main_review")
    graph.add_edge("privacy_function", "main_review")
    graph.add_edge("conversation_function", "main_review")
    graph.add_edge("computer_function", "main_review")
    graph.add_edge("memory_function", "main_review")
    graph.add_edge("integration_function", "main_review")
    graph.add_edge("os_control_function", "main_review")

    graph.add_edge("main_review", END)

    return graph.compile()
