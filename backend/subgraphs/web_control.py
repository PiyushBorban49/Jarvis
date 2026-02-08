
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
import json # Added import for json
import base64

load_dotenv()

class WebModuleInput(TypedDict, total=False):
    query: Optional[str]
    workflow: Optional[list[str]]
    context_results: Optional[dict]
    steps_data: Optional[list[dict]]  # New field: List of params for each step
    browser: Optional[Browser]
    page: Optional[Page]
    playwright: Optional[Playwright]
    extra_params: Optional[dict] # For things like flight number, target currency etc.
    action_history: Optional[list[dict]]  # Track actions in agentic mode
    agentic_goal: Optional[str]  # High-level goal for agentic mode

# -------------------- COMMAND GENERATOR --------------------

def generate_commands(state: WebModuleInput):
    # If workflow is already provided (e.g. for testing), use it and skip LLM
    if state.get("workflow"):
        print(f"DEBUG: Using provided workflow: {state['workflow']}")
        return {}

    query = state.get('query')
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    
    prompt = f"""
    You are a web automation agent.
    
    Available commands:
    - agentic_web (USE THIS for complex multi-step tasks like shopping, forms, logins)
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
    - click_element (requires selector)
    - type_text (requires selector and text)
    - press_key (requires key e.g. "Enter")
    - scroll (optional direction "up" or "down")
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
        "workflow": ["command1", "command2"],
        "steps_data": [
             {{ "query": "search_term_for_cmd1" }},
             {{ "extra_params": {{ "selector": "selector_for_cmd2" }} }}
        ]
    }}
    
    DECISION RULES:
    - If task involves "buy", "add to cart", "login", "fill form", "sign up" → use ["agentic_web"]
    - If task is simple navigation/search → use specific commands
    - agentic_web uses AI vision to handle complex workflows automatically
    
    IMPORTANT: 
    - For 'fetch_page', steps_data item should be {{ "query": "url" }}.
    - For 'agentic_web', steps_data should be [{{ "agentic_goal": "detailed goal description" }}]
    - If user says "go to github", search_term should be "github.com".
    
    EXAMPLES:
    - "Search Amazon for Xbox and add to cart" → {{"workflow": ["agentic_web"], "steps_data": [{{"agentic_goal": "Search Amazon for Xbox and add to cart"}}]}}
    - "Go to GitHub" → {{"workflow": ["fetch_page"], "steps_data": [{{"query": "github.com"}}]}}
    """
    
    try:
        resp = llm.invoke(prompt).content
        if "```" in resp:
            resp = resp.split("```")[1].strip()
            if resp.startswith("json"):
                resp = resp[4:]
        
        data = json.loads(resp.strip())
        workflow = data.get("workflow", [])
        
        # Legacy support: if LLM provides 'search_term' or 'extra_params' at top level
        # but 'steps_data' is missing, construct steps_data?
        # Better to just use what we get.
        
        steps_data = data.get("steps_data", [])
        # Fallback if LLM forgets steps_data but provides legacy top-level fields
        if not steps_data and workflow:
             # Just one step?
             legacy_params = {}
             if "search_term" in data: legacy_params["query"] = data["search_term"]
             if "extra_params" in data: legacy_params["extra_params"] = data["extra_params"]
             # Apply to first step
             steps_data = [legacy_params] + [{}] * (len(workflow) - 1)

        return {"workflow": workflow, "steps_data": steps_data}
    except Exception as e:
        print(f"Error generating commands: {e}")
        return {"workflow": [], "context_results": {"error": str(e)}}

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
        "click_element",
        "type_text",
        "press_key",
        "scroll",
        "track_price",
        "track_flight",
        "track_package",
        "get_recipe",
        "translate_text",
        "travel_plan",
        "stock_analysis",
        "agentic_web_loop",
        "cleanup"
    ]
]:
    workflow = state.get("workflow", [])
    if not workflow:
        return Command(goto="cleanup")

    curr = workflow[0]
    remaining = workflow[1:]
    
    # Handle per-step parameters
    steps_data = state.get("steps_data", [])
    updates = {"workflow": remaining}
    
    if steps_data and len(steps_data) > 0:
        # Pop the first params dict for this step
        curr_params = steps_data[0]
        remaining_params = steps_data[1:]
        updates["steps_data"] = remaining_params
        
        # Merge params into state (e.g., query, extra_params, agentic_goal)
        updates.update(curr_params)
        print(f"DEBUG: Router applying params for {curr}: {curr_params}")
    
    # Map agentic_web to agentic_web_loop node
    if curr == "agentic_web":
        return Command(goto="agentic_web_loop", update=updates)

    if curr in [
        "search_google", "search_wikipedia", "search_stackoverflow",
        "search_news", "search_youtube", "search_image", "search_shopping",
        "fetch_page", "extract_html", "extract_links",
        "click_element", "type_text", "press_key", "scroll",
        "track_price", "track_flight", "track_package",
        "get_recipe", "translate_text", "travel_plan", "stock_analysis"
    ]:
        return Command(goto=curr, update=updates)
    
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

    # Create a persistent user data directory
    user_data_dir = os.path.join(os.getcwd(), "backend", "browser_data")
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir, exist_ok=True)

    print(f"DEBUG: Launching persistent browser with data dir: {user_data_dir}")
    
    p = await async_playwright().start()
    
    # Launch persistent context
    # Note: launch_persistent_context returns a BrowserContext, not a Browser.
    # But for our purposes, we can store it in 'browser' key or treat it similar.
    # The 'browser' key in WebModuleInput is typed as Optional[Browser], but Python is duck-typed at runtime.
    # We should just ensure we close it correctly.
    
    try:
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,
            args=["--disable-blink-features=AutomationControlled"] # Optional: helps avoid detection
        )
        
        # Get the default page or create new
        if len(browser.pages) > 0:
            page = browser.pages[0]
        else:
            page = await browser.new_page()
            
    except Exception as e:
        print(f"Error launching persistent context: {e}")
        # Fallback to non-persistent if file lock or other issue
        print("Falling back to non-persistent browser...")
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
    if not state.get("workflow"):
        await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "google": "Search Completed",
        }
    }


