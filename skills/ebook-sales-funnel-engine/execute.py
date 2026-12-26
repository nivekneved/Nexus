import json, time

def generate_ebook_sales_funnel(ebook_title: str, price_usd: float = 15.0) -> dict:
    clean_t = ebook_title.strip()
    price_mur = price_usd * 46.0
    return {
        "ok": True,
        "ebook_title": clean_t,
        "price_usd": price_usd,
        "price_mur": price_mur,
        "checkout_links": {
            "gumroad": f"https://devenpawaray.gumroad.com/l/{clean_t.lower().replace(' ', '_')}",
            "mcb_juice": f"mcbjuice://pay?phone=+23058169420&amount={price_mur}&ref={clean_t[:10].upper()}"
        },
        "email_funnel_5day": [
            {"day": 1, "subject": f"Welcome: Your {clean_t} PDF & Audio Workbook Download"},
            {"day": 3, "subject": f"Rule 07: Why most people fail before starting"},
            {"day": 5, "subject": f"Ready to take full command? Join the executive inner circle"}
        ],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")
    }



TOOLS = {"generate_ebook_sales_funnel": generate_ebook_sales_funnel}
