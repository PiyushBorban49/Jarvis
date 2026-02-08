
import sys
import requests
import json

def send_command(query):
    url = "http://localhost:3000/api/chat"
    payload = {"message": query}
    
    print(f"Sending command to Moltbot: '{query}'")
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        print("\n=== Response ===")
        print(f"Server Reply: {data.get('response')}")
        
        details = data.get('data', {})
        if details:
            print("\n--- Details ---")
            for k, v in details.items():
                print(f"[{k}]: {str(v)[:300]}...")
                
    except requests.exceptions.ConnectionError:
        print("\n❌ Could not connect to Moltbot Server at localhost:3000.")
        print("Make sure the server is running: 'python backend/services/moltbot_server.py'")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python backend/tests/send_command.py \"Your complex query here\"")
        sys.exit(1)
        
    query = " ".join(sys.argv[1:])
    send_command(query)
