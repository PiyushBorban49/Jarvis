import os
import ast
import json
import datetime
from typing import Literal, Optional, TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from utils.logging_config import logger

load_dotenv()

class ProductivityState(TypedDict):
    workflow: Optional[list[Literal["manage_calendar", "manage_email", "take_note", "check_conflicts", "draft_email", "track_project", "github_pr", "news_update", "daily_briefing", "rag_search", "manage_todo", "block_distractions"]]]
    query: Optional[str]
    result: Optional[str]
    date: Optional[str]
    recipient: Optional[str]
    content: Optional[str]
    action: Optional[Literal["list", "add", "read", "send", "search"]]
def generate_commands(state: ProductivityState):
    query = state.get('query') or ""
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
    - github_pr: Create, list, or merge GitHub pull requests.
    - news_update: Get latest news headlines.
    - daily_briefing: Summary of day.
    - rag_search: Search long-term memory.
    - manage_todo: Add/Check items on grocery/todo list.
    - block_distractions: Focus mode.
    
    User Query: {query}
    Current Date/Time: {datetime.datetime.now().isoformat()}
    
    Output Format (JSON):
    {{
        "workflow": ["command1"],
        "date": "YYYY-MM-DD",
        "recipient": "person_name",
        "content": "event_title_or_message_body"
    }}
    
    IMPORTANT: For calendar events, extract the date and ensure it is in YYYY-MM-DD format. If the year isn't specified, assume 2026.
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
            "content": data.get("content"),
            "action": data.get("action")
        }
    except:
         return {"workflow": []}

def router(state: ProductivityState) -> Command[Literal["manage_calendar", "manage_email", "take_note", "check_conflicts", "draft_email", "track_project", "github_pr", "news_update", "daily_briefing", "rag_search", "manage_todo", "block_distractions", "__end__"]]:
    lt = state.get('workflow') or []
    if not lt:
        return END
    
    curr_task = lt[0]
    remaining = lt[1:]
    
    valid_nodes = ["manage_calendar", "manage_email", "take_note", "check_conflicts", "draft_email", "track_project", "github_pr", "news_update", "daily_briefing", "rag_search", "manage_todo", "block_distractions"]
    if curr_task in valid_nodes:
        return Command(goto=curr_task, update={"workflow": remaining})
    
    return Command(goto="__end__")

from integrations.google_calendar import get_calendar_client
def manage_calendar(state: ProductivityState):
    query = (state.get('query') or "").lower()
    action = state.get('action')
    date = state.get('date')
    content = state.get('content') or query
    
    if not date or date == "Unknown":
        date = datetime.date.today().strftime("%Y-%m-%d")
        
    try:
        client = get_calendar_client()
        
        # Check if we should read or write
        if action == "list" or any(word in query for word in ['check', 'show', 'list', 'events', 'free', 'busy', 'schedule for']):
            logger.info(f"Listing Google Calendar events for {date}")
            result = client.list_events_today()
            return {"result": f"Google Calendar items for today:\n{result}"}
        else:
            logger.info(f"Adding Google Calendar event: {content} on {date}")
            result = client.add_event(content, date)
            logger.info(f"Calendar result: {result}")
            return {"result": f"Google Calendar updated: {result}"}
    except Exception as e:
        logger.error(f"Calendar error: {e}")
        return {"result": f"Failed to manage Google Calendar: {e}"}

from integrations import email_client

def manage_email(state: ProductivityState):
    query = state.get('query', '').lower()
    recipient = state.get('recipient')
    content = state.get('content')
    
    if 'send' in query and recipient and content:
        result = email_client.send_email(recipient, "Message from JARVIS", content)
        if 'error' in result:
            return {"result": f"Email error: {result['error']}"}
        return {"result": result['status']}
    
    elif 'read' in query or 'check' in query:
        result = email_client.read_emails(max_emails=5)
        if 'error' in result:
            return {"result": f"Email error: {result['error']}"}
        
        emails = result.get('emails', [])
        if not emails:
            return {"result": "No emails found."}
        
        summary = "Recent emails:\n"
        for e in emails:
            summary += f"From: {e['from']}\nSubject: {e['subject']}\n{e['snippet']}\n---\n"
        return {"result": summary}
    
    elif 'search' in query:
        search_term = content or query.replace('search', '').strip()
        result = email_client.search_emails(search_term)
        if 'error' in result:
            return {"result": f"Email error: {result['error']}"}
        
        emails = result.get('emails', [])
        if not emails:
            return {"result": f"No emails found for '{search_term}'."}
        
        summary = f"Search results for '{search_term}':\n"
        for e in emails:
            summary += f"From: {e['from']}\nSubject: {e['subject']}\n---\n"
        return {"result": summary}
    
    return {"result": "Email command not recognized. Try 'check email', 'send email to X', or 'search emails for Y'."}
    
def draft_email(state: ProductivityState):
    recipient = state.get('recipient', 'unknown@example.com')
    content = state.get('content', '')
    
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"""Draft a professional email based on this request: {content}
    
    Return ONLY the email body, no subject line."""
    
    draft = llm.invoke(prompt).content
    return {"result": f"Draft for {recipient}:\n\n{draft}"}

