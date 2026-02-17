import os
import json
from pathlib import Path

def verify_fix():
    # Test path resolution as in the code
    creds_path = Path('backend/integrations/gmail_oauth.py').parent.parent / "gmail_credentials.json"
    print(f"Calculated Path: {creds_path}")
    print(f"Path Exists: {creds_path.exists()}")
    
    if creds_path.exists():
        with open(creds_path, 'r') as f:
            creds_data = json.load(f)
        
        registered_uris = creds_data.get('web', {}).get('redirect_uris', [])
        print(f"Registered URIs: {registered_uris}")
        
        # Test constructed redirect URI
        host = '127.0.0.1'
        port = 8080
        redirect_uri = f'http://{host}:{port}/'
        print(f"Constructed URI: {redirect_uri}")
        
        if redirect_uri in registered_uris:
            print("VERIFICATION SUCCESS: URI Match Found!")
        else:
            print("VERIFICATION FAILURE: URI Match Not Found!")
            # Check for alternative registered URIs
            for uri in registered_uris:
                if redirect_uri.strip('/') == uri.strip('/'):
                    print(f"TIP: Close match found: {uri}")

if __name__ == "__main__":
    verify_fix()
