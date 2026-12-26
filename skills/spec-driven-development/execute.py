def create_prd_spec(feature_title: str) -> dict:
    return {
        "ok": True,
        "spec_title": feature_title,
        "boundaries": ["No regression", "Zero breaking changes", "100% test coverage"],
        "verification_steps": ["npx tsc --noEmit", "python -m unittest discover tests"]
    }



TOOLS = {"create_prd_spec": create_prd_spec}
