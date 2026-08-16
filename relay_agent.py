import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openai import OpenAI


STATE_FILE = Path(os.getenv("RELAY_STATE_FILE", "relay_state.json"))

SYSTEM_PROMPT = """
You are RELAY, an AI emergency communication and incident-escalation agent.

Your job is NOT to be a generic chatbot. You analyze operational incidents and decide
how urgently humans need to be notified.

Return ONLY valid JSON with these keys:
{
  "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
  "summary": "one concise sentence",
  "impact": "who/what is affected",
  "action": "ESCALATE|MONITOR|ACKNOWLEDGE|RESOLVE",
  "channels": ["telegram", "discord", "email"],
  "confidence": 0-100
}

Rules:
- CRITICAL: active customer outage, security incident, data loss, payment failure,
  production outage, widespread service failure, or anything requiring immediate human action.
- HIGH: serious degradation or important issue that needs prompt attention.
- MEDIUM: limited impact or issue worth monitoring.
- LOW/INFO: informational or non-urgent messages.
- Use at most the channels that make sense:
  CRITICAL -> telegram, discord, email
  HIGH -> telegram, discord
  MEDIUM -> telegram
  LOW/INFO -> current channel only
- Never invent facts. Use only what the user said.
- "channels" is a communication PLAN. The Caspian inbound message is replied to
  through the same handler/channel.
"""

@dataclass
class Analysis:
    severity: str
    summary: str
    impact: str
    action: str
    channels: list[str]
    confidence: int

@dataclass
class Response:
    text: str
    severity: str
    incident_id: str
    action: str
    channels: list[str]

