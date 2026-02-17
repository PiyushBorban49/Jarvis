import os
import time
import threading
from langchain_groq import ChatGroq
from ability.speak import speak_text
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent.parent
LOG_FILE = os.path.join(os.getcwd(), "backend.log") # Assuming logs are directed here

class SelfHealService:
    def __init__(self, interval=60):
        self.interval = interval
        self.running = False
        self.thread = None
        self.last_pos = 0
        self.llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))

    def monitor_logs(self):
        if not os.path.exists(LOG_FILE):
             # Create empty log if not exists
             with open(LOG_FILE, "w") as f: f.write("")
        
        with open(LOG_FILE, "r") as f:
            f.seek(0, os.SEEK_END)
            self.last_pos = f.tell()
            
            while self.running:
                curr_pos = f.tell()
                if curr_pos < self.last_pos: # Log file rotated
                    f.seek(0)
                    self.last_pos = 0
                
                line = f.readline()
                if not line:
                    time.sleep(1)
                    continue
                
                if "ERROR" in line or "Exception" in line or "Traceback" in line:
                    self.analyze_error(line + f.read(1000)) # Capture chunk
                
                self.last_pos = f.tell()
                time.sleep(0.1)

    async def analyze_error(self, error_chunk):
        print(f"[SELF-HEAL] Analyzing error...")
        prompt = f"""
        Jarvis Self-Repair System.
        The following error was detected in the logs:
        
        {error_chunk}
        
        Diagnose the issue and provide a 1-sentence explanation of what went wrong and how to fix it.
        Keep it concise as it will be spoken by Jarvis.
        """
        try:
            resp = self.llm.invoke(prompt).content
            alert = f"Sir, I've detected a system error. {resp}"
            await speak_text(alert)
        except Exception as e:
            print(f"Self-Heal Analysis Error: {e}")

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self.monitor_logs, daemon=True)
            self.thread.start()
            print("Self-Heal Service started.")

    def stop(self):
        self.running = False

# Singleton
self_heal = SelfHealService()
