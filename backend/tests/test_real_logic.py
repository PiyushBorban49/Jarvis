
import os
import sys
import json
from dotenv import load_dotenv

sys.path.append(os.path.join(os.getcwd(), "backend"))

from subgraphs.alarm_control import build_alarm_graph
from subgraphs.privacy_control import build_privacy_graph

def test_alarm_persistence():
    print("--- Testing Alarm Persistence ---")
    graph = build_alarm_graph()
    state = {
        "query": "Set an alarm for 7:00 AM labeled 'Gym'",
        "workflow": ["set_alarm"],
        "time": "7:00 AM",
        "label": "Gym"
    }
    
    res = graph.invoke(state)
    print(f"Result: {res.get('result')}")
    
    # Check file
    file = os.path.join(os.getcwd(), "data", "alarms.json")
    if os.path.exists(file):
        with open(file, "r") as f:
            data = json.load(f)
            print(f"File content check: Found {len(data)} alarms.")
            if any(a['label'] == 'Gym' for a in data):
                print("✅ SUCCESS: Alarm persisted to JSON.")
            else:
                print("❌ FAILURE: Alarm not found in JSON.")
    else:
        print("❌ FAILURE: alarms.json not created.")

def test_privacy_real_logic():
    print("\n--- Testing Privacy Real Logic ---")
    graph = build_privacy_graph()
    
    print("Testing check_local_storage...")
    state1 = {"query": "Check my local storage", "workflow": ["check_local_storage"]}
    res1 = graph.invoke(state1)
    print(f"Result: {res1.get('result')}")
    if "GB" in res1.get('result', ''):
        print("✅ SUCCESS: Real disk data found.")
    else:
        print("❌ FAILURE: Real disk data missing.")

    print("\nTesting log_audit...")
    state2 = {"query": "Audit the logs", "workflow": ["log_audit"]}
    res2 = graph.invoke(state2)
    print(f"Result (truncated): {res2.get('result')[:100]}...")
    if "Audit" in res2.get('result', ''):
        print("✅ SUCCESS: Log audit executed.")
    else:
        print("❌ FAILURE: Log audit returned mock or empty.")

if __name__ == "__main__":
    load_dotenv()
    test_alarm_persistence()
    test_privacy_real_logic()
