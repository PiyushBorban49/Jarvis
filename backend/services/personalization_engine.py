"""
Personalization engine for adaptive responses
"""
from typing import Dict, List
from database.models import SessionLocal, UserPreferences, TaskHistory
from utils.logging_config import logger
import json

class PersonalizationEngine:
    def __init__(self):
        self.db = SessionLocal()
    
    def get_user_preferences(self, user_id: str = "default_user") -> Dict:
        """Get user preferences"""
        try:
            prefs = self.db.query(UserPreferences).filter(
                UserPreferences.user_id == user_id
            ).first()
            
            if prefs:
                return prefs.preferences or {}
            return {}
        except Exception as e:
            logger.error(f"Error getting preferences: {e}")
            return {}
    
    def update_preference(self, user_id: str, key: str, value: any):
        """Update a specific preference"""
        try:
            prefs = self.db.query(UserPreferences).filter(
                UserPreferences.user_id == user_id
            ).first()
            
            if not prefs:
                prefs = UserPreferences(
                    user_id=user_id,
                    preferences={key: value}
                )
                self.db.add(prefs)
            else:
                current_prefs = prefs.preferences or {}
                current_prefs[key] = value
                prefs.preferences = current_prefs
            
            self.db.commit()
            logger.info(f"Updated preference for {user_id}: {key}={value}")
        except Exception as e:
            logger.error(f"Error updating preference: {e}")
            self.db.rollback()
    
    def learn_from_usage(self, user_id: str):
        """Learn patterns from user's task history"""
        try:
            # Get recent task history
            tasks = self.db.query(TaskHistory).filter(
                TaskHistory.user_id == user_id
            ).order_by(TaskHistory.timestamp.desc()).limit(100).all()
            
            if not tasks:
                return
            
            # Analyze patterns
            task_types = {}
            for task in tasks:
                task_type = task.task_type
                task_types[task_type] = task_types.get(task_type, 0) + 1
            
            # Find most common tasks
            common_tasks = sorted(task_types.items(), key=lambda x: x[1], reverse=True)[:5]
            
            # Update preferences
            self.update_preference(user_id, "common_tasks", dict(common_tasks))
            
            logger.info(f"Learned usage patterns for {user_id}")
        except Exception as e:
            logger.error(f"Error learning from usage: {e}")
    
    def get_personalized_suggestions(self, user_id: str, context: str) -> List[str]:
        """Get personalized suggestions based on user behavior"""
        prefs = self.get_user_preferences(user_id)
        common_tasks = prefs.get("common_tasks", {})
        
        suggestions = []
        
        # Suggest based on common tasks
        if "email" in common_tasks and "email" in context.lower():
            suggestions.append("Would you like me to check your emails?")
        
        if "calendar" in common_tasks and "schedule" in context.lower():
            suggestions.append("Should I check your calendar?")
        
        if "music" in common_tasks and "morning" in context.lower():
            suggestions.append("Play your morning playlist?")
        
        return suggestions
    
    def adapt_response_style(self, user_id: str) -> str:
        """Get preferred response style"""
        prefs = self.get_user_preferences(user_id)
        return prefs.get("response_style", "professional")  # professional, casual, brief

# Singleton
personalization_engine = PersonalizationEngine()
