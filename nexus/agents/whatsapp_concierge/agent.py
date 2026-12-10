# -*- coding: utf-8 -*-
"""
Nexus™ WhatsApp AI Concierge Agent
=============================================================================
Autonomous sovereign WhatsApp agent. Handles inbound client inquiries,
books appointments (real estate, medical), and dispatches executive alerts natively.
"""

import os
import json
import httpx
import logging
from typing import Dict, Any, List
from core.base_agent import BaseAgent
from core.whatsapp_gateway import whatsapp_gateway, load_whatsapp_config

try:
    import google.generativeai as genai
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    if GEMINI_API_KEY:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-2.5-flash')
    else:
        model = None
except ImportError:
    model = None

class WhatsAppConciergeAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="whatsapp_concierge",
            name="Nexus WhatsApp AI Concierge",
            description="Autonomous sovereign WhatsApp agent. Natively handles outbound pitches, inbound negotiations, and VIP notifications.",
            icon="message-circle",
            schedule_minutes=5  # Polling aggressively for active conversations
        )
        self.config = {
            "AUTO_REPLY_ENABLED": True,
            "MAX_MESSAGES_PER_HOUR": 50,
        }
        self.stats = {
            "messages_sent": 0,
            "inbound_handled": 0,
            "appointments_booked": 0
        }
        # Keep track of handled message IDs to avoid infinite loops
        self.handled_messages = set()

    def _analyze_and_draft_reply(self, sender_phone: str, message_body: str) -> Dict[str, Any]:
        if not model:
            return {"should_reply": False}

        prompt = f"""
You are Kingsley Vance Maurya, Director of Operations at Nexus AI Solutions in Mauritius.
You are negotiating via WhatsApp with a potential client. You previously pitched the Nexus WhatsApp AI Concierge.

Prospect Phone: {sender_phone}
Prospect Message: {message_body}

Task:
1. If they say "no", "stop", or are uninterested -> do not reply.
2. If they have a question, are positive, or want to move forward -> draft a sharp, authoritative, and concise WhatsApp reply (max 3-4 sentences).
3. Push them to secure the lifetime license via this exact $1.00 USD test link: https://www.paypal.com/ncp/payment/B4SASTZDVFXY4
4. Keep the tone elite and direct. Sign off as "- Kingsley Vance Maurya".

Return ONLY a valid JSON object:
{{
    "should_reply": true/false,
    "reply_body": "..."
}}
"""
        try:
            response = model.generate_content(prompt)
            raw_json = response.text.strip()
            if raw_json.startswith('```json'): raw_json = raw_json[7:-3]
            elif raw_json.startswith('```'): raw_json = raw_json[3:-3]
            return json.loads(raw_json)
        except Exception as e:
            self.log(step="AI Error", file_used="whatsapp_concierge", message=str(e), level="ERROR")
            return {"should_reply": False}

    def run_cycle(self) -> Dict[str, Any]:
        self.log(
            step="WhatsApp Polling",
            file_used="whatsapp_concierge/agent.py",
            message="Checking WhatsApp gateway for inbound client messages...",
            level="INFO"
        )

        cfg = load_whatsapp_config()
        provider = cfg.get("provider", "callmebot").lower()

        if provider != "openwa":
            self.log(step="Inbound Skipped", file_used="whatsapp_config.json", message="Inbound AI negotiation requires OpenWA provider. CallMeBot is outbound only.", level="WARNING")
            return {"status": "Skipped (Requires OpenWA for inbound)", "inbound_handled": 0}

        if not self.config.get("AUTO_REPLY_ENABLED", True):
            return {"status": "Auto-reply disabled", "inbound_handled": 0}

        openwa_cfg = cfg.get("openwa", {})
        base_url = openwa_cfg.get("base_url", "http://localhost:3000").rstrip("/")
        session = openwa_cfg.get("session", "default")
        api_key = openwa_cfg.get("api_key", "")

        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
            headers["x-api-key"] = api_key

        inbound_handled_this_cycle = 0

        # Typical OpenWA unread endpoint
        endpoint = f"{base_url}/api/{session}/messages?unread=true"
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(endpoint, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    messages = data if isinstance(data, list) else data.get('response', data.get('data', []))

                    for msg in messages:
                        msg_id = msg.get("id")
                        if not msg_id or msg_id in self.handled_messages or msg.get("fromMe"):
                            continue

                        sender = msg.get("from", "")
                        text = msg.get("body", "")

                        self.log(step="Inbound WhatsApp", file_used=sender, message=f"Received: {text[:50]}...", level="INFO")

                        ai_decision = self._analyze_and_draft_reply(sender, text)
                        if ai_decision and ai_decision.get("should_reply"):
                            reply_text = ai_decision.get("reply_body", "")
                            self.log(step="AI Negotiation", file_used="Gemini 2.5", message=f"Drafted reply for {sender}. Dispatching...", level="ACTION")

                            send_res = self.send_message(phone=sender, message=reply_text)
                            if send_res.get("status") == "DELIVERED":
                                self.stats["inbound_handled"] += 1
                                inbound_handled_this_cycle += 1

                        self.handled_messages.add(msg_id)
        except Exception as e:
            self.log(step="OpenWA Fetch Error", file_used="whatsapp_concierge", message=f"Failed to fetch unread messages: {e}", level="ERROR")

        return {
            "status": "WhatsApp Concierge cycle complete.",
            "inbound_handled": inbound_handled_this_cycle
        }

    def send_message(self, phone: str, message: str) -> Dict[str, Any]:
        """Exposed method for other agents (Dispatcher, Chief of Staff) to use."""
        result = whatsapp_gateway.send_alert(phone=phone, text=message)
        if result.get("status") == "DELIVERED":
            self.stats["messages_sent"] += 1
        return result

    def get_config_schema(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": "AUTO_REPLY_ENABLED",
                "label": "Enable AI Auto-Reply",
                "type": "boolean",
                "default": True,
                "description": "Allow Gemini to autonomously negotiate and reply to inbound WhatsApp messages"
            }
        ]

    def get_config(self) -> Dict[str, Any]:
        return self.config

    def save_config(self, new_config: Dict[str, Any]) -> bool:
        self.config.update(new_config)
        return True

    def get_stats(self) -> List[Dict[str, Any]]:
        return [
            {"title": "Messages Dispatched", "value": self.stats["messages_sent"], "color": "blue"},
            {"title": "Inbound Handled", "value": self.stats["inbound_handled"], "color": "green"},
            {"title": "Meetings Booked", "value": self.stats["appointments_booked"], "color": "purple"}
        ]
