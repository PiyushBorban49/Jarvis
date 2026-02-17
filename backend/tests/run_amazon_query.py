
import asyncio
import os
from dotenv import load_dotenv
from subgraphs.web_control import build_web_graph

load_dotenv()

async def main():
    query = "Go to amazon.com, search for 'mechanical keyboard', find the first result under $100, and tell me its price and rating."
    print(f"Executing web query: {query}")
    
    graph = build_web_graph()
    
    state = {
        "query": query,
        "workflow": [],
        "result": "",
        "url": "https://www.amazon.com",
        "search_query": "mechanical keyboard"
    }
    
    try:
        # We need to ensure playwright is installed
        config = {"configurable": {"thread_id": "test_thread"}}
        
        # Invoke the graph
        async for output in graph.astream(state, config):
            for node_name, node_state in output.items():
                print(f"--- Node: {node_name} ---")
                if "result" in node_state:
                    print(f"Result: {node_state['result']}")
                if "workflow" in node_state:
                    print(f"Remaining Workflow: {node_state['workflow']}")
        
    except Exception as e:
        print(f"Query execution failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
