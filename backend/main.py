
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import TypedDict, Optional, Literal
from groq import Groq
import os
import ast
import json
from ability.listen import listen_from_microphone
from ability.speak import speak_text, stop_speaking
from dotenv import load_dotenv
from services.jarvis_persona import jarvis_persona
from services.environment_context import environment_context
from services.meta_cognition import meta_cognition
from safety_guard import security_protocol
from subgraphs.app_control import build_app_graph
from subgraphs.file_control import run_file_agent
from subgraphs.web_control import run_web_agent as run_web_agent_fn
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


async def make_command(state: JarvisState):
    # Stop any ongoing speech immediately when a new query arrives
    await stop_speaking()
    
    query = state.get('userQuery') or ""
    history = state.get('chat_history') or []
    context = state.get('agent_context') or ""
    
    if not query:
         return {"workflow": []}

    # ── Security Protocol Check ────────────────────────────────────
    sec_check = security_protocol.challenge_request(query)
    if not sec_check["is_safe"] and sec_check["threat_level"] and sec_check["threat_level"] >= 10:
        # CRITICAL threat — block and return security challenge as response
        print(f"[SECURITY] CRITICAL threat blocked: {query}")
        return {
            "workflow": [],
            "response": sec_check["challenge_message"],
            "task_plan": ["Security Protocol triggered — request blocked."]
        }

    # ── Meta-Cognition: Internal Monologue ─────────────────────────
    monologue = meta_cognition.run_internal_monologue(
        query=query,
        chat_history=history,
        agent_context=context,
        workflow=state.get('workflow') or []
    )
    monologue_text = monologue.get("monologue_text", "")

    # ── Build Persona-Enriched System Prompt ───────────────────────
    system_prompt = jarvis_persona.get_command_prompt(
        query=query,
        internal_monologue=monologue_text
    )

    # If security check returned a WARNING, prepend it as context
    security_note = ""
    if sec_check.get("challenge_message"):
        security_note = f"\n[Security Note]: {sec_check['reason']} — {sec_check['alternative']}"

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history[-6:])
    
    user_content = f"Current Query: {query}"
    if context:
        user_content += f"\n\nContext from previous steps:\n{context}"
    if security_note:
        user_content += security_note
        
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
        raw_workflow = data.get("workflow", [])
        workflow = []
        for item in raw_workflow:
            if isinstance(item, dict):
                workflow.append(item.get("function") or item.get("action") or str(item))
            elif isinstance(item, str):
                workflow.append(item.split("(")[0].strip())
                
        thought = data.get("thought", "")
        print(f"Plan: {thought}")
        print(f"Workflow: {workflow}")
        
        # Record action for meta-cognition self-correction
        meta_cognition.record_action_result(success=True, result=thought)
        
        # Update history
        new_history = history + [{"role": "user", "content": query}]

        return {
            "workflow": workflow,
            "chat_history": new_history,
            "task_plan": [thought]
        }
    except Exception as e:
        print(f"Router Error: {e}")
        meta_cognition.record_action_result(success=False, result=str(e))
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
    try:
        app = build_app_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "App task processed, Sir."}
        return {"response": res.get("result", "App task completed")}
    except Exception as e:
        return {"response": f"App control encountered an issue, Sir: {e}"}

async def file_function(state: JarvisState):
    print("--- Entering File Control ---")
    try:
        result = await run_file_agent(get_contextual_query(state))
        if not result:
            return {"response": "File task processed, Sir."}
        return {"response": result}
    except Exception as e:
        return {"response": f"File control encountered an issue, Sir: {e}"}

async def web_function(state: JarvisState):
    print("--- Entering Web Control ---")
    try:
        raw_query = state.get("userQuery") or ""
        result = await run_web_agent_fn(raw_query)
        if not result:
            return {"response": "Web task processed, Sir."}
        return {"response": result}
    except Exception as e:
        return {"response": f"Web control encountered an issue, Sir: {e}"}

def music_function(state: JarvisState):
    print("--- Entering Music Control ---")
    try:
        app = build_music_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Music task processed, Sir."}
        return {"response": res.get("result", "Music task completed")}
    except Exception as e:
        return {"response": f"Music control encountered an issue, Sir: {e}"}

def dev_function(state: JarvisState):
    print("--- Entering Dev Control ---")
    try:
        app = build_dev_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Developer task processed, Sir."}
        return {"response": f"Dev output: {res.get('command_output', 'Done')}"}
    except Exception as e:
        return {"response": f"Dev error, Sir: {str(e)}"}

def vision_function(state: JarvisState):
    print("--- Entering Vision Control ---")
    try:
        app = build_vision_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Vision task processed, Sir."}
        return {"response": res.get("result", "Vision task completed")}
    except Exception as e:
        return {"response": f"Vision control encountered an issue, Sir: {e}"}

def productivity_function(state: JarvisState):
    print("--- Entering Productivity Control ---")
    try:
        app = build_productivity_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Productivity task processed, Sir."}
        return {"response": res.get("result", "Productivity task completed")}
    except Exception as e:
        return {"response": f"Productivity control encountered an issue, Sir: {e}"}

def agentic_function(state: JarvisState):
    print("--- Entering Agentic Core ---")
    try:
        app = build_agentic_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Agentic task processed, Sir."}
        return {"response": res.get("result", "Agentic task completed")}
    except Exception as e:
        return {"response": f"Agentic core encountered an issue, Sir: {e}"}

def privacy_function(state: JarvisState):
    print("--- Entering Privacy Shield ---")
    try:
        app = build_privacy_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Privacy task processed, Sir."}
        return {"response": res.get("result", "Privacy task completed")}
    except Exception as e:
        return {"response": f"Privacy shield encountered an issue, Sir: {e}"}

