
import asyncio
import os
import sys
from dotenv import load_dotenv

# Ensure backend is in path
sys.path.append(os.path.join(os.getcwd(), "backend"))

from main import mainGraph

load_dotenv()

async def test_hello():
    print("Initializing JARVIS graph...")
    graph = mainGraph()
    
    state = {
        "userQuery": "hello",
        "chat_history": [],
        "workflow": [],
        "response": None,
        "agent_context": "",
        "task_plan": []
    }
    
    print("Invoking graph with 'hello'...")
    try:
        # We manually trigger the flow
        # In main.py, take_user_input handles the query if provided
        result = await graph.ainvoke(state)
        print("\n--- JARVIS RESPONSE ---")
        print(result.get("response"))
        print("-----------------------\n")
    except Exception as e:
        print(f"Error during graph invocation: {e}")

if __name__ == "__main__":
    asyncio.run(test_hello())