class RelayAgent:
    def __init__(self, caspian_client=None):
        self.caspian = caspian_client
        self.model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.llm = OpenAI(api_key=self.api_key) if self.api_key else None
        self.state = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        if STATE_FILE.exists():
            try:
                return json.loads(STATE_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"incidents": {}, "last_number": 1000}

    def _save_state(self):
        STATE_FILE.write_text(
            json.dumps(self.state, indent=2),
            encoding="utf-8",
        )

    def _next_incident_id(self) -> str:
        self.state["last_number"] = int(self.state.get("last_number", 1000)) + 1
        self._save_state()
        return f"RLY-{self.state['last_number']}"

    def _fallback_analysis(self, text: str) -> Analysis:
        t = text.lower()
        critical_words = [
            "down", "outage", "500", "payment", "payments", "data loss",
            "breach", "security incident", "production", "all users",
            "unable to", "critical", "ransomware", "database failure"
        ]
        high_words = [
            "degraded", "high latency", "timeout", "timeouts", "many users",
            "failed requests", "error rate", "urgent"
        ]

        if any(w in t for w in critical_words):
            severity = "CRITICAL"
            channels = ["telegram", "discord", "email"]
            action = "ESCALATE"
            confidence = 91
        elif any(w in t for w in high_words):
            severity = "HIGH"
            channels = ["telegram", "discord"]
            action = "ESCALATE"
            confidence = 84
        elif t.startswith(("/ack", "acknowledged")):
            severity = "MEDIUM"
            channels = ["telegram"]
            action = "ACKNOWLEDGE"
            confidence = 99
        elif t.startswith(("/resolve", "resolved")):
            severity = "INFO"
            channels = ["telegram"]
            action = "RESOLVE"
            confidence = 99
        else:
            severity = "LOW"
            channels = []
            action = "MONITOR"
            confidence = 70

        return Analysis(
            severity=severity,
            summary=text[:180],
            impact="Operational impact inferred from the incident description.",
            action=action,
            channels=channels,
            confidence=confidence,
        )

    def analyze(self, text: str) -> Analysis:
        if not self.llm:
            return self._fallback_analysis(text)

        try:
            result = self.llm.chat.completions.create(
                model=self.model,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text},
                ],
            )
            data = json.loads(result.choices[0].message.content)

            severity = str(data.get("severity", "LOW")).upper()
            if severity not in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}:
                severity = "LOW"

            action = str(data.get("action", "MONITOR")).upper()
            if action not in {"ESCALATE", "MONITOR", "ACKNOWLEDGE", "RESOLVE"}:
                action = "MONITOR"

            channels = [
                str(x).lower()
                for x in data.get("channels", [])
                if str(x).lower() in {"telegram", "discord", "email"}
            ]

            return Analysis(
                severity=severity,
                summary=str(data.get("summary", text[:180]))[:240],
                impact=str(data.get("impact", "Not specified"))[:240],
                action=action,
                channels=channels,
                confidence=max(0, min(100, int(data.get("confidence", 75)))),
            )
        except Exception:
            return self._fallback_analysis(text)

    def _find_open_incident(self) -> str | None:
        for incident_id, incident in reversed(list(self.state["incidents"].items())):
            if incident.get("status") not in {"RESOLVED"}:
                return incident_id
        return None

    def _format_status(self, incident_id: str | None) -> Response:
        if not incident_id or incident_id not in self.state["incidents"]:
            return Response(
                "📡 RELAY STATUS\n\nNo active incident.",
                "INFO", "-", "MONITOR", []
            )

        i = self.state["incidents"][incident_id]
        icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡"}.get(i["severity"], "🟢")
        text = (
            f"📡 RELAY STATUS — {incident_id}\n\n"
            f"{icon} Severity: {i['severity']}\n"
            f"Status: {i['status']}\n"
            f"Impact: {i['impact']}\n"
            f"Summary: {i['summary']}\n\n"
            f"Communication plan: {', '.join(i['channels']) or 'current channel only'}"
        )
        return Response(text, i["severity"], incident_id, "MONITOR", i["channels"])

    def _command(self, text: str) -> Response | None:
        command = text.strip().lower()
        incident_id = self._find_open_incident()

        if command in {"/help", "help"}:
            return Response(
                "🤖 RELAY COMMANDS\n\n"
                "/status — show active incident\n"
                "/ack — acknowledge the active incident\n"
                "/resolve — resolve the active incident\n\n"
                "Or simply describe an operational incident.",
                "INFO", incident_id or "-", "MONITOR", []
            )

        if command in {"/status", "status"}:
            return self._format_status(incident_id)

        if command in {"/ack", "ack"}:
            if not incident_id:
                return Response("No active incident to acknowledge.", "INFO", "-", "ACKNOWLEDGE", [])
            self.state["incidents"][incident_id]["status"] = "ACKNOWLEDGED"
            self.state["incidents"][incident_id]["ack_at"] = time.time()
            self._save_state()
            return Response(
                f"🟢 ACKNOWLEDGED\n\n{incident_id} is now marked ACKNOWLEDGED.\n"
                "RELAY will stop treating it as an unacknowledged escalation.",
                self.state["incidents"][incident_id]["severity"],
                incident_id, "ACKNOWLEDGE",
                self.state["incidents"][incident_id]["channels"],
            )

        if command in {"/resolve", "resolve"}:
            if not incident_id:
                return Response("No active incident to resolve.", "INFO", "-", "RESOLVE", [])
            self.state["incidents"][incident_id]["status"] = "RESOLVED"
            self.state["incidents"][incident_id]["resolved_at"] = time.time()
            self._save_state()
            return Response(
                f"🟢 RESOLVED\n\n{incident_id} has been marked RESOLVED.",
                self.state["incidents"][incident_id]["severity"],
                incident_id, "RESOLVE",
                self.state["incidents"][incident_id]["channels"],
            )

        return None

    def handle(self, text: str, channel: str, sender: str) -> Response:
        command_response = self._command(text)
        if command_response:
            return command_response

        analysis = self.analyze(text)
        incident_id = self._next_incident_id()

        status = "OPEN"
        self.state["incidents"][incident_id] = {
            "severity": analysis.severity,
            "summary": analysis.summary,
            "impact": analysis.impact,
            "action": analysis.action,
            "channels": analysis.channels,
            "confidence": analysis.confidence,
            "status": status,
            "source_channel": channel,
            "source_sender": sender,
            "created_at": time.time(),
        }
        self._save_state()

        icon = {
            "CRITICAL": "🔴",
            "HIGH": "🟠",
            "MEDIUM": "🟡",
            "LOW": "🟢",
            "INFO": "🔵",
        }[analysis.severity]

        if analysis.severity == "CRITICAL":
            headline = "🚨 CRITICAL INCIDENT — ESCALATION TRIGGERED"
        elif analysis.severity == "HIGH":
            headline = "⚠️ HIGH-SEVERITY INCIDENT — ESCALATION TRIGGERED"
        elif analysis.severity == "MEDIUM":
            headline = "🟡 MEDIUM INCIDENT — MONITORING"
        else:
            headline = "ℹ️ INFORMATION — NO BROAD ESCALATION"

        plan = ", ".join(analysis.channels) if analysis.channels else f"{channel} only"

        text_out = (
            f"{headline}\n\n"
            f"Incident: {incident_id}\n"
            f"{icon} Severity: {analysis.severity}\n"
            f"Confidence: {analysis.confidence}%\n\n"
            f"Impact: {analysis.impact}\n"
            f"Summary: {analysis.summary}\n\n"
            f"📣 Communication decision:\n"
            f"→ {plan}\n\n"
            f"Status: OPEN\n"
            f"Use /ack when a human takes ownership.\n"
            f"Use /resolve when the incident is fixed."
        )

        return Response(
            text_out,
            analysis.severity,
            incident_id,
            analysis.action,
            analysis.channels,
        )
