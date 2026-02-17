"""
Gmail OAuth2 authentication
"""
import os
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from utils.logging_config import logger

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/calendar.events'
]

class GmailOAuth2:
    def __init__(self):
        self.creds = None
        self.token_path = Path(__file__).parent.parent / "data" / "gmail_token.pickle"
        self.credentials_path = Path(__file__).parent.parent / "gmail_credentials.json"
        
    def authenticate(self):
        """Authenticate with Gmail using OAuth2"""
        # Load existing token
        if self.token_path.exists():
            try:
                with open(self.token_path, 'rb') as token:
                    self.creds = pickle.load(token)
            except:
                self.creds = None
        
        # Refresh or get new token
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                logger.info("Refreshing Gmail OAuth2 token...")
                try:
                    self.creds.refresh(Request())
                except:
                    self.creds = None
            
            if not self.creds or not self.creds.valid:
                if not self.credentials_path.exists():
                    logger.error(f"Gmail credentials file not found at {self.credentials_path}")
                    return None
                
                logger.info("Starting Gmail OAuth2 flow...")
                # The credentials file might be 'web' type or 'installed' type.
                # 'web' type needs a fixed redirect URI or a redirect_uri_mismatch occurs.
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_path), SCOPES
                )
                
                # For 'web' credentials, run_local_server must use a port that matches
                # one of the redirect_uris in the Google Cloud Console.
                # We use 8080 as it's a common standard.
                self.creds = flow.run_local_server(
                    port=8080,
                    host='localhost',
                    prompt='consent',
                    authorization_prompt_message='Please visit this URL: {url}'
                )
            
            # Save token
            self.token_path.parent.mkdir(exist_ok=True)
            with open(self.token_path, 'wb') as token:
                pickle.dump(self.creds, token)
            
            logger.info("Gmail OAuth2 authentication successful")
        
        return self.creds
    
    def get_service(self):
        """Get Gmail API service"""
        creds = self.authenticate()
        if not creds:
            return None
        
        try:
            service = build('gmail', 'v1', credentials=creds)
            return service
        except Exception as e:
            logger.error(f"Failed to build Gmail service: {e}")
            return None
    
    def send_email(self, to: str, subject: str, body: str) -> dict:
        """Send email using OAuth2"""
        service = self.get_service()
        if not service:
            return {"error": "Gmail service not available"}
        
        try:
            from email.mime.text import MIMEText
            import base64
            
            message = MIMEText(body)
            message['to'] = to
            message['subject'] = subject
            
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            
            result = service.users().messages().send(
                userId='me',
                body={'raw': raw}
            ).execute()
            
            return {"status": "success", "message_id": result['id']}
        except Exception as e:
            logger.error(f"Gmail send error: {e}")
            return {"error": str(e)}
    
    def read_emails(self, max_results: int = 10, query: str = "is:unread") -> dict:
        """Read emails using OAuth2"""
        service = self.get_service()
        if not service:
            return {"error": "Gmail service not available"}
        
        try:
            results = service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = results.get('messages', [])
            
            emails = []
            for msg in messages:
                msg_data = service.users().messages().get(
                    userId='me',
                    id=msg['id']
                ).execute()
                
                headers = msg_data['payload']['headers']
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
                
                emails.append({
                    "id": msg['id'],
                    "subject": subject,
                    "from": sender
                })
            
            return {"status": "success", "emails": emails}
        except Exception as e:
            logger.error(f"Gmail read error: {e}")
            return {"error": str(e)}

# Singleton
gmail_oauth = GmailOAuth2()