async def search_youtube(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.youtube.com/results?search_query={query}"
    await page.goto(url)
    if not state.get("workflow"):
        await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "youtube": "Search Completed",
        }
    }


async def search_wikipedia(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://en.wikipedia.org/wiki/Special:Search?search={query}"
    await page.goto(url)
    if not state.get("workflow"):
        await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "wikipedia": "Search Completed",
        }
    }


async def search_stackoverflow(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://stackoverflow.com/search?q={query}"
    await page.goto(url)
    if not state.get("workflow"):
        await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "stackoverflow": "Search Completed",
        }
    }


async def search_news(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}&tbm=nws"
    await page.goto(url)
    if not state.get("workflow"):
        await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "news": "Search Completed",
        }
    }


async def search_image(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}&tbm=isch"
    await page.goto(url)
    if not state.get("workflow"):
        await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "images": "Search Completed",
        }
    }


async def search_shopping(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.amazon.in/s?k={query}"
    await page.goto(url)
    if not state.get("workflow"):
        await wait_for_user_close(page)
    return {
        "context_results": {
            **state.get("context_results", {}),
            "shopping": "Search Completed",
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


async def click_element(state: WebModuleInput):
    page = state["page"]
    params = state.get("extra_params", {})
    selector = params.get("selector")
    
    if not selector:
        return {"context_results": {**state.get("context_results", {}), "error": "Click failed: No selector provided"}}
    
    # Support text-based selectors (e.g., "text=Add to Cart")
    if selector.startswith("text="):
        target_text = selector[5:]  # Remove "text=" prefix
        strategies = [
            f"text={target_text}",  # Exact match
            f"text=/{target_text}/i",  # Case-insensitive
            f"button:has-text('{target_text}')",
            f"a:has-text('{target_text}')",
            f"[aria-label*='{target_text}' i]",
            f"*:has-text('{target_text}')",  # Any element
        ]
    else:
        # CSS selector - try as-is with fallbacks
        strategies = [selector]
    
    # Try each strategy with timeout
    for strategy in strategies:
        try:
            await page.wait_for_selector(strategy, timeout=3000, state="visible")
            await page.click(strategy)
            # Wait for potential navigation
            try:
                await page.wait_for_load_state("networkidle", timeout=2000)
            except:
                pass  # Page might not navigate
            
            return {
                "context_results": {
                    **state.get("context_results", {}),
                    "action": f"Clicked element: {selector} (using {strategy})",
                }
            }
        except Exception as e:
            continue  # Try next strategy
    
    # All strategies failed
    return {
        "context_results": {
            **state.get("context_results", {}),
            "error": f"Click failed for {selector}: Element not found with any strategy",
        }
    }


async def type_text(state: WebModuleInput):
    page = state["page"]
    params = state.get("extra_params", {})
    selector = params.get("selector")
    text = params.get("text")
    
    if not selector or not text:
        return {"context_results": {**state.get("context_results", {}), "error": "Type failed: Missing selector or text"}}
        
    try:
        await page.wait_for_selector(selector, timeout=5000)
        await page.fill(selector, text)
        return {
            "context_results": {
                **state.get("context_results", {}),
                "action": f"Typed '{text}' into {selector}",
            }
        }
    except Exception as e:
        return {
            "context_results": {
                **state.get("context_results", {}),
                "error": f"Type failed for {selector}: {str(e)}",
            }
        }


async def press_key(state: WebModuleInput):
    page = state["page"]
    params = state.get("extra_params", {})
    key = params.get("key", "Enter")
    
    try:
        await page.keyboard.press(key)
        return {
            "context_results": {
                **state.get("context_results", {}),
                "action": f"Pressed key: {key}",
            }
        }
    except Exception as e:
        return {
            "context_results": {
                **state.get("context_results", {}),
                "error": f"Press key failed: {str(e)}",
            }
        }


async def scroll(state: WebModuleInput):
    page = state["page"]
    params = state.get("extra_params", {})
    direction = params.get("direction", "down")
    
    try:
        if direction == "up":
            await page.mouse.wheel(0, -500)
        else:
            await page.mouse.wheel(0, 500)
            
        return {
            "context_results": {
                **state.get("context_results", {}),
                "action": f"Scrolled {direction}",
            }
        }
    except Exception as e:
        return {
            "context_results": {
                **state.get("context_results", {}),
                "error": f"Scroll failed: {str(e)}",
            }
        }


# -------------------- AGENTIC WEB CONTROL --------------------

async def vision_analyze_page(page: Page, goal: str, action_history: list) -> dict:
    """
    Use Groq Llama Vision to analyze screenshot and decide next action.
    """
    try:
        # Capture screenshot
        screenshot_bytes = await page.screenshot()
        screenshot_b64 = base64.b64encode(screenshot_bytes).decode('utf-8')
    except Exception as e:
        print(f"Screenshot capture error: {e}")
        return {
            "reasoning": "Browser closed or page unavailable",
            "type": "stuck",
            "confidence": 0.0
        }
    
    # Get page URL for context
    url = page.url
    
    # Build prompt
    history_text = "\n".join([f"{i+1}. {a.get('type')}: {a.get('description', '')}" for i, a in enumerate(action_history[-5:])])
    
    prompt = f"""You are controlling a web browser to accomplish this goal: {goal}

Current page: {url}
Previous actions:
{history_text if history_text else "None yet"}

Analyze the screenshot and decide the NEXT action to take.

Available actions:
- click: Click an element (provide text to click, e.g., "Add to Cart", "Sign in")
- type: Type text into an input field (provide field description and text)
- scroll: Scroll the page (up/down)
- done: Goal is achieved
- stuck: Cannot proceed (need user help)

IMPORTANT:
- For clicks, use VISIBLE TEXT on buttons/links, not CSS selectors
- Be specific: "Add to Cart button" not just "button"
- If you see the goal is achieved (e.g., item in cart), return "done"
- If stuck after 3 similar actions, return "stuck"

Return ONLY valid JSON (no markdown):
{{
    "reasoning": "brief explanation of what you see and why this action",
    "type": "click|type|scroll|done|stuck",
    "target": "exact visible text to click or field description",
    "text": "text to type (only for type action)",
    "confidence": 0.9
}}"""

    try:
        # Use Groq's Llama 4 Scout (multimodal with vision support)
        llm = ChatGroq(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            api_key=os.getenv("GROQ_API_KEY")
        )
        
        # Groq vision API expects standard message format
        # with image embedded in content
        response = llm.invoke([
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{screenshot_b64}"
                        }
                    }
                ]
            }
        ])
        
        content = response.content.strip()
        
        # Clean up markdown if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        action = json.loads(content)
        return action
        
    except Exception as e:
        print(f"Vision analysis error: {e}")
        return {
            "reasoning": f"Error: {str(e)}",
            "type": "stuck",
            "confidence": 0.0
        }


