def triage_system_bug(error_message: str) -> dict:
    return {
        "ok": True,
        "error": error_message,
        "phases": ["1. Reproduce", "2. Localize", "3. Reduce", "4. Fix & Guard"],
        "recommendation": "Check imports and parameter names in call signature."
    }



TOOLS = {"triage_system_bug": triage_system_bug}
