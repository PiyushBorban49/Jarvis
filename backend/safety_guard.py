"""
Safety Guard System for Jarvis
Prevents destructive operations like file/folder deletion
"""

import re
from typing import List, Dict, Any

# Blocked operation patterns
BLOCKED_PATTERNS = [
    r"delete",
    r"remove",
    r"rm\s",
    r"rmdir",
    r"unlink",
    r"shutil\.rmtree",
    r"os\.remove",
    r"os\.unlink",
    r"pathlib.*\.unlink",
    r"drop\s+table",  # SQL
    r"truncate\s+table",  # SQL
    r"format\s+[a-z]:",  # Disk formatting
]

# Compile patterns for efficiency
COMPILED_PATTERNS = [re.compile(pattern, re.IGNORECASE) for pattern in BLOCKED_PATTERNS]

class SafetyGuard:
    """Validates operations before execution"""
    
    @staticmethod
    def is_safe_operation(operation: str, query: str = "") -> tuple[bool, str]:
        """
        Check if an operation is safe to execute
        
        Args:
            operation: The operation name (e.g., "delete_file")
            query: The user's original query
            
        Returns:
            (is_safe, reason) tuple
        """
        # Check operation name
        for pattern in COMPILED_PATTERNS:
            if pattern.search(operation):
                return False, f"Blocked destructive operation: {operation}"
        
        # Check query content
        for pattern in COMPILED_PATTERNS:
            if pattern.search(query):
                return False, f"Query contains blocked keyword: {pattern.pattern}"
        
        return True, "Operation is safe"
    
    @staticmethod
    def validate_file_operation(operation: str, path: str, query: str) -> tuple[bool, str]:
        """
        Validate file operations specifically
        
        Args:
            operation: Operation type (read, write, delete, etc.)
            path: File path
            query: User query
            
        Returns:
            (is_safe, reason) tuple
        """
        # Block any delete operations
        if "delete" in operation.lower() or "remove" in operation.lower():
            return False, "File deletion is disabled for safety"
        
        # Check if query suggests deletion
        deletion_keywords = ["delete", "remove", "erase", "wipe", "clear"]
        if any(keyword in query.lower() for keyword in deletion_keywords):
            return False, "Deletion operations are blocked"
        
        return True, "File operation is safe"
    
    @staticmethod
    def get_safe_alternative(blocked_operation: str) -> str:
        """Suggest safe alternatives for blocked operations"""
        alternatives = {
            "delete": "move to a backup folder",
            "remove": "rename with .bak extension",
            "format": "create a new partition instead",
        }
        
        for keyword, alternative in alternatives.items():
            if keyword in blocked_operation.lower():
                return f"Instead of {keyword}, you can {alternative}"
        
        return "This operation is blocked for safety. Please use manual methods."

# Global instance
safety_guard = SafetyGuard()
