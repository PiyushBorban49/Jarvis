from google_auth_oauthlib.flow import InstalledAppFlow
import json

def test_redirect_uri():
    with open('backend/gmail_credentials.json', 'r') as f:
        creds_data = json.load(f)
    
    flow = InstalledAppFlow.from_client_secrets_file(
        'backend/gmail_credentials.json',
        scopes=['https://www.googleapis.com/auth/gmail.readonly']
    )
    
    # Simulate run_local_server logic
    host = 'localhost'
    port = 8080
    
    # This is what InstalledAppFlow.run_local_server does internally (simulated)
    redirect_uri = f'http://{host}:{port}/'
    print(f"Constructed Redirect URI: {redirect_uri}")
    
    # Check if it matches any of the registered URIs
    registered_uris = creds_data.get('web', {}).get('redirect_uris', [])
    print(f"Registered URIs: {registered_uris}")
    
    if redirect_uri in registered_uris:
        print("MATCH FOUND!")
    else:
        print("NO MATCH!")

if __name__ == "__main__":
    test_redirect_uri()
