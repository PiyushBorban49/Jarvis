
import asyncio
import os
import sys

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), "backend"))

from subgraphs.web_control import generate_commands, WebModuleInput

async def test_youtube_routing():
    queries = [
        "Play CarryMinati's latest video on youtube",
        "search for carryminati's channel on youtube and subscribe to it",
        "add the first video of carryminati to watch later"
    ]
    
    print("Testing YouTube Command Generation...")
    for q in queries:
        state: WebModuleInput = {"query": q}
        result = generate_commands(state)
        print(f"\nQuery: {q}")
        print(f"Workflow: {result.get('workflow')}")
        print(f"Steps Data: {result.get('steps_data')}")
        
        # Verify it uses agentic_web
        if "agentic_web" in result.get("workflow", []):
            print("✅ Correctly routed to agentic_web")
        else:
            print("❌ Failed to route to agentic_web")

if __name__ == "__main__":
    asyncio.run(test_youtube_routing())
