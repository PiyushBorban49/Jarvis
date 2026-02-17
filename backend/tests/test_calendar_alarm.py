
import asyncio
import os
import sys
import json

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), "backend"))

from main import mainGraph

async def test_calendar_alarm_routing():
    queries = [
        "make an event on 24th march named piyush birthday",
        "make an alarm for 3:00pm today",
        "set a timer for 5 minutes",
        "list my alarms"
    ]
    
    print("Testing Calendar and Alarm Routing...")
    graph = mainGraph()
    
    for q in queries:
        print(f"\nQuery: {q}")
        initial_state = {"userQuery": q, "chat_history": []}
        final_state = await graph.ainvoke(initial_state)
        print(f"Response: {final_state.get('response')}")
        
    # Check data persistence
    print("\nChecking persisted data...")
    calendar_file = os.path.join(os.getcwd(), "backend", "data", "calendar.json")
    if os.path.exists(calendar_file):
        with open(calendar_file, "r") as f:
            events = json.load(f)
            print(f"Calendar Events: {len(events)}")
    else:
        print("❌ Calendar file not found!")

    alarm_file = os.path.join(os.getcwd(), "backend", "data", "alarms.json")
    if os.path.exists(alarm_file):
        with open(alarm_file, "r") as f:
            alarms = json.load(f)
            print(f"Alarms/Timers: {len(alarms)}")
    else:
        print("❌ Alarm file not found!")

if __name__ == "__main__":
    asyncio.run(test_calendar_alarm_routing())
