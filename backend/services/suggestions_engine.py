"""
Smart suggestions engine based on context and history
"""
from typing import List, Dict
from datetime import datetime, timedelta
from database.models import SessionLocal, TaskHistory, ConversationHistory
from utils.logging_config import logger

class SmartSuggestionsEngine:
    def __init__(self):
        self.db = SessionLocal()
    
    def get_contextual_suggestions(self, user_id: str, current_context: str) -> List[str]:
        """Get smart suggestions based on context — with anticipatory logic."""
        suggestions = []
        
        # Time-based suggestions
        hour = datetime.now().hour
        if 6 <= hour < 12:
            suggestions.extend(self._get_morning_suggestions(user_id))
        elif 12 <= hour < 18:
            suggestions.extend(self._get_afternoon_suggestions(user_id))
        else:
            suggestions.extend(self._get_evening_suggestions(user_id))
        
        # ── Anticipatory Logic ───────────────────────────────────
        ctx = current_context.lower()
        
        if "email" in ctx:
            suggestions.append("Check for unread emails")
            suggestions.append("Draft a follow-up email")
            suggestions.append("Schedule a reminder for pending replies")
        
        if "meeting" in ctx or "summary" in ctx:
            suggestions.append("Check calendar for conflicts")
            suggestions.append("Prepare meeting agenda")
            suggestions.append("Extract action items and assign owners")
            suggestions.append("Cross-reference with upcoming deadlines")
        
        if "code" in ctx or "project" in ctx or "git" in ctx:
            suggestions.append("Review recent commits")
            suggestions.append("Check open pull requests")
            suggestions.append("Run test suite for verification")
            suggestions.append("Commit and push current changes")
        
        if "research" in ctx or "search" in ctx:
            suggestions.append("Save findings to a report file")
            suggestions.append("Create a condensed briefing")
        
        if "file" in ctx or "document" in ctx:
            suggestions.append("Create a backup of the file")
            suggestions.append("Verify file contents")
        
        # History-based suggestions
        recent_tasks = self._get_recent_patterns(user_id)
        suggestions.extend(recent_tasks[:2])
        
        return list(set(suggestions))[:6]  # Return top 6 unique
    
    def generate_anticipatory_actions(self, task_type: str, task_result: str = "") -> List[str]:
        """Generate proactive follow-up actions based on completed task type."""
        actions = {
            "meeting_summary": [
                "Cross-reference action items with your calendar",
                "Send summary to meeting attendees",
                "Create follow-up reminders for action items"
            ],
            "email": [
                "Draft a follow-up email",
                "Schedule a reminder to check for replies",
                "Add any deadlines to your calendar"
            ],
            "web_research": [
                "Save findings to a file",
                "Create a condensed briefing",
                "Share results via email or messaging"
            ],
            "code": [
                "Commit changes to git",
                "Run the test suite",
                "Create a pull request"
            ],
            "file_operation": [
                "Verify file contents",
                "Create a backup",
                "Share the file if needed"
            ],
        }
        
        # Detect type from result context
        result_lower = (task_result or "").lower()
        detected_type = task_type
        
        if "meeting" in result_lower or "summary" in result_lower:
            detected_type = "meeting_summary"
        elif "email" in result_lower or "mail" in result_lower:
            detected_type = "email"
        elif "search" in result_lower or "research" in result_lower:
            detected_type = "web_research"
        elif "code" in result_lower or "git" in result_lower:
            detected_type = "code"
        elif "file" in result_lower or "save" in result_lower:
            detected_type = "file_operation"
        
        return actions.get(detected_type, ["Review completed task", "Archive results"])
    
    def _get_morning_suggestions(self, user_id: str) -> List[str]:
        """Morning routine suggestions"""
        return [
            "Get daily briefing",
            "Check calendar for today",
            "Review overnight emails",
            "Check weather forecast"
        ]
    
    def _get_afternoon_suggestions(self, user_id: str) -> List[str]:
        """Afternoon suggestions"""
        return [
            "Review pending tasks",
            "Check project updates",
            "Schedule follow-ups"
        ]
    
    def _get_evening_suggestions(self, user_id: str) -> List[str]:
        """Evening suggestions"""
        return [
            "Review completed tasks",
            "Plan tomorrow's schedule",
            "Backup important files"
        ]
    
    def _get_recent_patterns(self, user_id: str) -> List[str]:
        """Analyze recent patterns"""
        try:
            # Get tasks from last 7 days
            week_ago = datetime.now() - timedelta(days=7)
            tasks = self.db.query(TaskHistory).filter(
                TaskHistory.user_id == user_id,
                TaskHistory.timestamp >= week_ago
            ).all()
            
            # Find common patterns
            task_types = {}
            for task in tasks:
                task_type = task.task_type
                task_types[task_type] = task_types.get(task_type, 0) + 1
            
            # Convert to suggestions
            suggestions = []
            for task_type, count in sorted(task_types.items(), key=lambda x: x[1], reverse=True)[:3]:
                if task_type == "email":
                    suggestions.append("Check emails")
                elif task_type == "calendar":
                    suggestions.append("Review calendar")
                elif task_type == "file":
                    suggestions.append("Organize files")
            
            return suggestions
        except Exception as e:
            logger.error(f"Pattern analysis error: {e}")
            return []
    
    def get_proactive_alerts(self, user_id: str) -> List[Dict]:
        """Get proactive alerts and reminders"""
        alerts = []
        
        try:
            # Check for pending tasks
            pending = self.db.query(TaskHistory).filter(
                TaskHistory.user_id == user_id,
                TaskHistory.status == "pending"
            ).count()
            
            if pending > 5:
                alerts.append({
                    "type": "warning",
                    "message": f"You have {pending} pending tasks",
                    "action": "Review task list"
                })
            
            # Check for old conversations
            week_ago = datetime.now() - timedelta(days=7)
            old_convos = self.db.query(ConversationHistory).filter(
                ConversationHistory.user_id == user_id,
                ConversationHistory.timestamp < week_ago
            ).count()
            
            if old_convos > 100:
                alerts.append({
                    "type": "info",
                    "message": "Consider archiving old conversations",
                    "action": "Clean up history"
                })
            
        except Exception as e:
            logger.error(f"Proactive alerts error: {e}")
        
        return alerts

# Singleton
suggestions_engine = SmartSuggestionsEngine()
