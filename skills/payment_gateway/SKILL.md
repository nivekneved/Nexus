---
name: payment_gateway
description: Manages verified payment tracking and initiates real financial tracking. Prevents hallucination of revenue.
---

# Skill: Payment Gateway

Tracks verified payments to establish the "FIRST DOLLAR" dashboard.
Strictly adheres to the rule: "Only verified payment records count as revenue. Never fabricate."

## Exported Tools
- `record_verified_payment`: Records a payment in the database only if a valid transaction reference is provided.
- `get_revenue_metrics`: Retrieves real, verified revenue totals from the database.
