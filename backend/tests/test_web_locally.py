
import asyncio
import os
import sys
from dotenv import load_dotenv

# Ensure backend is in path
sys.path.append(os.path.join(os.getcwd(), "backend"))

from subgraphs.web_control import build_web_graph

load_dotenv()

async def test_web_search():
    print("Initializing Web Graph...")
    graph = build_web_graph()
    
    state = {
        "query": "search mechanical keyboard",
        "workflow": [],
        "steps_data": [],
        "context_results": {},
        "action_history": []
    }
    
    print("Invoking web graph...")
    try:
        result = await graph.ainvoke(state)
        print("\n--- WEB GRAPH RESULT ---")
        print(f"Status: {result.get('context_results', {}).get('status')}")
        if 'error' in result.get('context_results', {}):
            print(f"Error: {result['context_results']['error']}")
        print("-----------------------\n")
    except Exception as e:
        print(f"Error during graph invocation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Force Proactor loop at entry point
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    asyncio.run(test_web_search())
