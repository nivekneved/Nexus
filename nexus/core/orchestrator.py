"""
Central Agent Orchestrator & CEO Agent for aiDeven.
"""
from typing import Any, Dict, List
import json
from datetime import datetime, timezone

from nexus.core.database import SessionLocal, Task, AgentRun, AuditLog, Objective
from nexus.core.policy_engine import HumanOperatingPolicy, PermissionLevel

class AgentInterface:
    """Base contract for all specialized agents."""

    def __init__(self, name: str, permission_level: int):
        self.name = name
        self.permission_level = permission_level
        self.memory: Dict[str, Any] = {}

    def analyze(self, objective: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the objective and determine if this agent can handle it."""
        raise NotImplementedError

    def execute(self, task: Task) -> Dict[str, Any]:
        """Execute the task. Must enforce permissions."""
        raise NotImplementedError

class CEOAgent(AgentInterface):
    """The central intelligence that understands objectives and delegates work."""

    def __init__(self):
        super().__init__("CEO_Agent", PermissionLevel.RESTRICTED)

    def analyze(self, objective: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Break down a high-level objective into actionable tasks."""
        # In a full implementation, this would call the LLM.
        # For the vertical slice, we return a deterministic plan.
        plan = []
        obj_low = objective.lower()
        if "research" in obj_low or "score" in obj_low:
            plan.append({
                "title": f"Score opportunity: {objective}",
                "assigned_agent": "Market_Intelligence_Agent",
                "permission_level": PermissionLevel.AUTONOMOUS
            })
        if "landing page" in obj_low or "offer" in obj_low:
            plan.append({
                "title": f"Generate landing page for: {objective}",
                "assigned_agent": "Revenue_Agent",
                "permission_level": PermissionLevel.LIMITED_EXECUTION
            })
        if "metrics" in obj_low or "revenue" in obj_low:
            plan.append({
                "title": f"Fetch revenue metrics",
                "assigned_agent": "Revenue_Agent",
                "permission_level": PermissionLevel.AUTONOMOUS
            })
        if "reach out" in obj_low or "email" in obj_low:
            plan.append({
                "title": f"Draft outreach for: {objective}",
                "assigned_agent": "Sales_Agent",
                "permission_level": PermissionLevel.AUTONOMOUS
            })
            plan.append({
                "title": f"Send outreach for: {objective}",
                "assigned_agent": "Sales_Agent",
                "permission_level": PermissionLevel.EXTERNAL_APPROVAL
            })

        if not plan:
            plan.append({
                "title": f"Analyze objective feasibility: {objective}",
                "assigned_agent": "CEO_Agent",
                "permission_level": PermissionLevel.AUTONOMOUS
            })

        return {"ok": True, "plan": plan}

    def execute(self, task: Task) -> Dict[str, Any]:
        """CEO Agent mostly delegates, but can perform high-level analysis."""
        return {"ok": True, "result": "Objective analyzed and delegated."}

from nexus.core.agents import MarketIntelligenceAgent, RevenueAgent, SalesAgent

class Orchestrator:
    """Coordinates work between the CEO Agent and specialized agents, managing the task queue."""

    def __init__(self):
        self.ceo = CEOAgent()
        self.agents: Dict[str, AgentInterface] = {
            self.ceo.name: self.ceo,
            "Market_Intelligence_Agent": MarketIntelligenceAgent(),
            "Sales_Agent": SalesAgent(),
            "Revenue_Agent": RevenueAgent()
        }

    def register_agent(self, agent: AgentInterface):
        self.agents[agent.name] = agent

    def ingest_objective(self, title: str, description: str = "") -> int:
        """Receive a new objective, create it in the DB, and have the CEO plan it."""
        with SessionLocal() as db:
            obj = Objective(title=title, description=description, status="active")
            db.add(obj)
            db.commit()
            db.refresh(obj)

            # CEO analyzes and creates the plan
            analysis = self.ceo.analyze(title, {})

            for t_data in analysis.get("plan", []):
                task = Task(
                    objective_id=obj.id,
                    title=t_data["title"],
                    assigned_agent=t_data.get("assigned_agent", "CEO_Agent"),
                    permission_level_required=t_data.get("permission_level", 0),
                    status="queued"
                )
                db.add(task)

            db.commit()
            return obj.id

    def execute_next_task(self) -> Dict[str, Any]:
        """Fetch the next queued task and execute it via the assigned agent."""
        with SessionLocal() as db:
            task = db.query(Task).filter(Task.status == "queued").order_by(Task.id.asc()).first()
            if not task:
                return {"ok": False, "message": "No queued tasks."}

            agent = self.agents.get(task.assigned_agent)
            if not agent:
                task.status = "failed"
                task.failure_reason = f"Assigned agent '{task.assigned_agent}' not found."
                db.commit()
                return {"ok": False, "error": task.failure_reason}

            task.status = "processing"
            db.commit()

            run = AgentRun(task_id=task.id, agent_name=agent.name, status="running")
            db.add(run)
            db.commit()
            db.refresh(run)

            # --- PERMISSION & POLICY CHECK ---
            context = json.loads(task.context_data_json)
            try:
                HumanOperatingPolicy.validate_agent_action(
                    agent.name, "execute_task", task.permission_level_required, context
                )

                if task.permission_level_required >= PermissionLevel.EXTERNAL_APPROVAL or context.get("requires_approval"):
                    task.status = "requires_approval"
                    run.status = "blocked"
                    run.ended_at = datetime.now(timezone.utc)

                    log = AuditLog(
                        agent_run_id=run.id,
                        action_type="permission_blocked",
                        permission_level=task.permission_level_required,
                        details_json=json.dumps({"reason": "External action requires operator approval."})
                    )
                    db.add(log)
                    db.commit()
                    return {"ok": True, "status": "requires_approval", "task_id": task.id}

                # 2. Execute Task
                result = agent.execute(task)

                task.status = "completed" if result.get("ok") else "failed"
                task.result_data_json = json.dumps(result)
                if not result.get("ok"):
                    task.failure_reason = result.get("error", "Unknown error during execution")

                run.status = "success" if result.get("ok") else "failed"
                run.ended_at = datetime.now(timezone.utc)

                # Log success
                log = AuditLog(
                    agent_run_id=run.id,
                    action_type="task_executed",
                    permission_level=task.permission_level_required,
                    details_json=json.dumps({"result": result})
                )
                db.add(log)
                db.commit()

                return {"ok": True, "status": task.status, "task_id": task.id, "result": result}

            except Exception as e:
                task.status = "failed"
                task.failure_reason = str(e)
                run.status = "failed"
                run.ended_at = datetime.now(timezone.utc)

                log = AuditLog(
                    agent_run_id=run.id,
                    action_type="execution_error",
                    permission_level=task.permission_level_required,
                    details_json=json.dumps({"error": str(e)})
                )
                db.add(log)
                db.commit()
                return {"ok": False, "error": str(e)}

orchestrator = Orchestrator()
