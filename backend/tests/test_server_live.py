
import requests
import json
import time

def test_jarvis():
    url = "http://127.0.0.1:8000/chat"
    payload = {
        "query": "Play Bones by imagine dragon on spotify"
    }
    
    print(f"Sending query: {payload['query']}")
    try:
        response = requests.post(url, json=payload, timeout=60)
        if response.status_code == 200:
            print("Success!")
            print(json.dumps(response.json(), indent=2))
        else:
            print(f"Failed with status code: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_jarvis()
