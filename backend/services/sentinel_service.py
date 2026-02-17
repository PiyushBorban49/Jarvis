import psutil
import time
import threading
import asyncio
import os
from ability.speak import speak_text

class SentinelService:
    def __init__(self, interval=30):
        self.interval = interval
        self.running = False
        self.thread = None
        self.cpu_threshold = 90.0
        self.ram_threshold = 85.0
        self.battery_threshold = 20.0
        self.last_alert_time = 0
        self.alert_cooldown = 300  # 5 minutes cooldown
        
        # Proactive intelligence
        self.user_present = True
        self.last_presence_check = 0
        self.presence_check_interval = 300  # Check every 5 minutes
        self.absence_threshold = 600  # Lock after 10 mins away
        self.last_seen_time = time.time()

    def get_system_vitals(self):
        vitals = {
            "cpu_usage": psutil.cpu_percent(interval=None),
            "ram_usage": psutil.virtual_memory().percent,
            "battery": None,
            "power_plugged": None
        }
        
        if hasattr(psutil, "sensors_battery"):
            battery = psutil.sensors_battery()
            if battery:
                vitals["battery"] = battery.percent
                vitals["power_plugged"] = battery.power_plugged
        
        return vitals

    async def check_and_alert(self):
        vitals = self.get_system_vitals()
        now = time.time()
        
        alert_msg = ""
        
        if vitals["cpu_usage"] > self.cpu_threshold:
            alert_msg = f"Sir, CPU usage is critically high at {vitals['cpu_usage']} percent."
        
        elif vitals["ram_usage"] > self.ram_threshold:
            alert_msg = f"Sir, system memory is almost full, currently at {vitals['ram_usage']} percent."
            
        elif vitals["battery"] is not None and vitals["battery"] < self.battery_threshold and not vitals["power_plugged"]:
            alert_msg = f"Sir, the battery is low at {vitals['battery']} percent. Please connect the charger."

        if alert_msg and (now - self.last_alert_time > self.alert_cooldown):
            print(f"[SENTINEL ALERT] {alert_msg}")
            try:
                # Proactive voice alert
                await speak_text(alert_msg)
                self.last_alert_time = now
            except Exception as e:
                print(f"Sentinel Alert Error: {e}")
    
    async def check_user_presence(self):
        """Check if user is present using vision control"""
        now = time.time()
        
        # Only check every 5 minutes
        if now - self.last_presence_check < self.presence_check_interval:
            return
        
        self.last_presence_check = now
        
        try:
            # Import vision control
            from subgraphs.vision_control import build_vision_graph
            
            vision_graph = build_vision_graph()
            result = vision_graph.invoke({
                "query": "detect faces",
                "workflow": ["capture_image", "face_check"]
            })
            
            faces_detected = "face" in result.get("result", "").lower()
            
            if faces_detected:
                self.user_present = True
                self.last_seen_time = now
                print("[SENTINEL] User presence confirmed")
            else:
                self.user_present = False
                absence_duration = now - self.last_seen_time
                
                # Auto-lock if away for too long
                if absence_duration > self.absence_threshold:
                    await self.auto_lock_system()
                    
        except Exception as e:
            print(f"Presence check error: {e}")
    
    async def auto_lock_system(self):
        """Lock the PC when user is away"""
        try:
            print("[SENTINEL] User away for extended period. Locking system...")
            
            # Lock Windows PC
            import ctypes
            ctypes.windll.user32.LockWorkStation()
            
            # Reset timer
            self.last_seen_time = time.time()
            
        except Exception as e:
            print(f"Auto-lock error: {e}")

    def _run_loop(self):
        print("Sentinel Service background thread started.")
        # Create a new event loop for this thread to handle async speak_text
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        while self.running:
            try:
                # System health monitoring
                loop.run_until_complete(self.check_and_alert())
                
                # Proactive presence monitoring
                loop.run_until_complete(self.check_user_presence())
                
            except Exception as e:
                print(f"Sentinel Loop Error: {e}")
            
            time.sleep(self.interval)
        
        loop.close()

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run_loop, daemon=True)
            self.thread.start()
            print("Sentinel Service initialized.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        print("Sentinel Service stopped.")

# Singleton instance
sentinel_service = SentinelService()
