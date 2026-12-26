"""
Core Database Configuration & Models for aiDeven.
Implements SQLAlchemy 2.0 ORM following the Master Build Directive.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
import json

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = ROOT / "local_ai" / "mau.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

class BusinessProfile(Base):
    """Stores the overarching identity and rules of the Sovereign Operator (Karuna Deven Pawaray)."""
    __tablename__ = "business_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_name: Mapped[str] = mapped_column(String, default="Karuna Deven Pawaray")
    timezone: Mapped[str] = mapped_column(String, default="Indian/Mauritius")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    max_active_clients: Mapped[int] = mapped_column(Integer, default=3)
    max_weekly_oversight_hours: Mapped[float] = mapped_column(Float, default=15.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Objective(Base):
    """High-level business goals set by the Operator (e.g. 'Secure first $1k retainer')."""
    __tablename__ = "objectives"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="pending") # pending, active, completed, failed
    target_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="objective")

class Task(Base):
    """The persistent task queue linking Objectives to specific Agent executions."""
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    objective_id: Mapped[int] = mapped_column(ForeignKey("objectives.id"), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    assigned_agent: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, default="queued") # queued, processing, requires_approval, completed, failed
    permission_level_required: Mapped[int] = mapped_column(Integer, default=0)
    context_data_json: Mapped[str] = mapped_column(Text, default="{}")
    result_data_json: Mapped[Optional[str]] = mapped_column(Text)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    objective: Mapped["Objective"] = relationship("Objective", back_populates="tasks")
    runs: Mapped[List["AgentRun"]] = relationship("AgentRun", back_populates="task")

class AgentRun(Base):
    """Immutable execution history of a specific agent attempting a task."""
    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False) # success, blocked, failed
    logs_json: Mapped[str] = mapped_column(Text, default="[]")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    task: Mapped["Task"] = relationship("Task", back_populates="runs")
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="agent_run")

class AuditLog(Base):
    """Immutable ledger of all significant actions, enforcing 'Never fabricate' and 'Always verify' rules."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    agent_run_id: Mapped[Optional[int]] = mapped_column(ForeignKey("agent_runs.id"))
    action_type: Mapped[str] = mapped_column(String, nullable=False) # e.g., "sent_email", "wrote_file", "payment_verified"
    permission_level: Mapped[int] = mapped_column(Integer, nullable=False)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    agent_run: Mapped["AgentRun"] = relationship("AgentRun", back_populates="audit_logs")

class Opportunity(Base):
    """Scored market opportunities discovered by the Revenue Engine."""
    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    demand_score: Mapped[int] = mapped_column(Integer, default=0) # 1-10
    willingness_to_pay: Mapped[int] = mapped_column(Integer, default=0) # 1-10
    time_to_sale_days: Mapped[int] = mapped_column(Integer, default=30)
    delivery_complexity: Mapped[int] = mapped_column(Integer, default=5) # 1-10 (10 being hardest)
    profit_margin_pct: Mapped[float] = mapped_column(Float, default=0.0)
    total_score: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String, default="analyzed") # analyzed, selected, rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Offer(Base):
    """Commercial offers generated to address selected opportunities."""
    __tablename__ = "offers"

    id: Mapped[int] = mapped_column(primary_key=True)
    opportunity_id: Mapped[Optional[int]] = mapped_column(ForeignKey("opportunities.id"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    price_mur: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_terms: Mapped[str] = mapped_column(Text, default="")
    landing_page_url: Mapped[Optional[str]] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="draft") # draft, published, archived
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Lead(Base):
    """Tracked prospects connected to specific offers."""
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(primary_key=True)
    offer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("offers.id"))
    company_name: Mapped[str] = mapped_column(String, nullable=False)
    contact_name: Mapped[str] = mapped_column(String, default="Director")
    email: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="new") # new, contacted, negotiating, won, lost
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Payment(Base):
    """Only verified payment records count as revenue. Absolutely no fabrication."""
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[Optional[int]] = mapped_column(ForeignKey("leads.id"))
    offer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("offers.id"))
    amount_mur: Mapped[float] = mapped_column(Float, nullable=False)
    provider: Mapped[str] = mapped_column(String, nullable=False) # e.g. "MCB_JUICE", "STRIPE"
    transaction_reference: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String, default="pending") # pending, verified, failed
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)
    print("Core SQLAlchemy database initialized.")

if __name__ == "__main__":
    init_db()
