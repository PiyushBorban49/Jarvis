


import sys
import os
import asyncio

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))

from backend.subgraphs.integration_control import build_integration_graph

async def test_routing():
    print("Building Integration Graph...")
    graph = build_integration_graph()
    
    test_cases = [
        # 1. WhatsApp
        {"query": "send whatsapp to +1234567890 saying hello world", "expected": "WhatsApp"},
        # 2. Email
        {"query": "send email to test@example.com subject Hello body This is a test", "expected": "Email"},
        # 3. Spotify
        {"query": "play some jazz on spotify", "expected": "Spotify"},
        # 4. Browser (Moltbot Fallback)
        {"query": "search google for weather in Tokyo", "expected": "Moltbot"}
    ]
    
    print("\nStarting Tests...")
    
    for case in test_cases:
        query = case["query"]
        print(f"\nTesting Query: '{query}'")
        try:
            # Invoke graph
            result = await graph.ainvoke({"query": query})
            output = result.get("result", "")
            print(f"Result: {output}")
            
            # Simple assertion based on output strings
            if case["expected"] in output or (case["expected"] == "Moltbot" and "Moltbot" in output):
                 print("✅ Route Correct")
            else:
                 print(f"❌ Route Failed (Expected {case['expected']})")
                 
        except Exception as e:
            print(f"❌ Exception: {e}")

if __name__ == "__main__":
    asyncio.run(test_routing())
