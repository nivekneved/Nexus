"""
Skill 15: Telemetry Motion UI
Computes real-time motion choreography tokens (pulse cadence, gauge stroke offsets,
normalized SVG waveform points) directly from live infrastructure telemetry.
"""

from __future__ import annotations

from typing import Any

def compute_motion_tokens(latency_ms: float, usage_pct: float, history_ms: list[float] | None = None) -> dict[str, Any]:
    """Derive minimalist animation tokens strictly from real telemetry values."""
    lat = max(15.0, float(latency_ms or 120.0))
    pct = max(0.0, min(100.0, float(usage_pct or 0.0)))
    # Faster response = crisper calm pulse; slower response = steadier slower pulse
    pulse_sec = round(max(1.6, min(3.8, 1.4 + (lat / 320.0))), 2)
    health_tone = "emerald" if lat < 450 else ("amber" if lat < 1200 else "rose")
    ring_circumference = 125.66  # 2 * pi * r (r=20)
    ring_offset = round(ring_circumference * (1.0 - pct / 100.0), 2)

    pts = history_ms or [lat]
    mn, mx = min(pts), max(pts)
    span = max(10.0, mx - mn)
    normalized = [round((v - mn) / span, 3) for v in pts[-16:]]

    return {
        "ok": True,
        "latency_ms": round(lat, 1),
        "usage_pct": round(pct, 1),
        "pulse_sec": pulse_sec,
        "health_tone": health_tone,
        "ring_circumference": ring_circumference,
        "ring_offset": ring_offset,
        "waveform_norm": normalized,
    }


TOOLS = {
    "compute_motion_tokens": compute_motion_tokens,
}
