
import asyncio
import os
import sys
from dotenv import load_dotenv

# Ensure backend is in path
sys.path.append(os.path.join(os.getcwd(), "backend"))

from subgraphs.web_control import run_web_agent

load_dotenv()

async def test_web_search():
    print("Initializing Web Agent (browser-use)...")
    
    query = "search for mechanical keyboard on google and tell me the top 3 results"
    
    print(f"Running web agent with query: {query}")
    try:
        result = await run_web_agent(query)
        print("\n--- WEB AGENT RESULT ---")
        print(f"Result: {result}")
        print("-----------------------\n")
    except Exception as e:
        print(f"Error during web agent invocation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Force Proactor loop at entry point
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    asyncio.run(test_web_search())
