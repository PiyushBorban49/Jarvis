import datetime
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from integrations.gmail_oauth import gmail_oauth
from utils.logging_config import logger

class GoogleCalendar:
    def __init__(self):
        self.creds = None

    def authenticate(self):
        """Authenticate with Google Calendar (using unified OAuth)"""
        self.creds = gmail_oauth.authenticate()
        return self.creds

    def add_event(self, summary, date_str, description=""):
        """
        summary: Title of event
        date_str: "YYYY-MM-DD"
        """
        if not self.creds:
            self.authenticate()
        if not self.creds:
            return "Failed to authenticate with Google Calendar."
            
        try:
            service = build("calendar", "v3", credentials=self.creds)

            # Convert date_str to RFC3339 format
            # For birthdays or all-day events:
            event = {
                'summary': summary,
                'description': description,
                'start': {
                    'date': date_str,
                    'timeZone': 'UTC',
                },
                'end': {
                    'date': date_str,
                    'timeZone': 'UTC',
                },
            }

            event = service.events().insert(calendarId='primary', body=event).execute()
            return f"Event created: {event.get('htmlLink')}"

        except HttpError as error:
            error_details = error.content.decode() if hasattr(error, 'content') else str(error)
            logger.error(f"Calendar API error detail: {error_details}")
            return f"An error occurred: {error.reason if hasattr(error, 'reason') else str(error)} - {error_details[:100]}"

    def list_events_today(self):
        """Lists the next 10 events from today."""
        if not self.creds:
            self.authenticate()
        if not self.creds:
            return "Failed to authenticate with Google Calendar."
            
        try:
            service = build("calendar", "v3", credentials=self.creds)

            # Use UTC time for simplicity in mock/current logic
            now = datetime.datetime.utcnow().isoformat() + 'Z'  # 'Z' indicates UTC time
            print('Getting the upcoming 10 events')
            events_result = service.events().list(calendarId='primary', timeMin=now,
                                                  maxResults=10, singleEvents=True,
                                                  orderBy='startTime').execute()
            events = events_result.get('items', [])

            if not events:
                return "No upcoming events found."

            res = "Upcoming events:\n"
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                res += f"- {start}: {event['summary']}\n"
            return res

        except HttpError as error:
            error_details = error.content.decode() if hasattr(error, 'content') else str(error)
            logger.error(f"Calendar API error detail: {error_details}")
            return f"An error occurred: {error.reason if hasattr(error, 'reason') else str(error)} - {error_details[:100]}"

# Singleton-like helper
_calendar_client = None

def get_calendar_client():
    global _calendar_client
    if _calendar_client is None:
        _calendar_client = GoogleCalendar()
    return _calendar_client
