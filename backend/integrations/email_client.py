import smtplib
import imaplib
import email
from email.message import EmailMessage
from email.header import decode_header
import ssl
import os
from dotenv import load_dotenv

load_dotenv()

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

def read_emails(max_emails: int = 5) -> dict:
    """Read recent emails using IMAP"""
    email_address = os.getenv("EMAIL_ADDRESS")
    password = os.getenv("EMAIL_PASSWORD")
    
    if not email_address or not password:
        return {"error": "Email credentials not found in env variables."}
    
    try:
        # Connect to Gmail IMAP
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(email_address, password)
        mail.select("inbox")
        
        # Search for all emails
        status, messages = mail.search(None, "ALL")
        email_ids = messages[0].split()
        
        # Get the latest emails
        emails = []
        for email_id in email_ids[-max_emails:]:
            status, msg_data = mail.fetch(email_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Decode subject
                    subject = decode_header(msg["Subject"])[0][0]
                    if isinstance(subject, bytes):
                        subject = subject.decode()
                    
                    from_email = msg.get("From")
                    
                    # Get email body
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode()
                                break
                    else:
                        body = msg.get_payload(decode=True).decode()
                    
                    emails.append({
                        "from": from_email,
                        "subject": subject,
                        "snippet": body[:200] if body else ""
                    })
        
        mail.close()
        mail.logout()
        return {"emails": emails[::-1]}  # Reverse to show newest first
    except Exception as e:
        return {"error": str(e)}

def search_emails(query: str, max_results: int = 10) -> dict:
    """Search emails by subject or sender"""
    email_address = os.getenv("EMAIL_ADDRESS")
    password = os.getenv("EMAIL_PASSWORD")
    
    if not email_address or not password:
        return {"error": "Email credentials not found in env variables."}
    
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(email_address, password)
        mail.select("inbox")
        
        # Search by subject or from
        status, messages = mail.search(None, f'(OR SUBJECT "{query}" FROM "{query}")')
        email_ids = messages[0].split()
        
        emails = []
        for email_id in email_ids[-max_results:]:
            status, msg_data = mail.fetch(email_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    subject = decode_header(msg["Subject"])[0][0]
                    if isinstance(subject, bytes):
                        subject = subject.decode()
                    
                    from_email = msg.get("From")
                    
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode()
                                break
                    else:
                        body = msg.get_payload(decode=True).decode()
                    
                    emails.append({
                        "from": from_email,
                        "subject": subject,
                        "snippet": body[:200] if body else ""
                    })
        
        mail.close()
        mail.logout()
        return {"emails": emails[::-1]}
    except Exception as e:
        return {"error": str(e)}
