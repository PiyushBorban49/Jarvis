import cv2
import time
import threading
import asyncio
from ability.speak import speak_text

class PresenceService:
    def __init__(self, interval=300): # Check every 5 minutes
        self.interval = interval
        self.running = False
        self.thread = None
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    def check_presence(self):
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
             return False
             
        ret, frame = cap.read()
        if not ret:
            cap.release()
            return False
            
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
        
        cap.release()
        return len(faces) > 0

    async def run_logic(self):
        is_present = self.check_presence()
        if is_present:
             # Logic for "Sir, you've been working for 2 hours" or similar
             pass
        else:
             # Sir is gone, maybe lock PC or pause media (future)
             pass

    def _run_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        while self.running:
            try:
                loop.run_until_complete(self.run_logic())
            except Exception as e:
                print(f"Presence Loop Error: {e}")
            time.sleep(self.interval)
        loop.close()

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run_loop, daemon=True)
            self.thread.start()
            print("Presence Awareness Service started.")

    def stop(self):
        self.running = False

# Singleton
presence_service = PresenceService()
