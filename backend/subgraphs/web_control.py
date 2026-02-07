
import os
import ast
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing import Literal, Optional, TypedDict
from playwright.async_api import async_playwright, Browser, Page, Playwright
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import sys
import asyncio

load_dotenv()

class WebModuleInput(TypedDict, total=False):
    query: Optional[str]
    workflow: Optional[list[str]]
    context_results: Optional[dict[str, any]]
    browser: Optional[Browser]
    page: Optional[Page]
    playwright: Optional[Playwright]
    extra_params: Optional[dict] # For things like flight number, target currency etc.

# -------------------- COMMAND GENERATOR --------------------

def generate_commands(state: WebModuleInput):
    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a web automation agent.
    
    Available commands:
    - search_google
    - search_wikipedia
    - search_stackoverflow
    - search_news
    - search_youtube
    - search_image
    - search_shopping
    - fetch_page (requires full URL e.g. https://example.com)
    - extract_html
    - extract_links
    - track_price
    - track_flight
    - track_package
    - get_recipe
    - translate_text
    - travel_plan
    - stock_analysis
    
    User Query: {query}
    
    Output Format (JSON):
    {{
        "workflow": ["command1"],
        "search_term": "extracted_term",
        "extra_params": {{ "key": "value" }}
    }}
    
    IMPORTANT: For 'fetch_page', extracted 'search_term' must be a valid URL or domain.
    - If user says "go to github", search_term should be "github.com".
    - If user says "open youtube", search_term should be "youtube.com".
    - Remove verbs like "go to", "open", "visit" from the search_term.
    """
    
    try:
        resp = llm.invoke(prompt).content
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        data = ast.literal_eval(resp)
        workflow = data.get("workflow", [])
        search_term = data.get("search_term")
        extra = data.get("extra_params", {})
        
        if search_term:
            state['query'] = search_term
            return {"workflow": workflow, "query": search_term, "extra_params": extra}
            
        return {"workflow": workflow, "extra_params": extra}
    except:
        return {"workflow": []}

# -------------------- ROUTER --------------------

def router(state: WebModuleInput) -> Command[
    Literal[
        "search_google",
        "search_wikipedia",
        "search_stackoverflow",
        "search_news",
        "search_youtube",
        "search_image",
        "search_shopping",
        "fetch_page",
        "extract_html",
        "extract_links",
        "track_price",
        "track_flight",
        "track_package",
        "get_recipe",
        "translate_text",
        "travel_plan",
        "stock_analysis",
        "cleanup"
    ]
]:
    workflow = state.get("workflow", [])
    if not workflow:
        return Command(goto="cleanup")

    curr = workflow[0]
    remaining = workflow[1:]
    
    if curr in [
        "search_google", "search_wikipedia", "search_stackoverflow",
        "search_news", "search_youtube", "search_image", "search_shopping",
        "fetch_page", "extract_html", "extract_links"
    ]:
        return Command(goto=curr, update={"workflow": remaining})
    
    return Command(goto="cleanup")


# -------------------- INIT BROWSER --------------------

async def init_browser(state: WebModuleInput):
    # Ensure Windows uses Proactor loop for Playwright/Subprocesses
    if sys.platform == "win32":
        try:
            loop = asyncio.get_running_loop()
            print(f"DEBUG: init_browser running loop: {type(loop).__name__}")
        except RuntimeError:
            print("DEBUG: init_browser: No running loop yet")
            
        print(f"DEBUG: Current event loop policy: {type(asyncio.get_event_loop_policy()).__name__}")
        if isinstance(asyncio.get_event_loop_policy(), asyncio.WindowsSelectorEventLoopPolicy):
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            print(f"DEBUG: Updated event loop policy to: {type(asyncio.get_event_loop_policy()).__name__}")
    
    if state.get("browser") and state.get("page"):
        try:
            # Check if alive
            if not state['page'].is_closed() and state['browser'].is_connected():
                 return {} # All good
            elif state['page'].is_closed():
                 # Page closed, maybe browser open?
                 if state['browser'].is_connected():
                    new_page = await state['browser'].new_page()
                    return {"page": new_page}
        except:
            pass # Fall through to re-init

    p = await async_playwright().start()
    browser = await p.chromium.launch(headless=False)
    page = await browser.new_page()

    return {
        "browser": browser,
        "page": page,
        "playwright": p,
    }

# -------------------- HELPER --------------------
async def wait_for_user_close(page: Page):
    print("Action complete. Waiting for user to close the browser...")
    try:
        # Note: wait_for_event("close") might block indefinitely if user doesn't close.
        # But in local dev this is desired? 
        # For async, we await it.
        await page.wait_for_event("close", timeout=0)
    except Exception as e:
        print(f"Browser closed: {e}")

# -------------------- SEARCH FUNCTIONS --------------------

async def search_google(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "google": "Browser Closed",
        }
    }


async def search_youtube(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.youtube.com/results?search_query={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "youtube": "Browser Closed",
        }
    }


async def search_wikipedia(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://en.wikipedia.org/wiki/Special:Search?search={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "wikipedia": "Browser Closed",
        }
    }


async def search_stackoverflow(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://stackoverflow.com/search?q={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "stackoverflow": "Browser Closed",
        }
    }


async def search_news(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}&tbm=nws"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "news": "Browser Closed",
        }
    }


async def search_image(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}&tbm=isch"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "images": "Browser Closed",
        }
    }


async def search_shopping(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.amazon.in/s?k={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "shopping": "Browser Closed",
        }
    }


# -------------------- WEB SCRAPING --------------------

# -------------------- WEB SCRAPING --------------------

def clean_url(url: str) -> str:
    # Clean up common prefixes if present (fallback if LLM missed it)
    url = url.strip()
    lower_url = url.lower()
    for prefix in ["go to ", "open ", "visit "]:
        if lower_url.startswith(prefix):
            url = url[len(prefix):].strip()
            break
            
    if not url.startswith("http"):
        # Heuristic: if it looks like a domain without TLD (e.g. "github"), add .com
        if "." not in url and " " not in url:
            url = f"https://{url}.com"
        else:
            url = "https://" + url
    return url

async def fetch_page(state: WebModuleInput):
    page = state["page"]
    url = clean_url(state["query"])
        
    try:
        await page.goto(url, timeout=10000)
        content = await page.inner_text("body")
        return {
            "context_results": {
                **state.get("context_results", {}),
                "fetch_page": content[:5000], 
            }
        }
    except Exception as e:
        return {
            "context_results": {
                **state.get("context_results", {}),
                "fetch_page": f"Error: {e}",
            }
        }


async def extract_html(state: WebModuleInput):
    page = state["page"]
    content = await page.content()
    return {
        "context_results": {
            **state.get("context_results", {}),
            "html": content[:5000],
        }
    }


async def extract_links(state: WebModuleInput):
    page = state["page"]
    links = await page.eval_on_selector_all("a", "elements => elements.map(e => e.href)")
    return {
        "context_results": {
            **state.get("context_results", {}),
            "links": links[:50], 
        }
    }


async def track_price(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}+price&tbm=shop"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "price_check": "Browser Opened for Shopping",
        }
    }

async def track_flight(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/travel/flights?q={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "flight_check": "Browser Opened for Flights",
        }
    }

async def track_package(state: WebModuleInput):
    page = state["page"]
    query = state["query"]
    url = f"https://www.google.com/search?q=track+package+{query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "package_track": "Browser Opened for Package",
        }
    }

async def get_recipe(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}+recipe"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "recipe_search": "Browser Opened for Recipe",
        }
    }

async def translate_text(state: WebModuleInput):
    page = state["page"]
    # If query is "hello to spanish", heuristic extraction might be needed or just query
    query = state["query"].replace(" ", "+")
    url = f"https://translate.google.com/?text={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "translate": "Browser Opened for Translation",
        }
    }

async def travel_plan(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/travel/search?q={query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "travel": "Browser Opened for Travel",
        }
    }

async def stock_analysis(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/finance/quote/{query}"
    await page.goto(url)
    await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "stock": "Browser Opened for Stock",
        }
    }

# -------------------- CLEANUP --------------------

async def cleanup(state: WebModuleInput):
    page = state.get("page")
    browser = state.get("browser")
    p = state.get("playwright")

    if page:
        try:
            await page.close()
        except:
            pass
    if browser:
        try:
            await browser.close()
        except:
            pass
    if p:
        try:
            await p.stop()
        except:
            pass

    return {}


# -------------------- REVIEW --------------------

def review(state: WebModuleInput) -> Command[Literal["router", "cleanup"]]:
    if state.get("workflow"):
        return Command(goto="router")
    return Command(goto="cleanup")


# -------------------- GRAPH --------------------

def build_web_graph():
    graph = StateGraph(WebModuleInput)

    graph.add_node("init_browser", init_browser)
    graph.add_node("generate_commands", generate_commands)
    graph.add_node("router", router)
    graph.add_node("search_google", search_google)
    graph.add_node("search_youtube", search_youtube)
    graph.add_node("search_wikipedia", search_wikipedia)
    graph.add_node("search_stackoverflow", search_stackoverflow)
    graph.add_node("search_news", search_news)
    graph.add_node("search_image", search_image)
    graph.add_node("search_shopping", search_shopping)
    graph.add_node("fetch_page", fetch_page)
    graph.add_node("extract_html", extract_html)
    graph.add_node("extract_links", extract_links)
    graph.add_node("track_price", track_price)
    graph.add_node("track_flight", track_flight)
    graph.add_node("track_package", track_package)
    graph.add_node("get_recipe", get_recipe)
    graph.add_node("translate_text", translate_text)
    graph.add_node("travel_plan", travel_plan)
    graph.add_node("stock_analysis", stock_analysis)
    graph.add_node("review", review)
    graph.add_node("cleanup", cleanup)

    graph.add_edge(START, "init_browser")
    graph.add_edge("init_browser", "generate_commands")
    graph.add_edge("generate_commands", "router")

    for node in [
        "search_google",
        "search_youtube",
        "search_wikipedia",
        "search_stackoverflow",
        "search_news",
        "search_image",
        "search_shopping",
        "fetch_page",
        "extract_html",
        "extract_links",
        "track_price",
        "track_flight",
        "track_package",
        "get_recipe",
        "translate_text",
        "travel_plan",
        "stock_analysis"
    ]:
        graph.add_edge(node, "review")

    graph.add_edge("review", END)
    graph.add_edge("cleanup", END)

    return graph.compile()
