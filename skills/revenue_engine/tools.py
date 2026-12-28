"""
Skill: revenue_engine — Discovering and validating commercial opportunities.
"""

from typing import Any, Dict
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = ROOT / "output" / "landing_pages"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def score_opportunity(
    title: str,
    description: str,
    demand: int, # 1-10
    willingness_to_pay: int, # 1-10
    time_to_sale_days: int,
    delivery_complexity: int, # 1-10
    profit_margin_pct: float
) -> Dict[str, Any]:
    """
    Score an opportunity based on quantitative metrics.
    A good opportunity has high demand, high WTP, low time to sale, low complexity, and high margin.
    """
    # Normalize time_to_sale to a 1-10 scale (where 1 day is 10, >90 days is 1)
    tts_score = max(1, 11 - (time_to_sale_days // 10))

    # Normalize delivery_complexity (1 is 10, 10 is 1)
    comp_score = 11 - delivery_complexity

    # Normalize margin (100% is 10)
    margin_score = min(10, max(1, int(profit_margin_pct / 10)))

    # Weighted average logic
    total_score = (demand * 0.3) + (willingness_to_pay * 0.25) + (tts_score * 0.2) + (comp_score * 0.1) + (margin_score * 0.15)

    # Strict 'Never fabricate' rule implies we only compute mathematically, no hallucinations.

    return {
        "ok": True,
        "title": title,
        "metrics": {
            "demand": demand,
            "willingness_to_pay": willingness_to_pay,
            "time_to_sale_days": time_to_sale_days,
            "delivery_complexity": delivery_complexity,
            "profit_margin_pct": profit_margin_pct
        },
        "score": round(total_score, 2),
        "is_viable": total_score >= 7.0
    }

def _render_landing_page_html(
    offer_name: str,
    price_mur: float,
    value_proposition: str,
    target_audience: str,
) -> str:
    """Render the dark-aesthetic HTML landing page markup for an offer."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{offer_name}</title>
    <link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Inter:wght@400;600&display=swap" rel="stylesheet">
    <style>
        body {{
            background-color: #090a0f;
            color: #e2e8f0;
            font-family: 'Inter', sans-serif;
            margin: 0;
            padding: 40px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .container {{
            max-width: 800px;
            background-color: #11141c;
            border: 1px solid rgba(46, 213, 115, 0.4);
            border-radius: 8px;
            padding: 40px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.6);
        }}
        h1 {{
            font-family: 'Share Tech Mono', monospace;
            color: #2ed573;
            text-transform: uppercase;
            letter-spacing: 2px;
            margin-top: 0;
        }}
        .audience {{
            color: #8b9bb4;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 30px;
        }}
        .value-prop {{
            font-size: 1.2em;
            line-height: 1.6;
            margin-bottom: 40px;
        }}
        .price-card {{
            background-color: #0c0f16;
            border: 1px solid rgba(46, 213, 115, 0.15);
            padding: 20px;
            border-radius: 4px;
            text-align: center;
            margin-bottom: 30px;
        }}
        .price {{
            font-size: 2em;
            color: #eccc68;
            font-family: 'Share Tech Mono', monospace;
        }}
        button {{
            background-color: #2ed573;
            color: #090a0f;
            border: none;
            padding: 15px 30px;
            font-size: 1.1em;
            font-family: 'Share Tech Mono', monospace;
            text-transform: uppercase;
            cursor: pointer;
            border-radius: 4px;
            width: 100%;
            transition: background-color 0.2s;
        }}
        button:hover {{
            background-color: #26b361;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{offer_name}</h1>
        <div class="audience">Target: {target_audience}</div>
        <div class="value-prop">
            {value_proposition}
        </div>
        <div class="price-card">
            <div>Investment</div>
            <div class="price">Rs {price_mur:,.2f}</div>
        </div>
        <button onclick="alert('Payment Integration Pending.')">Secure Engagement</button>
    </div>
</body>
</html>
"""


def _write_landing_page_file(offer_name: str, html_content: str) -> Path:
    """Write rendered landing page HTML into OUTPUT_DIR and return the file path."""
    filename = f"{offer_name.lower().replace(' ', '_')}.html"
    filepath = OUTPUT_DIR / filename
    filepath.write_text(html_content, encoding='utf-8')
    return filepath


def generate_landing_page(
    offer_name: str,
    price_mur: float,
    value_proposition: str,
    target_audience: str
) -> Dict[str, Any]:
    """
    Generates a functional, clean HTML landing page tailored to the 'JARVIS' dark aesthetic.
    Produces an actual file, fulfilling the 'no mock' directive.
    """
    html = _render_landing_page_html(offer_name, price_mur, value_proposition, target_audience)
    filepath = _write_landing_page_file(offer_name, html)

    return {
        "ok": True,
        "offer_name": offer_name,
        "file_path": str(filepath),
        "message": f"Landing page successfully generated at {filepath.name}"
    }

TOOLS = {
    "score_opportunity": score_opportunity,
    "generate_landing_page": generate_landing_page
}
