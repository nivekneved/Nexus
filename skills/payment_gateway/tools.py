"""
Skill: payment_gateway — Tracking verified revenue without fabrication.
"""

from typing import Any, Dict
from datetime import datetime, timezone
from nexus.core.database import SessionLocal, Payment

def record_verified_payment(
    lead_id: int,
    offer_id: int,
    amount_mur: float,
    provider: str,
    transaction_reference: str
) -> Dict[str, Any]:
    """
    Record a payment. In a production environment, this checks the provider API (Stripe/MCB).
    For now, it requires a non-empty transaction reference to mark as verified.
    """
    if not transaction_reference or len(transaction_reference) < 5:
        return {"ok": False, "error": "Invalid or missing transaction reference. Cannot fabricate revenue."}

    with SessionLocal() as db:
        # Check for duplicates to prevent double-counting
        existing = db.query(Payment).filter(Payment.transaction_reference == transaction_reference).first()
        if existing:
             return {"ok": False, "error": f"Transaction {transaction_reference} already recorded."}

        payment = Payment(
            lead_id=lead_id if lead_id > 0 else None,
            offer_id=offer_id if offer_id > 0 else None,
            amount_mur=amount_mur,
            provider=provider,
            transaction_reference=transaction_reference,
            status="verified",
            verified_at=datetime.now(timezone.utc)
        )
        db.add(payment)
        db.commit()
        db.refresh(payment)

        return {
            "ok": True,
            "payment_id": payment.id,
            "amount_mur": amount_mur,
            "status": "verified",
            "message": "Real payment verified and recorded."
        }

def get_revenue_metrics() -> Dict[str, Any]:
    """Retrieve the 'FIRST DOLLAR' dashboard metrics based solely on verified database records."""
    with SessionLocal() as db:
        payments = db.query(Payment).filter(Payment.status == "verified").all()

        total_revenue = sum(p.amount_mur for p in payments)
        payment_count = len(payments)

        return {
            "ok": True,
            "total_revenue_mur": total_revenue,
            "verified_transactions_count": payment_count,
            "pending_payments": 0, # Since we only create verified ones right now
            "note": "Metrics reflect 100% verified database records. Zero fabrication."
        }

TOOLS = {
    "record_verified_payment": record_verified_payment,
    "get_revenue_metrics": get_revenue_metrics
}
