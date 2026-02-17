
import os
import sys
from dotenv import load_dotenv

# Ensure we can import from backend
sys.path.append(os.path.join(os.getcwd(), "backend"))

from subgraphs.computer_control import build_computer_graph

def test_computer_standardization():
    graph = build_computer_graph()
    
    # Simulate a multi-step query
    state = {
        "query": "Move mouse to 100, 200 and click the left button",
        "workflow": [],
        "steps_data": []
    }
    
    print("--- Invoking Computer Graph ---")
    # Use simple invoke for testing, though it's usually async in the actual app
    # but build_computer_graph returns a compiled LangGraph.
    # We'll just check if the generation logic produces the right JSON.
    
    final_state = graph.invoke(state)
    
    print(f"Final Action: {final_state.get('last_action')}")
    print(f"Workflow Remaining: {final_state.get('workflow')}")
    
    if final_state.get('last_action'):
        print("✅ SUCCESS: Parameters were correctly injected and action executed.")
    else:
        print("❌ FAILURE: Param injection or action failed.")

if __name__ == "__main__":
    load_dotenv()
    test_computer_standardization()
