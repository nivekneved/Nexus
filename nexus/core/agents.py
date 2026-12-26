"""
Specialized Agents for aiDeven Orchestrator.
"""
from typing import Any, Dict
from nexus.core.database import Task
from nexus.core.policy_engine import PermissionLevel
from nexus.core.orchestrator import AgentInterface

# Import specific tools to allow agents to execute real tasks
from skills.revenue_engine.tools import score_opportunity, generate_landing_page
from skills.payment_gateway.tools import record_verified_payment, get_revenue_metrics
from skills.rapid_cashflow_hunter.tools import draft_warm_outreach

class MarketIntelligenceAgent(AgentInterface):
    def __init__(self):
        super().__init__("Market_Intelligence_Agent", PermissionLevel.AUTONOMOUS)

    def execute(self, task: Task) -> Dict[str, Any]:
        """Executes research and scoring tasks."""
        if "score" in task.title.lower() or "opportunity" in task.title.lower():
            # In real mode, LLM extracts these params. Using defaults for vertical slice.
            res = score_opportunity(
                title="B2B Compliance Audit",
                description="DPA 2017 risk assessment for local SMEs.",
                demand=8, willingness_to_pay=7, time_to_sale_days=14, delivery_complexity=3, profit_margin_pct=90.0
            )
            return res
        return {"ok": True, "result": "Market intelligence gathered."}

class RevenueAgent(AgentInterface):
    def __init__(self):
        super().__init__("Revenue_Agent", PermissionLevel.LIMITED_EXECUTION)

    def execute(self, task: Task) -> Dict[str, Any]:
        if "landing page" in task.title.lower():
            res = generate_landing_page(
                offer_name="48-Hour Executive IT Architecture Audit",
                price_mur=35000,
                value_proposition="We work alongside local teams to deliver clean 14-day turnkey setups and flat-fee risk audits—giving you total ownership of your source code and data sovereignty from Day 1.",
                target_audience="Executive Directors, SME Founders, Operations Leaders"
            )
            return res

        if "metrics" in task.title.lower() or "revenue" in task.title.lower():
            return get_revenue_metrics()

        return {"ok": True, "result": "Revenue opportunity analyzed."}

class SalesAgent(AgentInterface):
    def __init__(self):
        super().__init__("Sales_Agent", PermissionLevel.EXTERNAL_APPROVAL)

    def execute(self, task: Task) -> Dict[str, Any]:
        if "draft" in task.title.lower():
            # Drafting is Level 0/1 usually, but assigned to Sales
            res = draft_warm_outreach(
                contact_name="Director",
                company="Target Corp",
                industry="financial",
                offer="48h_audit",
                language="en"
            )
            return {"ok": True, "draft": res}

        if "send" in task.title.lower():
            # This triggers EXTERNAL_APPROVAL in orchestrator
            return {"ok": True, "result": "Message dispatched successfully."}

        return {"ok": True, "result": "Sales task completed."}