def computer_function(state: JarvisState):
    print("--- Entering Computer Control ---")
    try:
        app = build_computer_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Computer task processed, Sir."}
        return {"response": res.get("result") or res.get("last_action", "Computer task completed")}
    except Exception as e:
        return {"response": f"Computer control encountered an issue, Sir: {e}"}

def memory_function(state: JarvisState):
    print("--- Entering Memory Mode ---")
    try:
        app = build_memory_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)})
        if res is None: return {"response": "Memory task processed, Sir."}
        return {"response": res.get("result", "Memory task completed")}
    except Exception as e:
        return {"response": f"Memory mode encountered an issue, Sir: {e}"}

def integration_function(state: JarvisState):
    print("--- Entering Integration Hub ---")
    try:
        from subgraphs.integration_control import build_integration_graph
        app = build_integration_graph()
        res = app.invoke({'workflow': [], 'query': get_contextual_query(state)}) 
        if res is None: return {"response": "Integration task processed, Sir."}
        return {"response": res.get("result", "Integration task completed")}
    except Exception as e:
        return {"response": f"Integration hub encountered an issue, Sir: {e}"}

def os_control_function(state: JarvisState):
    print("--- Entering OS Control ---")
    try:
        from subgraphs.os_control import build_os_control_graph
        app = build_os_control_graph()
        res = app.invoke({'workflow': [], 'query': state.get('userQuery') or ""})
        if res is None: return {"response": "OS control task processed, Sir."}
        return {"response": res.get("result", "OS control task completed")}
    except Exception as e:
        return {"response": f"OS control encountered an issue, Sir: {e}"}

def alarm_function(state: JarvisState):
    print("--- Entering Alarm Control ---")
    from subgraphs.alarm_control import build_alarm_graph
    app = build_alarm_graph()
    res = app.invoke({'workflow': [], 'query': state.get('userQuery') or ""})
    return {"response": res.get("result", "Alarm task completed")}



async def summary_function(state: JarvisState):
    print("--- Generating Final Summary ---")
    query = state.get("userQuery")
    context = state.get("agent_context", "")
    print(f"DEBUG: summary_function context length: {len(context)}")
    
    if not context:
        response = "The task has been processed, Sir. No specific findings to report. Will there be anything else?"
        await speak_text(response)
        return {"response": response}

    # ── Get environment context for grounded response ──────────────
    env_ctx = environment_context.get_context_string()

    # ── Build persona-enriched summary prompt ──────────────────────
    summary_prompt = jarvis_persona.get_summary_prompt(
        query=query,
        context=context,
        environment_context=env_ctx
    )

    # ── Generate anticipatory follow-up ────────────────────────────
    anticipatory = jarvis_persona.generate_anticipatory_suffix(
        task_type="summary",
        context=context
    )
    
    full_prompt = summary_prompt
    if anticipatory:
        full_prompt += f"\n\nAfter your summary, naturally suggest this follow-up: {anticipatory}"

    # ── Sandbox Evolution: check for capability gaps ───────────────
    try:
        from services.sandbox_evolution import sandbox_evolution
        gap = sandbox_evolution.detect_capability_gap(query, context)
        if gap and gap.get("jarvis_message"):
            full_prompt += f"\n\nAlso mention: {gap['jarvis_message']}"
    except Exception:
        pass
    
    try:
        try:
             response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "system", "content": jarvis_persona.get_system_prompt(environment_context=env_ctx)},
                        {"role": "user", "content": full_prompt}]
            ).choices[0].message.content
        except Exception as groq_err:
             if "rate_limit" in str(groq_err).lower() or "limit reached" in str(groq_err).lower():
                 print("DEBUG: Summary function rate limit, using fallback model.")
                 response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[{"role": "system", "content": jarvis_persona.get_system_prompt(environment_context=env_ctx)},
                            {"role": "user", "content": full_prompt}]
                ).choices[0].message.content
             else:
                 raise groq_err
        
        print(f"DEBUG: Generated summary: {response[:50]}...")
        if not response:
            response = "Task processed, Sir, though I was unable to generate a detailed summary. Shall I try again?"
        
        # ── Speak the response aloud ──────────────────────────────
        await speak_text(response)
            
        return {"response": response}
    except Exception as e:
        print(f"DEBUG: Summary production error: {e}")
        error_response = f"Task completed, Sir, but I encountered a complication generating the summary: {e}"
        await speak_text(error_response)
        return {"response": error_response}

async def conversation_function(state: JarvisState):
    print("--- Entering Conversation Mode ---")
    query = state.get("userQuery")
    history = state.get("chat_history", [])

    # ── Environment context for grounded conversation ──────────────
    env_ctx = environment_context.get_context_string()

    # ── Meta-cognition for conversational awareness ────────────────
    monologue = meta_cognition.run_internal_monologue(
        query=query,
        chat_history=history
    )
    monologue_text = monologue.get("monologue_text", "")

    # ── Build persona conversation prompt ──────────────────────────
    system_prompt = jarvis_persona.get_conversation_prompt(
        environment_context=env_ctx,
        internal_monologue=monologue_text
    )
    
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history[-10:])
    messages.append({"role": "user", "content": query})
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages
        ).choices[0].message.content
        
        # ── Speak the response aloud ──────────────────────────────
        await speak_text(response)
        
        return {"response": response}
    except Exception as e:
        error_response = f"I seem to have encountered a processing anomaly, Sir: {e}"
        await speak_text(error_response)
        return {"response": error_response}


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
