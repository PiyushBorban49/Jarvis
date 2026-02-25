import os
import asyncio
import json
from dotenv import load_dotenv
from browser_use import Agent, Browser, ChatBrowserUse

load_dotenv()

# ── Load custom credentials ────────────────────────────────────────
CREDS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "credentials.json")
if os.path.exists(CREDS_PATH):
    try:
        with open(CREDS_PATH, "r") as f:
            creds = json.load(f)
            for k, v in creds.items():
                if v and str(v).strip():
                    os.environ[k] = str(v).strip()
    except Exception as e:
        print(f"Failed to load credentials.json: {e}")

# ── Web Agent wrapper ────────────────────────────────────────────
async def run_web_agent(query: str) -> str:
    """
    Run a browser-use agent to accomplish the given web task.
    Uses ChatBrowserUse which is optimized for browser interactions.
    """
    print(f"🌐 Starting browser-use agent with task: {query}")

    browser = Browser()

    try:
        agent = Agent(
            task=query,
            llm=ChatBrowserUse(),
            browser=browser,
            max_actions_per_step=5,
        )

        result = await agent.run()

        # Extract the final result from the agent
        final_result = result.final_result()
        if final_result:
            print(f"✅ Browser-use agent completed: {str(final_result)[:100]}...")
            return str(final_result)

        # Fallback: try to get the last message from history
        history = result.history()
        if history:
            last = history[-1]
            if hasattr(last, 'result') and last.result:
                return str(last.result)

        return "Web task completed successfully."

    except Exception as e:
        print(f"❌ Browser-use agent error: {e}")
        return f"Web automation encountered an issue: {str(e)}"
    finally:
        try:
            await browser.close()
        except Exception:
            pass


# ── Legacy-compatible builder ─────────────────────────────────────
def build_web_graph():
    """Legacy wrapper — returns a minimal object with ainvoke."""

    class _WebGraphCompat:
        async def ainvoke(self, state: dict) -> dict:
            query = state.get("query", "")
            result = await run_web_agent(query)
            return {
                "context_results": {"result": result},
                "query": query,
            }

    return _WebGraphCompat()
