
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import TypedDict, Optional, Literal
from groq import Groq
import os
import ast
import json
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
from subgraphs.alarm_control import build_alarm_graph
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
        "os_control_function",
        "alarm_function",
        "summary_function"
    ]]]
    response: Optional[str]
    agent_context: Optional[str] # Cumulative knowledge from the current task execution
    task_plan: Optional[list[str]] # Detailed reasoning steps


def take_user_input(state: JarvisState):
    if state.get('userQuery'):
        print(f"Processing Text Input: {state['userQuery']}")
        return {'userQuery': state['userQuery']} 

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
    query = state.get('userQuery') or ""
    history = state.get('chat_history') or []
    context = state.get('agent_context') or ""
    
    if not query:
         return {"workflow": []}

    system_prompt = """
    You are Jarvis, a highly intelligent AI assistant. 
    Your goal is to solve the user's request by selecting the correct sequence of specialized function calls.
    
    Functions available:
    - app_function: For OS controls, apps, volume, settings.
    - file_function: For "create file", "write to file", "delete file", "read file", "make folder".
    - web_function: For any browser-based tasks: "search Google/Amazon", "open website", "extract data from web", "login to site".
    - music_function: For music, songs, Spotify, playlists, playback controls (play/pause/next).
    - developer_function: For "init project", "git commands", "pip install", "bash/shell commands".
    - vision_function: For "look at screen", "analyze image", "webcam".
    - productivity_function: For "email", "linear", "calendar", "notes".
    - computer_function: For physical controls: "mouse click", "keyboard type", "press keys". Use this rarely, prefer web_function for websites.
    - integration_function: For messaging apps like "whatsapp", "slack", "telegram".
    - alarm_function: For "set alarm", "set timer", "list alarms".
    - memory_function: For "remember this", "recall info", "search history".
    - privacy_function: For "audit logs", "incognito mode", "clear history".
    - conversation_function: ONLY if no other function is needed and you just want to talk.

    Query: Research Mars and save to Mars.txt
    Output: {"thought": "I need to search for Mars info and then write it to a file.", "workflow": ["web_function", "file_function"]}

    Query: {query}
    
    Return ONLY JSON with "thought" and "workflow".
    """


    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history[-6:])
    
    user_content = f"Current Query: {query}"
    if context:
        user_content += f"\n\nContext from previous steps:\n{context}"
        
    messages.append({"role": "user", "content": user_content})

    try:
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                response_format={"type": "json_object"}
            ).choices[0].message.content
        except Exception as groq_err:
            if "rate_limit" in str(groq_err).lower() or "limit reached" in str(groq_err).lower():
                print("Rate limit hit, falling back to llama-3.1-8b-instant")
                response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=messages,
                    response_format={"type": "json_object"}
                ).choices[0].message.content
            else:
                raise groq_err
        
        content = response.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
            
        if "{" in content and "}" in content:
            content = content[content.find("{"):content.rfind("}")+1]
            
        data = json.loads(content)
        workflow = data.get("workflow", [])
        thought = data.get("thought", "")
        print(f"Plan: {thought}")
        print(f"Workflow: {workflow}")
        
        # Update history
        new_history = history + [{"role": "user", "content": query}]

        return {
            "workflow": workflow,
            "chat_history": new_history,
            "task_plan": [thought]
        }
    except Exception as e:
        print(f"Router Error: {e}")
        return {"workflow": ["conversation_function"]}


def router(state: JarvisState) -> Command[
    Literal[
        "app_function", "file_function", "web_function", "music_function", 
        "dev_function", "vision_function", "productivity_function",
        "agentic_function", "privacy_function", "conversation_function", 
        "computer_function", "memory_function", "integration_function", "os_control_function", "alarm_function", "__end__"
    ]
]:
    workflow = state.get("workflow", [])
    if not workflow:
        return Command(goto="__end__")

    func = workflow[0]
    return Command(goto=func)


def main_review(state: JarvisState) -> Command[Literal["router", "__end__"]]:
    workflow = state.get("workflow") or []
    history = state.get("chat_history") or []
    response = state.get("response")
    query = state.get("userQuery") or ""

    if response:
        print(f"DEBUG: main_review saw response: {str(response)}")
        history.append({"role": "assistant", "content": str(response)})
        # Update agent_context for current multi-step task
        current_context = state.get("agent_context", "")
        new_context = f"{current_context}\n[Step {len(history)} Result]: {response}"
        
        # Auto-index interaction for long-term memory
        try:
            from services.memory_service import memory_service
            memory_service.index_interaction(query, response)
        except Exception as e:
            print(f"Memory Indexing Error: {e}")
            
        # IMPORTANT: Pop the finished task before routing back
        if workflow:
            workflow.pop(0)
            
        if workflow:
            print(f"DEBUG: Routing back to router with {len(workflow)} tasks remaining.")
            return Command(goto="router", update={"chat_history": history, "response": None, "agent_context": new_context, "workflow": workflow})
        else:
            print(f"DEBUG: No more tasks, routing to summary_function.")
            return Command(goto="summary_function", update={"chat_history": history, "response": None, "agent_context": new_context})

    if not workflow:
         print("DEBUG: No workflow and no response, ending.")
         return Command(goto="__end__", update={"chat_history": history, "response": None})
         
    print(f"DEBUG: Popping task and continuing. Remaining: {len(workflow)-1}")
    workflow.pop(0) 
    
    if workflow:
        return Command(goto="router", update={"workflow": workflow, "chat_history": history, "response": None})
    else:
        return Command(goto="__end__", update={"chat_history": history, "response": None})


