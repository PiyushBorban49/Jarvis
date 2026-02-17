# Verification of Jarvis Enhancements

# Testing the logic for the recently added features.

import sys
import os
from unittest.mock import MagicMock

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

def test_developer_logic():
    print("\n--- Testing Developer Logic ---")
    from subgraphs.developer_control import generate_dev_commands
    
    state = {"query": "initialize a react project on Desktop named MyProject with client and api folders"}
    # Mocking LLM response
    res = generate_dev_commands(state)
    print(f"Generated Workflow: {res.get('workflow')}")
    print(f"Project Name: {res.get('project_name')}")
    print(f"CWD: {res.get('cwd')}")
    print(f"Folders: {res.get('folder_structure')}")

def test_app_control_logic():
    print("\n--- Testing App Control Logic ---")
    from subgraphs.app_control import generate_commands, router
    
    state = {"query": "Open notepad and type 'Hello' then open calculator"}
    res = generate_commands(state)
    print(f"Workflow: {res.get('workflow')}")
    print(f"Steps Data: {res.get('steps_data')}")
    
    # Simulate first hop
    cmd = router(res)
    print(f"First Hop: {cmd.goto}")
    print(f"State Update: {cmd.update}")

def test_os_logic():
    print("\n--- Testing OS Logic ---")
    from subgraphs.os_control import generate_os_commands
    state = {"query": "switch power plan to high performance and check wifi speed"}
    res = generate_os_commands(state)
    print(f"Workflow: {res.get('workflow')}")

if __name__ == "__main__":
    # We only test parsing logic here since we don't want to actually create folders during verification
    # unless explicitly asked, but we'll try to run the parsing at least.
    try:
        test_developer_logic()
        test_app_control_logic()
        test_os_logic()
    except Exception as e:
        print(f"Verification Error: {e}")