async def agentic_web_loop(state: WebModuleInput):
    """
    Vision-guided agentic loop for complex web tasks.
    Observes page, reasons about next action, executes, repeats.
    """
    page = state["page"]
    goal = state.get("agentic_goal") or state.get("query", "Complete the task")
    action_history = state.get("action_history", [])
    max_steps = 10
    
    print(f"🤖 Starting agentic loop with goal: {goal}")
    
    # Auto-navigate to common sites if starting from blank page
    current_url = page.url
    if current_url == "about:blank":
        if "amazon" in goal.lower():
            print("📍 Navigating to Amazon...")
            await page.goto("https://www.amazon.in")
            try:
                await page.wait_for_load_state("networkidle", timeout=10000)
            except:
                pass  # Page might still be loading, continue anyway
            action_history.append({
                "type": "navigate",
                "description": "Navigated to Amazon.in"
            })
        elif "whatsapp" in goal.lower():
            print("📍 Navigating to WhatsApp Web...")
            await page.goto("https://web.whatsapp.com")
            print("⏳ Waiting for WhatsApp to load (may need QR code scan)...")
            
            # Wait longer for WhatsApp - it needs time to load or show QR
            await asyncio.sleep(5)
            
            # Check if QR code is present
            try:
                qr_present = await page.locator("canvas[aria-label*='QR']").count() > 0
                if qr_present:
                    print("📱 QR Code detected! Please scan with your phone to login.")
                    print("⏳ Waiting 30 seconds for you to scan...")
                    await asyncio.sleep(30)
            except:
                pass
            
            action_history.append({
                "type": "navigate",
                "description": "Navigated to WhatsApp Web"
            })
        elif "github" in goal.lower():
            print("📍 Navigating to GitHub...")
            await page.goto("https://github.com")
            try:
                await page.wait_for_load_state("networkidle", timeout=10000)
            except:
                pass  # Page might still be loading, continue anyway
            action_history.append({
                "type": "navigate",
                "description": "Navigated to GitHub"
            })
        elif "google" in goal.lower():
            print("📍 Navigating to Google...")
            await page.goto("https://www.google.com")
            try:
                await page.wait_for_load_state("networkidle", timeout=10000)
            except:
                pass  # Page might still be loading, continue anyway
            action_history.append({
                "type": "navigate",
                "description": "Navigated to Google"
            })
    
    for step in range(max_steps):
        print(f"\n--- Step {step + 1}/{max_steps} ---")
        
        # Wait for page to be ready
        try:
            await page.wait_for_load_state("networkidle", timeout=3000)
        except:
            pass
        
        # Analyze page with vision
        action = await vision_analyze_page(page, goal, action_history)
        
        print(f"Vision decision: {action.get('type')} - {action.get('reasoning')}")
        
        # Execute action
        action_type = action.get("type")
        
        if action_type == "done":
            print("✅ Goal achieved!")
            print(f"📊 Total steps taken: {len(action_history) + 1}")
            print("🔍 Keeping browser open for 60 seconds so you can see the result...")
            
            # Keep browser open so user can verify
            try:
                await page.wait_for_timeout(60000)
            except:
                pass
            
            return {
                "context_results": {
                    **state.get("context_results", {}),
                    "agentic_result": "Goal achieved",
                    "steps_taken": len(action_history) + 1,
                    "final_url": page.url
                }
            }
        
        elif action_type == "stuck":
            print("⚠️ Agent is stuck, needs user help")
            print(f"Reason: {action.get('reasoning')}")
            print("🔍 Keeping browser open for inspection...")
            
            try:
                await page.wait_for_timeout(60000)
            except:
                pass
            
            return {
                "context_results": {
                    **state.get("context_results", {}),
                    "agentic_result": f"Stuck: {action.get('reasoning')}",
                    "steps_taken": len(action_history) + 1
                }
            }
        
        elif action_type == "click":
            target = action.get("target", "")
            try:
                # Use enhanced click_element logic
                selector = f"text={target}"
                click_result = await click_element({
                    **state,
                    "extra_params": {"selector": selector}
                })
                
                if "error" in click_result.get("context_results", {}):
                    print(f"❌ Click failed: {click_result['context_results']['error']}")
                    action_history.append({
                        "type": "click_failed",
                        "description": f"Failed to click: {target}",
                        "error": click_result['context_results']['error']
                    })
                else:
                    print(f"✓ Clicked: {target}")
                    action_history.append({
                        "type": "click",
                        "description": f"Clicked: {target}"
                    })
            except Exception as e:
                print(f"❌ Click error: {e}")
                action_history.append({
                    "type": "click_failed",
                    "description": f"Error clicking {target}: {str(e)}"
                })
        
        elif action_type == "type":
            target = action.get("target", "")
            text = action.get("text", "")
            try:
                # Find input field by placeholder/label
                selectors = [
                    f"input[placeholder*='{target}' i]",
                    f"input[aria-label*='{target}' i]",
                    f"input[name*='{target.lower()}']",
                    "input[type='text']",  # Fallback to first text input
                    "input[type='search']"
                ]
                
                typed = False
                for selector in selectors:
                    try:
                        await page.wait_for_selector(selector, timeout=2000, state="visible")
                        await page.fill(selector, text)
                        
                        # Auto-press Enter for search boxes
                        if "search" in target.lower() or "search" in selector.lower():
                            await page.keyboard.press("Enter")
                            print(f"✓ Typed '{text}' into {target} and pressed Enter")
                        else:
                            print(f"✓ Typed '{text}' into {target}")
                        
                        action_history.append({
                            "type": "type",
                            "description": f"Typed '{text}' into {target}"
                        })
                        typed = True
                        break
                    except:
                        continue
                
                if not typed:
                    print(f"❌ Could not find input field: {target}")
                    action_history.append({
                        "type": "type_failed",
                        "description": f"Could not find input: {target}"
                    })
                    
            except Exception as e:
                print(f"❌ Type error: {e}")
                action_history.append({
                    "type": "type_failed",
                    "description": f"Error typing into {target}: {str(e)}"
                })
        
        elif action_type == "scroll":
            direction = action.get("target", "down")
            try:
                if "up" in direction.lower():
                    await page.mouse.wheel(0, -500)
                else:
                    await page.mouse.wheel(0, 500)
                print(f"✓ Scrolled {direction}")
                action_history.append({
                    "type": "scroll",
                    "description": f"Scrolled {direction}"
                })
            except Exception as e:
                print(f"❌ Scroll error: {e}")
        
        # Small delay between actions
        await asyncio.sleep(1)
    
    # Max steps reached
    print("⚠️ Max steps reached without completing goal")
    print("🔍 Keeping browser open for inspection...")
    
    # Keep browser open so user can see the result
    try:
        await page.wait_for_timeout(60000)  # Wait 60 seconds before closing
    except:
        pass
    
    return {
        "context_results": {
            **state.get("context_results", {}),
            "agentic_result": "Max steps reached",
            "steps_taken": len(action_history)
        }
    }


# -------------------- TRACKING & UTILITY --------------------

async def track_price(state: WebModuleInput):
    page = state["page"]
    query = state["query"].replace(" ", "+")
    url = f"https://www.google.com/search?q={query}+price&tbm=shop"
    await page.goto(url)
    if not state.get("workflow"):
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
    if not state.get("workflow"):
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
    if not state.get("workflow"):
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
    if not state.get("workflow"):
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
    if not state.get("workflow"):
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
    if not state.get("workflow"):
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
    if not state.get("workflow"):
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
            # For persistent context, keeping page open might be desired if we want to debug,
            # but usually we want to cleanly close to save state.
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
    graph.add_node("click_element", click_element)
    graph.add_node("type_text", type_text)
    graph.add_node("press_key", press_key)
    graph.add_node("scroll", scroll)
    graph.add_node("agentic_web_loop", agentic_web_loop)  # New agentic node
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
        "click_element",
        "type_text",
        "press_key",
        "scroll",
        "agentic_web_loop",  # Agentic loop goes to review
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
