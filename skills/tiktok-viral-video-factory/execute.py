import json
import time
import httpx
import os

def generate_tiktok_script(product_name: str, target_audience: str = "entrepreneurs", duration_sec: int = 30) -> dict:
    """Generate a high-retention, non-mediocre TikTok script using local Ollama."""
    clean_p = product_name.strip()

    # The Master Storytelling Prompt
    system_prompt = f"""You are an elite TikTok and Short-Form Video Director.
Your client is Karuna Deven Pawaray, an Executive IT Architect (20+ yrs experience in Mauritius/Malaysia).
He is tired of mediocre storytelling and amateur cinematic scenes. He wants RAW AUTHORITY, ZERO FLUFF, and SOCRATIC STORYTELLING that challenges the viewer's assumptions instantly.

Create a {duration_sec}-second script for the product/service: '{clean_p}'.
Target Audience: {target_audience}.

Return ONLY valid JSON with no markdown formatting or extra text. Use this exact structure:
{{
  "visual_hook_0_3s": "Describe a striking, non-cringy visual opening to hook attention.",
  "cinematic_direction": "Brief direction on lighting, camera angle, and Deven's posture (e.g., dark background, direct eye contact).",
  "on_screen_text": "The punchy text overlay for the first 3 seconds.",
  "voiceover_audio_script": "The spoken script. Must be authoritative, logical, and cut straight to the point.",
  "call_to_action_cta": "Clear instruction to click the link in bio.",
  "hashtags": ["#tag1", "#tag2", "#tag3"]
}}"""

    # Try hitting Local Ollama first for dynamic generation
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")

    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.post(
                f"{ollama_url}/api/generate",
                json={
                    "model": model,
                    "prompt": system_prompt,
                    "stream": False,
                    "format": "json"
                }
            )
            if r.status_code == 200:
                resp_json = json.loads(r.json().get("response", "{}"))
                return {
                    "ok": True,
                    "product": clean_p,
                    "duration_sec": duration_sec,
                    "format": "9:16 Vertical Video (Dynamic AI Generation)",
                    "script": resp_json,
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")
                }
    except Exception as e:
        print(f"Ollama generation failed: {e}")

    # High-End Fallback if Ollama is off
    return {
        "ok": True,
        "product": clean_p,
        "duration_sec": duration_sec,
        "format": "9:16 Vertical Video (Elite Fallback)",
        "script": {
            "visual_hook_0_3s": "Camera starts slightly low-angle. Deven is seated in a dark, minimalist office. He closes a laptop decisively.",
            "cinematic_direction": "Moody, high-contrast lighting. No cheesy transitions. Pure executive presence.",
            "on_screen_text": f"Stop playing games with your business. Here is the truth about {clean_p}.",
            "voiceover_audio_script": f"Most people think they need more motivation. They don't. They need a system. If you are tired of mediocre results, {clean_p} is the exact architecture you are missing. No fluff. Just execution.",
            "call_to_action_cta": f"Tap the link in my bio to get {clean_p} right now.",
            "hashtags": ["#executive", "#mauritius", "#businessowner", "#noexcuses", "#aideven"]
        },
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")
    }



TOOLS = {"generate_tiktok_script": generate_tiktok_script}
