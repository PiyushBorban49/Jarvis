
import smtplib
import ssl
from email.message import EmailMessage
import os

def send_email(recipient: str, subject: str, body: str) -> dict:
    sender_email = os.getenv("EMAIL_ADDRESS")
    password = os.getenv("EMAIL_PASSWORD")
    
    if not sender_email or not password:
        return {"error": "Email credentials not found in env variables."}
        
    msg = EmailMessage()
    msg.set_content(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = recipient
    
    context = ssl.create_default_context()
    
    try:
        # Default to Gmail SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(sender_email, password)
            server.send_message(msg)
        return {"status": "Email sent successfully"}
    except Exception as e:
        return {"error": str(e)}
