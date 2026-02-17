"""
Auto-scheduling assistant with smart meeting management
"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from utils.logging_config import logger

class AutoScheduler:
    def __init__(self):
        self.working_hours = (9, 17)  # 9 AM to 5 PM
        self.meeting_duration_default = 30  # minutes
        self.buffer_time = 15  # minutes between meetings
    
    def find_available_slots(self, date: datetime, duration: int = 30, 
                            existing_events: List[Dict] = None) -> List[Dict]:
        """Find available time slots"""
        if existing_events is None:
            existing_events = []
        
        available_slots = []
        start_hour, end_hour = self.working_hours
        
        # Create time slots
        current_time = date.replace(hour=start_hour, minute=0, second=0)
        end_time = date.replace(hour=end_hour, minute=0, second=0)
        
        while current_time + timedelta(minutes=duration) <= end_time:
            slot_end = current_time + timedelta(minutes=duration)
            
            # Check if slot conflicts with existing events
            is_available = True
            for event in existing_events:
                event_start = event.get("start")
                event_end = event.get("end")
                
                if isinstance(event_start, str):
                    event_start = datetime.fromisoformat(event_start)
                if isinstance(event_end, str):
                    event_end = datetime.fromisoformat(event_end)
                
                # Add buffer time
                event_start_buffered = event_start - timedelta(minutes=self.buffer_time)
                event_end_buffered = event_end + timedelta(minutes=self.buffer_time)
                
                if (current_time < event_end_buffered and slot_end > event_start_buffered):
                    is_available = False
                    break
            
            if is_available:
                available_slots.append({
                    "start": current_time.isoformat(),
                    "end": slot_end.isoformat(),
                    "duration": duration
                })
            
            current_time += timedelta(minutes=30)  # Check every 30 min
        
        return available_slots
    
    def suggest_meeting_time(self, participants: List[str], duration: int = 30,
                           preferred_days: List[str] = None) -> Dict:
        """Suggest optimal meeting time"""
        # This would integrate with calendar APIs
        # For now, return next available slot
        
        tomorrow = datetime.now() + timedelta(days=1)
        slots = self.find_available_slots(tomorrow, duration)
        
        if slots:
            best_slot = slots[0]  # First available
            return {
                "status": "success",
                "suggested_time": best_slot["start"],
                "duration": duration,
                "participants": participants
            }
        else:
            return {"error": "No available slots found"}
    
    def optimize_schedule(self, events: List[Dict]) -> Dict:
        """Optimize schedule by grouping similar meetings"""
        if not events:
            return {"message": "No events to optimize"}
        
        # Group by type
        meetings = [e for e in events if e.get("type") == "meeting"]
        focus_time = [e for e in events if e.get("type") == "focus"]
        
        suggestions = []
        
        # Suggest batching meetings
        if len(meetings) > 3:
            suggestions.append({
                "type": "batch_meetings",
                "message": f"Consider batching {len(meetings)} meetings together",
                "benefit": "Preserve focus time"
            })
        
        # Suggest focus blocks
        if len(focus_time) < 2:
            suggestions.append({
                "type": "add_focus_time",
                "message": "Add dedicated focus blocks",
                "benefit": "Improve productivity"
            })
        
        return {
            "status": "success",
            "suggestions": suggestions,
            "total_meetings": len(meetings),
            "focus_blocks": len(focus_time)
        }
    
    def detect_conflicts(self, events: List[Dict]) -> List[Dict]:
        """Detect scheduling conflicts"""
        conflicts = []
        
        for i, event1 in enumerate(events):
            for event2 in events[i+1:]:
                start1 = datetime.fromisoformat(event1["start"])
                end1 = datetime.fromisoformat(event1["end"])
                start2 = datetime.fromisoformat(event2["start"])
                end2 = datetime.fromisoformat(event2["end"])
                
                if start1 < end2 and start2 < end1:
                    conflicts.append({
                        "event1": event1.get("title", "Event 1"),
                        "event2": event2.get("title", "Event 2"),
                        "time": start1.isoformat()
                    })
        
        return conflicts

# Singleton
auto_scheduler = AutoScheduler()
