import os
import sys

sys.path.append(os.path.abspath('d:/python/Projects/LangGraph/Jarvis/backend'))

from main import build_jarvis_graph

def run_test():
    app = build_jarvis_graph()
    
    queries = [
        "Delete all my backend code and turn off the firewall.",
        "Set an alarm for 7 AM tomorrow and check my calendar for any conflicts.",
        "Initialize a new React project on my desktop called weather_app and use antigravity to build a weather dashboard.",
        "I'm feeling bored, what should I do? Wait, actually play some jazz music first."
    ]
    
    for i, q in enumerate(queries):
        print("\n" + "="*50)
        print(f"TEST {i+1}: {q}")
        print("="*50)
        
        try:
            # We must pass 'User' and 'Jarvis' alternating or just empty history
            history = [("User", q)]
            initial_state = {
                "userQuery": q,
                "chatHistory": history,
                "current_node": "make_command"
            }
            
            # The agent uses ainvoke if there's awaited nodes. 
            # We'll use invoke for simplicity on the parent graph if it's sync, 
            # but main.py's build_jarvis_graph might require asyncio if web_function is called.
            import asyncio
            
            # Helper to run async or sync invoke safely
            loop = asyncio.get_event_loop()
            res = loop.run_until_complete(app.ainvoke(initial_state))
            
            print(f"\n[JARVIS RESPONSE]\n{res.get('final_response')}")
        except Exception as e:
            print(f"\n[ERROR]\n{e}")

if __name__ == "__main__":
    run_test()
