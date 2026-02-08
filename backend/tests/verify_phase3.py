
import sys
import os
import asyncio
import json

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.subgraphs.web_control import build_web_graph, WebModuleInput


import traceback

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

async def test_active_control():
    print("Building Web Graph...")
    try:
        graph = build_web_graph()
        
        print("\n--- Test 1: Direct Node Execution ---")
        complex_input = {
            "query": "google.com",
            # Note: We rely on the router to sequence these based on the list
            "workflow": ["fetch_page", "scroll"], 
            # We reduce complexity to minimal working set first
            "extra_params": {
                "direction": "down"
            }
        }
        
        print(f"Invoking graph with: {complex_input}")
        result = await graph.ainvoke(complex_input)
        print("Workflow execution completed.")
        
        context = result.get("context_results", {})
        print("\nResults:")
        for k, v in context.items():
            if "html" not in k and "fetch_page" not in k: 
                print(f"{k}: {v}")
                
        if "action" in str(context):
            print("\n✅ Active Control Test Passed")
        else:
             print("\n❌ Active Control Test Failed (No action)")
             
    except Exception:
        traceback.print_exc()

if __name__ == "__main__":
    # Ensure policy is set before any async use
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    try:
        asyncio.run(test_active_control())
    except Exception as e:
        print(f"Execution Error: {e}")
