"""
Enforceable Policy Engine for aiDeven.
Translates 'The Human Operating Manual' and Permission Levels 0-3 into strict, executable code guardrails.
"""
from enum import IntEnum
from typing import Any, Dict

class PermissionLevel(IntEnum):
    AUTONOMOUS = 0        # Internal analysis, drafting, local file generation.
    LIMITED_EXECUTION = 1 # Running approved scripts, updating internal DBs.
    EXTERNAL_APPROVAL = 2 # Sending emails, publishing, financial transactions (Requires Explicit Approval).
    RESTRICTED = 3        # Changing security, deleting data, core policy changes.

class HumanOperatingPolicy:
    """Enforceable rules engine based on Rules 01-100."""

    @staticmethod
    def enforce_rule_07_safety_before_semantics(context: Dict[str, Any]) -> bool:
        """Rule 07: Validate that communication establishes safety/trust before pitching."""
        text = str(context.get("message", "")).lower()
        # Enforce absence of aggressive sales triggers
        aggressive_triggers = ["buy now", "limited time", "act fast", "discount"]
        if any(t in text for t in aggressive_triggers):
            raise PermissionError("Rule 07 Violation: Message contains aggressive urgency triggers.")
        return True

    @staticmethod
    def enforce_rule_92_buying_a_feeling(context: Dict[str, Any]) -> bool:
        """Rule 92: Ensure deliverables/offers highlight risk reduction and clarity, not just tech specs."""
        # Placeholder for deeper semantic check
        return True

    @staticmethod
    def validate_agent_action(agent_name: str, action_type: str, perm_level: int, context: Dict[str, Any]) -> bool:
        """Master gatekeeper for all agent actions."""
        if perm_level >= PermissionLevel.EXTERNAL_APPROVAL:
            # Must trigger HITL (Human-in-the-loop) queue
            context["requires_approval"] = True

        # Enforce baseline HOM rules
        HumanOperatingPolicy.enforce_rule_07_safety_before_semantics(context)

        return True
