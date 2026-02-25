"""
Meta-Cognition Engine
Implements the "Self-Aware Loop" — an internal monologue that runs before every Jarvis response.
Performs: Perception → Memory Retrieval → Heuristic Analysis → Self-Correction
"""
from typing import Dict, Optional
from utils.logging_config import logger


class MetaCognition:
    """Runs an internal cognitive loop before every response."""

    def __init__(self):
        self._last_action_result: Optional[str] = None
        self._last_action_success: bool = True
        self._interaction_count: int = 0

    def run_internal_monologue(
        self,
        query: str,
        chat_history: list = None,
        agent_context: str = "",
        workflow: list = None
    ) -> Dict:
        """
        Execute the full cognitive loop and return structured analysis.
        
        Returns a dict with:
          - perception: literal intent + subtext analysis
          - memory: relevant past context
          - heuristic: efficiency analysis
          - self_correction: error recovery if needed
          - monologue_text: formatted string for prompt injection
        """
        self._interaction_count += 1
        history = chat_history or []
        wf = workflow or []

        # ── 1. Perception ──────────────────────────────────────
        perception = self._perceive(query)

        # ── 2. Memory Retrieval ────────────────────────────────
        memory = self._retrieve_memory(query, history, agent_context)

        # ── 3. Heuristic Analysis ──────────────────────────────
        heuristic = self._analyze_heuristics(query, wf, history)

        # ── 4. Self-Correction ─────────────────────────────────
        self_correction = self._self_correct(agent_context)

        # ── Compose monologue text ─────────────────────────────
        monologue_text = self._format_monologue(
            perception, memory, heuristic, self_correction
        )

        return {
            "perception": perception,
            "memory": memory,
            "heuristic": heuristic,
            "self_correction": self_correction,
            "monologue_text": monologue_text,
        }

    # ── Internal Steps ─────────────────────────────────────────────

    def _perceive(self, query: str) -> Dict:
        """Analyze the literal intent and subtext of the query."""
        q = query.lower().strip()
        
        # Detect intent type
        if any(kw in q for kw in ["delete", "remove", "erase", "wipe", "format disk"]):
            intent = "destructive_operation"
            subtext = "Sir may need a safety check before proceeding."
        elif any(kw in q for kw in ["how are you", "hello", "hi ", "hey", "good morning", "good evening"]):
            intent = "greeting_or_smalltalk"
            subtext = "Sir is initiating casual conversation. Engage warmly."
        elif any(kw in q for kw in ["search", "find", "look up", "research", "google"]):
            intent = "information_retrieval"
            subtext = "Sir needs data. Be thorough but concise."
        elif any(kw in q for kw in ["create", "make", "build", "write", "generate"]):
            intent = "creation_task"
            subtext = "Sir wants something built. Focus on execution."
        elif any(kw in q for kw in ["open", "launch", "start", "run"]):
            intent = "launch_operation"
            subtext = "Sir wants to activate something. Be swift."
        elif any(kw in q for kw in ["schedule", "calendar", "meeting", "reminder", "alarm"]):
            intent = "scheduling"
            subtext = "Sir is managing time. Be precise with dates."
        elif any(kw in q for kw in ["play", "music", "song", "spotify", "pause", "next"]):
            intent = "media_control"
            subtext = "Sir wants audio control."
        elif "?" in q:
            intent = "question"
            subtext = "Sir is seeking information. Be articulate."
        else:
            intent = "general_command"
            subtext = "Standard operational request."

        return {
            "literal_intent": intent,
            "subtext": subtext,
            "query_length": len(query),
            "is_complex": len(query.split()) > 15 or "and" in q,
        }

    def _retrieve_memory(self, query: str, history: list, context: str) -> Dict:
        """Pull relevant context from conversation history and agent memory."""
        memory = {
            "history_depth": len(history),
            "has_prior_context": bool(context),
            "relevant_notes": [],
        }

        # Scan recent history for relevant mentions
        q_lower = query.lower()
        for msg in history[-6:]:
            content = msg.get("content", "").lower()
            # Check if previous messages reference same topic
            if any(word in content for word in q_lower.split() if len(word) > 3):
                memory["relevant_notes"].append(
                    f"Prior reference found: '{msg.get('content', '')[:80]}...'"
                )

        if context:
            memory["relevant_notes"].append(
                f"Active task context available ({len(context)} chars)"
            )

        return memory

    def _analyze_heuristics(self, query: str, workflow: list, history: list) -> Dict:
        """Check if there's a more efficient way to handle this request."""
        analysis = {
            "suggested_optimization": None,
            "verbosity_check": "concise",
            "workflow_efficiency": "optimal",
        }

        # If query is very short, keep response tight
        if len(query.split()) <= 3:
            analysis["verbosity_check"] = "ultra-concise"

        # If workflow has redundant steps
        if len(workflow) > 3:
            analysis["workflow_efficiency"] = "complex — consider if all steps are necessary"

        # If history is very long, flag context management
        if len(history) > 20:
            analysis["suggested_optimization"] = "Long conversation detected. Consider summarizing earlier context."

        return analysis

    def _self_correct(self, agent_context: str) -> Dict:
        """Check if the previous action failed and suggest recovery."""
        correction = {
            "previous_failure": False,
            "recovery_suggestion": None,
        }

        if agent_context:
            ctx_lower = agent_context.lower()
            if any(kw in ctx_lower for kw in ["error", "failed", "exception", "timeout", "not found"]):
                correction["previous_failure"] = True
                
                if "timeout" in ctx_lower:
                    correction["recovery_suggestion"] = "Previous step timed out. Consider retrying with extended timeout or alternative approach."
                elif "rate_limit" in ctx_lower:
                    correction["recovery_suggestion"] = "Rate limit encountered. Falling back to alternative model or waiting briefly."
                elif "not found" in ctx_lower:
                    correction["recovery_suggestion"] = "Resource not found. Verify the path/URL and try an alternative."
                else:
                    correction["recovery_suggestion"] = "Previous step encountered an error. Proceeding with error-aware context."

        if not self._last_action_success:
            correction["previous_failure"] = True
            correction["recovery_suggestion"] = correction.get(
                "recovery_suggestion",
                f"Last action reported failure: {self._last_action_result or 'unknown'}. Adjusting approach."
            )

        return correction

    def _format_monologue(
        self, perception: Dict, memory: Dict, heuristic: Dict, self_correction: Dict
    ) -> str:
        """Format the internal monologue for prompt injection."""
        lines = []

        lines.append(f"[Perception] Intent: {perception['literal_intent']} — {perception['subtext']}")

        if perception.get("is_complex"):
            lines.append("[Perception] Complex multi-part request detected. Breaking down.")

        if memory["relevant_notes"]:
            lines.append(f"[Memory] {'; '.join(memory['relevant_notes'][:3])}")

        if heuristic.get("suggested_optimization"):
            lines.append(f"[Heuristic] {heuristic['suggested_optimization']}")

        lines.append(f"[Heuristic] Verbosity: {heuristic['verbosity_check']}")

        if self_correction["previous_failure"]:
            lines.append(f"[Self-Correction] {self_correction['recovery_suggestion']}")

        return "\n".join(lines)

    def record_action_result(self, success: bool, result: str = ""):
        """Record the result of an action for self-correction in next cycle."""
        self._last_action_success = success
        self._last_action_result = result[:200]  # Keep it bounded


# Singleton
meta_cognition = MetaCognition()
