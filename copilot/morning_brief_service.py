"""
aiDeven Executive Morning Brief Service (Lightweight & Mauritius-First)
-----------------------------------------------------------------------
1. Live Mauritius Weather, Cyclone Class I-IV & Torrential Rain Monitor (cached 10m).
2. Mauritius Public Holidays & Ministry of Education School Holiday Monitor.
3. Daily Executive Humor (backward-compatible helper).
"""

from __future__ import annotations
import logging

import time
from datetime import date, datetime
from typing import Any

import httpx
from nexus.core.http_pool import http_get

JOKES = [
    "A developer goes to a bakery in Port Louis. His wife says: 'Buy a pain maison, and if they have gateaux piment, buy 10.' He comes back with 10 pain maison. Wife asks: 'Why did you buy 10?' He replies: 'Because they had gateaux piment.'",
    "Why did the CTO bring a ladder to the board meeting? Because he wanted to reach the high-level architecture.",
    "A database administrator walks into a restaurant in Grand Baie, approaches two tables, and asks: 'May I join you?'",
    "An IT Director's favorite Mauritian tea? Re-try Tea (Retry-T).",
    "How many software architects does it take to change a lightbulb? None — they just declare the room dark-mode standard.",
]

# Fixed & official Mauritius public holidays (2026-2027)
MAURITIUS_HOLIDAYS: dict[tuple[int, int, int], str] = {
    (2026, 1, 1): "New Year's Day",
    (2026, 1, 2): "New Year Holiday",
    (2026, 2, 1): "Abolition of Slavery",
    (2026, 2, 1): "Thaipoosam Cavadee",
    (2026, 2, 15): "Maha Shivaratree",
    (2026, 2, 17): "Chinese Spring Festival",
    (2026, 3, 12): "National Day",
    (2026, 3, 20): "Eid-ul-Fitr",
    (2026, 3, 19): "Ugaadi",
    (2026, 5, 1): "Labour Day",
    (2026, 8, 15): "Assumption of the Blessed Virgin Mary",
    (2026, 9, 14): "Ganesh Chaturthi",
    (2026, 11, 1): "All Saints Day",
    (2026, 11, 2): "Arrival of Indentured Labourers",
    (2026, 11, 8): "Divali",
    (2026, 12, 25): "Christmas Day",
    (2027, 1, 1): "New Year's Day",
    (2027, 1, 2): "New Year Holiday",
    (2027, 1, 22): "Thaipoosam Cavadee",
    (2027, 2, 1): "Abolition of Slavery",
    (2027, 2, 6): "Chinese Spring Festival",
    (2027, 3, 6): "Maha Shivaratree",
    (2027, 3, 10): "Eid-ul-Fitr",
    (2027, 3, 12): "National Day",
    (2027, 4, 7): "Ugaadi",
    (2027, 5, 1): "Labour Day",
    (2027, 8, 15): "Assumption of the Blessed Virgin Mary",
    (2027, 9, 4): "Ganesh Chaturthi",
    (2027, 10, 29): "Divali",
    (2027, 11, 1): "All Saints Day",
    (2027, 11, 2): "Arrival of Indentured Labourers",
    (2027, 12, 25): "Christmas Day",
}

# Standard Mauritius Ministry of Education school holiday windows (month, day)
SCHOOL_HOLIDAY_RANGES: tuple[tuple[tuple[int, int], tuple[int, int], str], ...] = (
    ((1, 1), (1, 11), "Summer School Holiday"),
    ((4, 4), (4, 19), "Term 1 School Holiday"),
    ((7, 18), (8, 9), "Winter School Holiday"),
    ((11, 7), (12, 31), "Summer School Holiday"),
)

_WEATHER_CACHE: dict[str, Any] = {"ts": 0.0, "data": None}
_WEATHER_TTL_SEC = 600.0

def get_daily_joke() -> str:
    return JOKES[datetime.now().timetuple().tm_yday % len(JOKES)]

