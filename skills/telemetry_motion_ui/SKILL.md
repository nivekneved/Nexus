---
name: telemetry_motion_ui
description: Minimalist, choreographed, telemetry-synchronized UI & motion engineering for aiDeven. Eliminates generic admin backend templates in favor of living precision instrument interfaces.
---

# Telemetry Motion UI — aiDeven Design & Motion System

## Core Aesthetic Mandate
Never output generic "AI admin dashboard" boxes (flat gray tables, heavy borders, static badges, fake spinners).
Every aiDeven interface follows **Minimalist Instrument Craft**:
- **Editorial restraint:** Generous negative space, hairline borders (`rgba(255,255,255,0.07)`), subtle radial luminance, warm executive gold (`#d4af37`) and live emerald (`#10b981`) reserved strictly for real signal.
- **Typography:** Crisp hierarchy with `font-variant-numeric: tabular-nums` on every live metric so numbers never jitter when telemetry ticks.

## Real-Time Telemetry Synchronization Rules
1. **Motion Must Equal Signal:** Every animation is driven by real backend telemetry (HTTP latency in `ms`, DB quota %, compute load, live reply sync) — never decorative random loops.
2. **Latency-Synced Heartbeat:** Each monitored service's status beacon pulses at a cadence derived directly from its real measured latency (`1.8s` ultra-fast -> `3.6s` slower).
3. **Live Waveforms & Radial Gauges:** Plot rolling telemetry history as smooth SVG paths with subtle area gradients and spring-eased `stroke-dashoffset` radial arcs (`cubic-bezier(0.22, 1, 0.36, 1)`).
4. **Choreographed Entrance:** Stagger primary regions (`0ms -> 60ms -> 120ms -> 180ms`) using GPU-only `transform` and `opacity` transitions under `450ms`.
5. **Reduced-Motion Safe:** Always honor `@media (prefers-reduced-motion: reduce)`.
