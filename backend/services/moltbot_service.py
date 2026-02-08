"""
Moltbot Service Wrapper
Manages Moltbot as a subprocess for browser automation
"""

import subprocess
import os
import sys
import time
import requests
from typing import Optional

class MoltbotService:
    """Manages Moltbot subprocess lifecycle"""
    
    def __init__(self, port: int = 3000):
        self.port = port
        self.process: Optional[subprocess.Popen] = None
        self.base_url = f"http://localhost:{port}"
    
    def is_running(self) -> bool:
        """Check if Moltbot is running"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def start(self) -> bool:
        """Start Moltbot subprocess"""
        if self.is_running():
            print("Moltbot is already running")
            return True
        
        try:
            print(f"Launching Moltbot on port {self.port}...")
            # Try to start Moltbot
            # Using npx ensures it finds the local node_modules install
            server_script = os.path.join(os.path.dirname(__file__), "moltbot_server.py")
            # CWD should be backend root to handle imports correctly
            backend_root = os.path.dirname(os.path.dirname(__file__))
            
            self.process = subprocess.Popen(
                [r"C:\Users\piyus\AppData\Local\Programs\Python\Python311\python.exe", server_script],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=backend_root,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            # Wait for startup (increased to 20 seconds)
            for i in range(20):
                time.sleep(1)
                # Check if process died
                if self.process.poll() is not None:
                    _, stderr = self.process.communicate()
                    print(f"Moltbot crashed on startup: {stderr}")
                    return False
                
                if self.is_running():
                    print(f"Moltbot started successfully on port {self.port}")
                    return True
                
                if i % 5 == 0 and i > 0:
                    print(f"Waiting for Moltbot... ({i}s)")
            
            print("Moltbot failed to start within timeout (20s)")
            # Try to capture any error output
            if self.process:
                # We can't use communicate() because it blocks, and the process might still be running
                # but unresponsive. We'll just try to read what's available
                print("Checking Moltbot logs...")
            
            return False
            
        except FileNotFoundError:
            print("Moltbot command not found. Please ensure it's installed: npm install -g moltbot")
            return False
        except Exception as e:
            print(f"Error starting Moltbot: {e}")
            return False
    
    def stop(self):
        """Stop Moltbot subprocess"""
        if self.process:
            self.process.terminate()
            self.process.wait(timeout=5)
            self.process = None
            print("Moltbot stopped")
    
    def restart(self):
        """Restart Moltbot"""
        self.stop()
        time.sleep(2)
        return self.start()
    
    def send_task(self, task: str) -> dict:
        """Send a task to Moltbot"""
        if not self.is_running():
            return {"error": "Moltbot is not running"}
        
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={"message": task},
                timeout=30
            )
            return response.json()
        except Exception as e:
            return {"error": str(e)}

# Global instance
moltbot_service = MoltbotService()
