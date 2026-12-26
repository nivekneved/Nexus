# SKILL: `email_deliverability_shield` (Bounce & Sender Reputation Shield)

## PURPOSE
Protect **Karuna Deven Pawaray**'s Gmail / SMTP sender reputation from bans by blocking dead, malformed, synthetic, disposable, or no-MX email addresses before sending, and by batch-verifying unverified domains in `mau.db`.

## Tools
1. `email_health_report()` — Live counts of `mau.db` email syntax, MX verification, synthetic quarantine, and suppressed targets.
2. `validate_recipient_email(email, check_mx=True)` — Pre-send syntax, synthetic/disposable, suppression, and DNS MX check.
3. `batch_verify_unverified_mx(limit=100)` — Live DNS MX verification across unverified `mau.db` contacts; marks `mx_valid=1` on live domains and suppresses dead/no-MX domains.
4. `sanitize_dead_emails()` — Cleans malformed email syntax, quarantines synthetic placeholder rows, and imports bounced targets from `conversations.db`.
5. `list_suppressed_emails(limit=50)` — Lists suppressed emails and domains in `email_suppression`.
