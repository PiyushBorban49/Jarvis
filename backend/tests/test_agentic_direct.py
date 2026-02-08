"""
Quick diagnostic test for agentic web control
"""
import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from subgraphs.web_control import build_web_graph

async def test_agentic():
    print("Building web graph...")
    graph = build_web_graph()
    
    print("Testing agentic web control...")
    result = await graph.ainvoke({
        'workflow': ['agentic_web'],
        'query': 'Search Amazon for Xbox and add to cart',
        'steps_data': [{'agentic_goal': 'Search Amazon for Xbox and add to cart'}]
    })
    
    print("\n=== RESULT ===")
    print(result.get('context_results', {}))

if __name__ == "__main__":
    # Set Windows event loop policy
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    asyncio.run(test_agentic())
