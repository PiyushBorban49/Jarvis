import asyncio
import os
import sys

# Add current directory to path
sys.path.append(os.getcwd())

from main import mainGraph

async def run_test():
    query = "Search for the latest breakthroughs in battery technology from 2024-2025. Then, extract a detailed summary from the search results and save it to 'Battery_Tech.txt' on my desktop. Finally, send that summary to Prashant via WhatsApp."
    print(f"--- Running Complex Query Test (Scenario 1 - WhatsApp Fix) ---")
    print(f"Query: {query}")
    
    graph = mainGraph()
    state = {
        "userQuery": query,
        "chat_history": [],
        "workflow": [],
        "response": None,
        "agent_context": "",
        "task_plan": []
    }
    
    try:
        # The graph might yield single dicts or other objects
        async for event in graph.astream(state):
            # Event is usually a dict where keys are node names
            if isinstance(event, dict):
                for node, data in event.items():
                    print(f"\n[Node: {node}]")
                    if isinstance(data, dict):
                        if "response" in data:
                            print(f"Response: {data['response']}")
                        if "workflow" in data:
                            print(f"Next Workflow: {data['workflow']}")
                        if "agent_context" in data:
                            print(f"Context updated.")
                    else:
                        print(f"Node output: {data}")
            else:
                print(f"Unknown event type: {type(event)}")
    except Exception as e:
        print(f"Test Execution Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_test())