# --- HELPER FOR COMPLEX REASONING ---
def get_contextual_query(state: JarvisState):
    query = state.get("userQuery") or ""
    context = state.get("agent_context", "")
    if context:
        return f"User Task: {query}\n\nPrevious Progress/Context:\n{context}\n\nPlease proceed with the next step based on this context."
    return query

def app_function(state: JarvisState):
    print("--- Entering App Control ---")
    app = build_app_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "App task completed")}

def file_function(state: JarvisState):
    print("--- Entering File Control ---")
    app = build_file_graph()
    res = app.invoke({'command': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "File task completed")}

async def web_function(state: JarvisState):
    print("--- Entering Web Control ---")
    app = build_web_graph()
    res = await app.ainvoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": f"Web task complete. Data extracted: {res.get('context_results', 'No results')}"}

def music_function(state: JarvisState):
    print("--- Entering Music Control ---")
    app = build_music_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "Music task completed")}

def dev_function(state: JarvisState):
    print("--- Entering Dev Control ---")
    try:
        app = build_dev_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        return {"response": f"Dev output: {res.get('command_output', 'Done')}"}
    except Exception as e:
        return {"response": f"Dev error: {str(e)}"}

def vision_function(state: JarvisState):
    print("--- Entering Vision Control ---")
    app = build_vision_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "Vision task completed")}

def productivity_function(state: JarvisState):
    print("--- Entering Productivity Control ---")
    app = build_productivity_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "Productivity task completed")}

def agentic_function(state: JarvisState):
    print("--- Entering Agentic Core ---")
    app = build_agentic_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "Agentic task completed")}

def privacy_function(state: JarvisState):
    print("--- Entering Privacy Shield ---")
    app = build_privacy_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "Privacy task completed")}

def computer_function(state: JarvisState):
    print("--- Entering Computer Control ---")
    app = build_computer_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result") or res.get("last_action", "Computer task completed")}

def memory_function(state: JarvisState):
    print("--- Entering Memory Mode ---")
    app = build_memory_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
    return {"response": res.get("result", "Memory task completed")}

def integration_function(state: JarvisState):
    print("--- Entering Integration Hub ---")
    from subgraphs.integration_control import build_integration_graph
    app = build_integration_graph()
    res = app.invoke({'workflow': [], 'query': get_contextual_query(state)}) 
    return {"response": res.get("result", "Integration task completed")}

def os_control_function(state: JarvisState):
    print("--- Entering OS Control ---")
    from subgraphs.os_control import build_os_control_graph
    app = build_os_control_graph()
    res = app.invoke({'workflow': [], 'query': state.get('userQuery') or ""})
    return {"response": res.get("result", "OS control task completed")}

def alarm_function(state: JarvisState):
    print("--- Entering Alarm Control ---")
    from subgraphs.alarm_control import build_alarm_graph
    app = build_alarm_graph()
    res = app.invoke({'workflow': [], 'query': state.get('userQuery') or ""})
    return {"response": res.get("result", "Alarm task completed")}



def summary_function(state: JarvisState):
    print("--- Generating Final Summary ---")
    query = state.get("userQuery")
    context = state.get("agent_context", "")
    print(f"DEBUG: summary_function context length: {len(context)}")
    
    if not context:
        return {"response": "I have completed the task, but I have no specific findings to report. How else can I help you?"}

    prompt = f"""
    You are Jarvis. You have just completed a complex multi-step task for the user.
    Original Task: {query}
    
    Execution History/Context:
    {context}
    
    Provide a professional, concise, and helpful final summary of everything you've done. 
    If you successfully completed the task, report the outcomes clearly (e.g., items added to cart, messages sent, reminders set).
    If any part failed, explain why and what the current status is.
    Speak in your characteristic Jarvis style.
    """
    
    try:
        try:
             response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "system", "content": "You are Jarvis, a professional and highly capable AI assistant."},
                        {"role": "user", "content": prompt}]
            ).choices[0].message.content
        except Exception as groq_err:
             if "rate_limit" in str(groq_err).lower() or "limit reached" in str(groq_err).lower():
                 print("DEBUG: Summary function rate limit, using fallback model.")
                 response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[{"role": "system", "content": "You are Jarvis, a professional and highly capable AI assistant."},
                            {"role": "user", "content": prompt}]
                ).choices[0].message.content
             else:
                 raise groq_err
        
        print(f"DEBUG: Generated summary: {response[:50]}...")
        if not response:
            response = "I have finished processing your request, but I was unable to generate a summary. Please let me know if you need anything else."
            
        return {"response": response}
    except Exception as e:
        print(f"DEBUG: Summary production error: {e}")
        return {"response": f"Task completed, but I encountered an error generating the final summary: {e}"}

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
    graph.add_node("alarm_function", alarm_function)
    graph.add_node("summary_function", summary_function)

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
    graph.add_edge("alarm_function", "main_review")
    graph.add_edge("summary_function", END)

    graph.add_edge("main_review", END)

    return graph.compile()
