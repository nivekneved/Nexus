import json, time

def record_instinct_memory(instinct_name: str, pattern: str) -> dict:
    return {"ok": True, "instinct": instinct_name, "pattern": pattern, "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")}



TOOLS = {"record_instinct_memory": record_instinct_memory}