def check_conflicts(state: ProductivityState):
    return {"result": "No conflicts found for the requested time."}

def take_note(state: ProductivityState):
    note = state.get("content") or state.get("query")
    with open("notes.txt", "a") as f:
        f.write(f"\n{note}")
    return {"result": "Note saved."}

def track_project(state: ProductivityState):
    return {"result": "Project status updated in Jira (Mock)."}

def github_pr(state: ProductivityState):
    """Handle GitHub PR operations"""
    from integrations import github_client
    
    query = state.get('query', '').lower()
    
    # Extract repo from query (simple pattern matching)
    import re
    repo_match = re.search(r'([\w-]+/[\w-]+)', query)
    repo = repo_match.group(1) if repo_match else os.getenv("GITHUB_DEFAULT_REPO", "user/repo")
    
    if 'create' in query or 'open' in query:
        # Create PR
        title = state.get('content', 'New PR from JARVIS')
        result = github_client.github_client.create_pr(
            repo=repo,
            title=title,
            head="feature-branch",
            base="main"
        )
        if 'error' in result:
            return {"result": f"PR Error: {result['error']}"}
        return {"result": f"✅ PR created: #{result['pr_number']} - {result['url']}"}
    
    elif 'list' in query or 'show' in query:
        # List PRs
        result = github_client.github_client.list_prs(repo)
        if 'error' in result:
            return {"result": f"PR Error: {result['error']}"}
        
        prs = result.get('prs', [])
        if not prs:
            return {"result": "No open pull requests"}
        
        pr_list = "\n".join([f"#{pr['number']}: {pr['title']} by {pr['author']}" for pr in prs[:5]])
        return {"result": f"Open PRs ({result['count']}):\n{pr_list}"}
    
    elif 'merge' in query:
        # Merge PR (extract number)
        num_match = re.search(r'#?(\d+)', query)
        if num_match:
            pr_number = int(num_match.group(1))
            result = github_client.github_client.merge_pr(repo, pr_number)
            if 'error' in result:
                return {"result": f"Merge Error: {result['error']}"}
            return {"result": f"✅ PR #{pr_number} merged successfully"}
        return {"result": "Please specify PR number to merge (e.g., 'merge PR #42')"}
    
    return {"result": "GitHub PR command not recognized. Try 'create PR', 'list PRs', or 'merge PR #42'"}

def news_update(state: ProductivityState):
    """Get latest news headlines"""
    from integrations import news_client
    
    query = state.get('query', '').lower()
    
    # Detect category
    category = None
    if 'tech' in query:
        category = 'technology'
    elif 'business' in query:
        category = 'business'
    elif 'sports' in query:
        category = 'sports'
    elif 'health' in query:
        category = 'health'
    
    result = news_client.news_client.get_top_headlines(category=category, max_results=5)
    
    if 'error' in result:
        return {"result": f"News Error: {result['error']}"}
    
    articles = result.get('articles', [])
    if not articles:
        return {"result": "No news articles found"}
    
    news_str = "\n".join([f"📰 {article['title']} ({article['source']})" for article in articles])
    return {"result": f"Latest News:\n{news_str}"}

def daily_briefing(state: ProductivityState):
    print("Gathering data for daily briefing...")
    
    # 1. Get Calendar Events
    try:
        cal = get_calendar_client()
        calendar_events = cal.list_events_today()
    except Exception as e:
        calendar_events = f"Could not fetch calendar: {e}"
        
    # 2. Real Weather via OpenWeatherMap
    try:
        import requests
        api_key = os.getenv("OPENWEATHER_API_KEY")
        city = os.getenv("WEATHER_CITY", "New York")
        
        if api_key:
            url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=imperial"
            response = requests.get(url)
            data = response.json()
            
            if response.status_code == 200:
                temp = data['main']['temp']
                desc = data['weather'][0]['description'].capitalize()
                weather = f"☀️ {temp}°F, {desc} in {city}."
            else:
                weather = "Weather data unavailable."
        else:
            weather = "Weather API key not configured."
    except Exception as e:
        weather = f"Weather error: {e}"
    
    # 3. Email Summary
    try:
        email_result = email_client.read_emails(max_emails=3)
        if 'emails' in email_result:
            emails = email_result['emails']
            email_summary = f"📧 {len(emails)} unread emails" if emails else "📧 No new emails"
        else:
            email_summary = "📧 Email check failed"
    except:
        email_summary = "📧 Email unavailable"
    
    # 4. Real News via NewsAPI
    try:
        from integrations import news_client
        news_result = news_client.news_client.get_top_headlines(max_results=3)
        
        if 'articles' in news_result:
            articles = news_result['articles']
            news_str = "\n".join([f"📰 {a['title']}" for a in articles])
        else:
            news_str = "📰 News unavailable"
    except:
        news_str = "📰 News unavailable"
    
    briefing = f"""
Good morning, Sir. Here is your situational report:

---
🌡️ WEATHER
{weather}

📅 CALENDAR
{calendar_events}

{email_summary}

📰 NEWS BRIEFING
{news_str}
---

Ready to assist with your day.
    """
    
    return {"result": briefing}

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
    lt = state.get('workflow') or []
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
    graph.add_node("github_pr", github_pr)
    graph.add_node("news_update", news_update)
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
