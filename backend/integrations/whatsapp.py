
"""
WhatsApp Integration
Uses pywhatkit for headless/browser automation
"""
import pywhatkit
import time
from typing import Optional

def send_whatsapp_message(phone_no: str, message: str, wait_time: int = 15) -> dict:
    """
    Send a WhatsApp message.
    Note: This opens a browser window.
    """
    try:
        # Check formatting
        if not phone_no.startswith("+"):
            return {"error": "Phone number must start with +countrycode"}
            
        print(f"Sending WhatsApp message to {phone_no}...")
        pywhatkit.sendwhatmsg_instantly(phone_no, message, wait_time, tab_close=True)
        return {"status": "Message scheduled/sent via web.whatsapp.com"}
    except Exception as e:
        return {"error": str(e)}