def get_mauritius_calendar_status(today: date | None = None) -> dict[str, Any]:
    """Return Mauritius public holiday, school holiday status, and next upcoming public holiday."""
    d = today or date.today()
    key = (d.year, d.month, d.day)
    holiday_name = MAURITIUS_HOLIDAYS.get(key)

    school_holiday_label = ""
    md = (d.month, d.day)
    for start_md, end_md, label in SCHOOL_HOLIDAY_RANGES:
        if start_md <= md <= end_md:
            school_holiday_label = label
            break

    upcoming = sorted(
        (date(y, m, day), name)
        for (y, m, day), name in MAURITIUS_HOLIDAYS.items()
        if date(y, m, day) > d
    )
    next_holiday = ""
    next_days = None
    if upcoming:
        nh_date, nh_name = upcoming[0]
        next_days = (nh_date - d).days
        next_holiday = f"{nh_name} ({nh_date.strftime('%d %b')}, in {next_days}d)"

    is_weekend = d.weekday() >= 5
    return {
        "ok": True,
        "date": d.isoformat(),
        "is_weekend": is_weekend,
        "is_public_holiday": bool(holiday_name),
        "public_holiday_name": holiday_name or "",
        "is_school_holiday": bool(school_holiday_label),
        "school_status": school_holiday_label or ("Weekend" if is_weekend else "School Term"),
        "next_public_holiday": next_holiday,
        "next_public_holiday_days": next_days,
    }

def get_mauritius_weather_alerts() -> dict[str, Any]:
    """Fetch live Mauritius weather (temp, rain mm/h, wind & gusts) with 10-minute cache."""
    now = time.time()
    if _WEATHER_CACHE["data"] is not None and (now - _WEATHER_CACHE["ts"]) < _WEATHER_TTL_SEC:
        return _WEATHER_CACHE["data"]

    try:
        r = http_get(
            "https://api.open-meteo.com/v1/forecast"
            "?latitude=-20.1609&longitude=57.5012"
            "&current=temperature_2m,rain,weather_code,wind_speed_10m,wind_gusts_10m",
            timeout=2.0,
        )
        if r.status_code == 200:
            cw = r.json().get("current", {})
            temp = round(float(cw.get("temperature_2m", 26.0)), 1)
            wind = round(float(cw.get("wind_speed_10m", 15.0)), 1)
            gusts = round(float(cw.get("wind_gusts_10m", wind)), 1)
            rain = round(float(cw.get("rain", 0.0)), 1)
            code = int(cw.get("weather_code", 0))
            peak_wind = max(wind, gusts)

            if peak_wind >= 120.0:
                level, title = "SEVERE", "CYCLONE CLASS IV ALERT — MAURITIUS"
                desc = f"Gusts {peak_wind} km/h · Rain {rain} mm/h · Suspend travel & operations."
            elif peak_wind >= 90.0:
                level, title = "HIGH", "CYCLONE CLASS III ALERT — MAURITIUS"
                desc = f"Gusts {peak_wind} km/h · Rain {rain} mm/h · Stay indoors."
            elif peak_wind >= 65.0:
                level, title = "MODERATE", "CYCLONE CLASS II / STRONG WIND — MAURITIUS"
                desc = f"Gusts {peak_wind} km/h · Rain {rain} mm/h · Monitor MMS bulletins."
            elif rain >= 10.0 or code in (65, 82, 95, 96, 99):
                level, title = "HIGH", "TORRENTIAL RAIN / STORM WARNING — MAURITIUS"
                desc = f"Rain {rain} mm/h · {temp}°C · Wind {wind} km/h · Flash-flood risk."
            elif rain >= 2.0 or code in (61, 63, 80, 81):
                level, title = "MODERATE", "HEAVY RAIN WATCH — MAURITIUS"
                desc = f"Rain {rain} mm/h · {temp}°C · Wind {wind} km/h."
            else:
                level, title = "NONE", "FINE WEATHER — MAURITIUS"
                desc = f"{temp}°C · Wind {wind} km/h · Rain {rain} mm/h"

            data = {
                "ok": True,
                "level": level,
                "title": title,
                "details": desc,
                "temp_c": temp,
                "wind_kmh": wind,
                "gusts_kmh": gusts,
                "rain_mm": rain,
            }
            _WEATHER_CACHE["ts"] = now
            _WEATHER_CACHE["data"] = data
            return data
    except Exception as _exc:
        logging.getLogger(__name__).debug("%s", _exc)

    return {
        "ok": True,
        "level": "NONE",
        "title": "MAURITIUS WEATHER (OFFLINE)",
        "details": "26.0°C · Wind 14 km/h (offline fallback)",
        "temp_c": 26.0,
        "wind_kmh": 14.0,
        "gusts_kmh": 14.0,
        "rain_mm": 0.0,
    }
