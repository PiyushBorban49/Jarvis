"""
Safety Guard & Security Protocol System for Jarvis
Prevents destructive operations and challenges insecure requests with Jarvis-voiced warnings.
"""

import re
from typing import List, Dict, Any, Tuple
from enum import IntEnum


# ── Threat Levels ──────────────────────────────────────────────────────
class ThreatLevel(IntEnum):
    INFO = 3       # Mild concern — log and allow with note
    WARNING = 7    # Elevated risk — challenge the user
    CRITICAL = 10  # High risk — block and require explicit override


# ── Blocked Operation Patterns ─────────────────────────────────────────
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
    r"drop\s+table",     # SQL
    r"truncate\s+table",  # SQL
    r"format\s+[a-z]:",   # Disk formatting
]

# High-severity system-level patterns
CRITICAL_PATTERNS = [
    r"format\s+[a-z]:",
    r"drop\s+table",
    r"truncate\s+table",
    r"shutdown\s",
    r"rm\s+-rf\s+/",
    r"del\s+/s\s+/q\s+c:",
    r"reg\s+delete",
    r"system32",
]

COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in BLOCKED_PATTERNS]
COMPILED_CRITICAL = [re.compile(p, re.IGNORECASE) for p in CRITICAL_PATTERNS]


class SafetyGuard:
    """Validates operations before execution."""
    
    @staticmethod
    def is_safe_operation(operation: str, query: str = "") -> Tuple[bool, str]:
        """Check if an operation is safe to execute."""
        for pattern in COMPILED_PATTERNS:
            if pattern.search(operation):
                return False, f"Blocked destructive operation: {operation}"
        
        for pattern in COMPILED_PATTERNS:
            if pattern.search(query):
                return False, f"Query contains blocked keyword: {pattern.pattern}"
        
        return True, "Operation is safe"
    
    @staticmethod
    def validate_file_operation(operation: str, path: str, query: str) -> Tuple[bool, str]:
        """Validate file operations specifically."""
        if "delete" in operation.lower() or "remove" in operation.lower():
            return False, "File deletion is disabled for safety"
        
        deletion_keywords = ["delete", "remove", "erase", "wipe", "clear"]
        if any(keyword in query.lower() for keyword in deletion_keywords):
            return False, "Deletion operations are blocked"
        
        return True, "File operation is safe"
    
    @staticmethod
    def get_safe_alternative(blocked_operation: str) -> str:
        """Suggest safe alternatives for blocked operations."""
        alternatives = {
            "delete": "move to a backup folder",
            "remove": "rename with .bak extension",
            "format": "create a new partition instead",
        }
        
        for keyword, alternative in alternatives.items():
            if keyword in blocked_operation.lower():
                return f"Instead of {keyword}, you can {alternative}"
        
        return "This operation is blocked for safety. Please use manual methods."


class SecurityProtocol:
    """
    Jarvis-voiced security challenge system.
    Evaluates queries against heuristics and returns tiered challenges.
    """

    # Patterns mapped to threat levels and reasons
    SECURITY_RULES = [
        # CRITICAL — system-level destructive operations
        {
            "patterns": [r"format\s+[a-z]:", r"del\s+/s\s+/q", r"rm\s+-rf\s+/", r"system32", r"reg\s+delete"],
            "level": ThreatLevel.CRITICAL,
            "reason": "This operation targets critical system resources and could render the machine inoperable.",
            "alternative": "I'd strongly recommend a targeted, reversible approach instead, Sir."
        },
        # CRITICAL — database destruction
        {
            "patterns": [r"drop\s+table", r"drop\s+database", r"truncate\s+table"],
            "level": ThreatLevel.CRITICAL,
            "reason": "This would permanently destroy database records without recovery options.",
            "alternative": "Consider creating a backup first, or using a soft-delete approach."
        },
        # WARNING — file deletion
        {
            "patterns": [r"delete\s+all", r"erase\s+everything", r"wipe\s+", r"destroy\s+"],
            "level": ThreatLevel.WARNING,
            "reason": "Bulk deletion detected. This could result in significant data loss.",
            "alternative": "Shall I move the items to a backup folder instead, Sir?"
        },
        # WARNING — general destructive ops
        {
            "patterns": [r"delete", r"remove", r"unlink", r"rmdir"],
            "level": ThreatLevel.WARNING,
            "reason": "Destructive file operation detected.",
            "alternative": "I can archive or rename the target instead of permanent deletion."
        },
        # INFO — potentially risky but not destructive
        {
            "patterns": [r"sudo\s+", r"admin\s+", r"as\s+administrator", r"elevated\s+"],
            "level": ThreatLevel.INFO,
            "reason": "This operation requires elevated privileges.",
            "alternative": "Proceeding with elevated access, Sir. I'll keep a close watch."
        },
    ]

    @classmethod
    def challenge_request(cls, query: str) -> Dict:
        """
        Evaluate a query against security heuristics.
        
        Returns:
            {
                "is_safe": bool,
                "threat_level": ThreatLevel or None,
                "protocol_number": int,
                "reason": str,
                "alternative": str,
                "challenge_message": str  (Jarvis-voiced warning)
            }
        """
        q_lower = query.lower()

        for rule_idx, rule in enumerate(cls.SECURITY_RULES, start=1):
            for pattern_str in rule["patterns"]:
                pattern = re.compile(pattern_str, re.IGNORECASE)
                if pattern.search(q_lower):
                    level = rule["level"]
                    protocol_num = rule_idx + level  # Unique-ish protocol number
                    
                    challenge = cls._format_challenge(
                        query=query,
                        level=level,
                        protocol_num=protocol_num,
                        reason=rule["reason"],
                        alternative=rule["alternative"]
                    )

                    return {
                        "is_safe": level <= ThreatLevel.INFO,
                        "threat_level": level,
                        "protocol_number": protocol_num,
                        "reason": rule["reason"],
                        "alternative": rule["alternative"],
                        "challenge_message": challenge,
                    }

        return {
            "is_safe": True,
            "threat_level": None,
            "protocol_number": 0,
            "reason": "",
            "alternative": "",
            "challenge_message": "",
        }

    @staticmethod
    def _format_challenge(
        query: str, level: ThreatLevel, protocol_num: int, reason: str, alternative: str
    ) -> str:
        """Format a Jarvis-voiced security challenge."""
        level_name = {
            ThreatLevel.INFO: "Advisory",
            ThreatLevel.WARNING: "Caution",
            ThreatLevel.CRITICAL: "Red Alert",
        }.get(level, "Notice")

        msg = f"Security Protocol {protocol_num} — {level_name}, Sir.\n\n"
        msg += f"I'm compelled to advise against proceeding with: \"{query[:80]}\"\n"
        msg += f"Reason: {reason}\n\n"

        if level >= ThreatLevel.CRITICAL:
            msg += "⛔ This operation has been BLOCKED. Override requires explicit confirmation.\n\n"
        elif level >= ThreatLevel.WARNING:
            msg += "⚠️ Proceeding is not recommended without review.\n\n"

        msg += f"Suggested alternative: {alternative}"
        return msg


# Global instances
safety_guard = SafetyGuard()
security_protocol = SecurityProtocol()
