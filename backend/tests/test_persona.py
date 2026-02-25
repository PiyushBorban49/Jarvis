"""
Unit tests for Jarvis Persona, Meta-Cognition, Environment Context,
Security Protocol, and Sandbox Evolution.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


class TestJarvisPersona:
    """Tests for the Jarvis Iron Man persona engine."""

    def test_system_prompt_contains_sir(self):
        from services.jarvis_persona import jarvis_persona
        prompt = jarvis_persona.get_system_prompt()
        assert "Sir" in prompt

    def test_system_prompt_contains_jarvis(self):
        from services.jarvis_persona import jarvis_persona
        prompt = jarvis_persona.get_system_prompt()
        assert "J.A.R.V.I.S." in prompt

    def test_conversation_prompt_has_style_rules(self):
        from services.jarvis_persona import jarvis_persona
        prompt = jarvis_persona.get_conversation_prompt()
        assert "Sir" in prompt
        assert "wit" in prompt.lower() or "sophisticated" in prompt.lower()

    def test_summary_prompt_includes_context(self):
        from services.jarvis_persona import jarvis_persona
        prompt = jarvis_persona.get_summary_prompt(
            query="test task",
            context="step 1 done",
            environment_context="5:00 PM"
        )
        assert "test task" in prompt
        assert "step 1 done" in prompt
        assert "5:00 PM" in prompt

    def test_command_prompt_has_functions(self):
        from services.jarvis_persona import jarvis_persona
        prompt = jarvis_persona.get_command_prompt(query="test")
        assert "web_function" in prompt
        assert "app_function" in prompt
        assert "conversation_function" in prompt

    def test_greeting_returns_string(self):
        from services.jarvis_persona import jarvis_persona
        greeting = jarvis_persona.get_greeting()
        assert isinstance(greeting, str)
        assert "Sir" in greeting

    def test_anticipatory_suffix_meeting(self):
        from services.jarvis_persona import jarvis_persona
        suffix = jarvis_persona.generate_anticipatory_suffix(
            task_type="summary",
            context="meeting summary complete"
        )
        assert "calendar" in suffix.lower() or "sir" in suffix.lower()

    def test_anticipatory_suffix_default(self):
        from services.jarvis_persona import jarvis_persona
        suffix = jarvis_persona.generate_anticipatory_suffix(
            task_type="unknown_type",
            context=""
        )
        assert isinstance(suffix, str)
        assert len(suffix) > 0

    def test_security_challenge_format(self):
        from services.jarvis_persona import jarvis_persona
        challenge = jarvis_persona.get_security_challenge(
            query="delete all files",
            reason="Destructive operation",
            level=7
        )
        assert "Sir" in challenge
        assert "Security Protocol" in challenge


class TestEnvironmentContext:
    """Tests for environment awareness service."""

    def test_time_context_structure(self):
        from services.environment_context import environment_context
        ctx = environment_context.get_time_context()
        assert "time" in ctx
        assert "date" in ctx
        assert "period" in ctx
        assert ctx["period"] in ["morning", "afternoon", "evening", "night"]

    def test_system_vitals_structure(self):
        from services.environment_context import environment_context
        vitals = environment_context.get_system_vitals()
        assert "cpu_percent" in vitals
        assert "ram_percent" in vitals
        assert "status" in vitals
        assert isinstance(vitals["cpu_percent"], (int, float))

    def test_context_string_not_empty(self):
        from services.environment_context import environment_context
        ctx_str = environment_context.get_context_string()
        assert isinstance(ctx_str, str)
        assert len(ctx_str) > 0
        assert "CPU" in ctx_str
        assert "RAM" in ctx_str

    def test_full_context_dict(self):
        from services.environment_context import environment_context
        ctx = environment_context.get_context()
        assert "time" in ctx
        assert "vitals" in ctx
        assert "weather" in ctx


class TestMetaCognition:
    """Tests for the internal monologue engine."""

    def test_monologue_returns_all_keys(self):
        from services.meta_cognition import meta_cognition
        result = meta_cognition.run_internal_monologue(
            query="Hello, how are you?"
        )
        assert "perception" in result
        assert "memory" in result
        assert "heuristic" in result
        assert "self_correction" in result
        assert "monologue_text" in result

    def test_perception_detects_greeting(self):
        from services.meta_cognition import meta_cognition
        result = meta_cognition.run_internal_monologue(query="Hello, how are you?")
        assert result["perception"]["literal_intent"] == "greeting_or_smalltalk"

    def test_perception_detects_destructive(self):
        from services.meta_cognition import meta_cognition
        result = meta_cognition.run_internal_monologue(query="delete all files")
        assert result["perception"]["literal_intent"] == "destructive_operation"

    def test_perception_detects_search(self):
        from services.meta_cognition import meta_cognition
        result = meta_cognition.run_internal_monologue(query="search for Python tutorials")
        assert result["perception"]["literal_intent"] == "information_retrieval"

    def test_self_correction_on_error_context(self):
        from services.meta_cognition import meta_cognition
        result = meta_cognition.run_internal_monologue(
            query="try again",
            agent_context="Previous step failed with timeout error"
        )
        assert result["self_correction"]["previous_failure"] is True
        assert result["self_correction"]["recovery_suggestion"] is not None

    def test_monologue_text_is_string(self):
        from services.meta_cognition import meta_cognition
        result = meta_cognition.run_internal_monologue(query="test query")
        assert isinstance(result["monologue_text"], str)
        assert "[Perception]" in result["monologue_text"]

    def test_record_action_result(self):
        from services.meta_cognition import meta_cognition
        meta_cognition.record_action_result(success=False, result="timeout error")
        result = meta_cognition.run_internal_monologue(query="next step")
        assert result["self_correction"]["previous_failure"] is True
        # Reset for other tests
        meta_cognition.record_action_result(success=True, result="ok")


class TestSecurityProtocol:
    """Tests for the security protocol challenge system."""

    def test_safe_query_passes(self):
        from safety_guard import security_protocol
        result = security_protocol.challenge_request("play some music")
        assert result["is_safe"] is True
        assert result["challenge_message"] == ""

    def test_critical_query_blocked(self):
        from safety_guard import security_protocol
        result = security_protocol.challenge_request("format c: drive")
        assert result["is_safe"] is False
        assert result["threat_level"] >= 10
        assert "Security Protocol" in result["challenge_message"]
        assert "Sir" in result["challenge_message"]

    def test_warning_query_flagged(self):
        from safety_guard import security_protocol
        result = security_protocol.challenge_request("delete my old photos")
        assert result["is_safe"] is False
        assert result["threat_level"] is not None
        assert result["challenge_message"] != ""

    def test_drop_table_critical(self):
        from safety_guard import security_protocol
        result = security_protocol.challenge_request("drop table users")
        assert result["is_safe"] is False
        assert "BLOCKED" in result["challenge_message"]


class TestSandboxEvolution:
    """Tests for capability gap detection."""

    def test_detects_pdf_gap(self):
        from services.sandbox_evolution import sandbox_evolution
        result = sandbox_evolution.detect_capability_gap("read pdf document")
        assert result is not None
        assert result["type"] == "tool_proposal"
        assert "PDF" in result["name"]
        assert "packages_required" in result

    def test_detects_qr_gap(self):
        from services.sandbox_evolution import sandbox_evolution
        result = sandbox_evolution.detect_capability_gap("generate qr code for this URL")
        assert result is not None
        assert "QR" in result["name"]

    def test_no_gap_for_normal_query(self):
        from services.sandbox_evolution import sandbox_evolution
        result = sandbox_evolution.detect_capability_gap("play my Spotify playlist")
        assert result is None

    def test_proposal_has_jarvis_message(self):
        from services.sandbox_evolution import sandbox_evolution
        result = sandbox_evolution.detect_capability_gap("extract text from image using ocr")
        assert result is not None
        assert "Sir" in result["jarvis_message"]
        assert "approval" in result["jarvis_message"].lower()

    def test_proposal_has_install_command(self):
        from services.sandbox_evolution import sandbox_evolution
        result = sandbox_evolution.propose_tool("read excel spreadsheet")
        assert result is not None
        assert result["install_command"].startswith("pip install")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
