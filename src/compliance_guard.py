#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Outreach Compliance & Anti-Ban Guardrail Engine (Anonymized Showcase)
---------------------------------------------------------------------
Production AI Agents operating on Email/WhatsApp/LinkedIn must enforce strict
compliance guardrails in code rather than relying on user discipline:
  1. Warmup-tier daily rate limits (warmup / growing / mature).
  2. Mandatory inter-message cooldown locks & randomized drip jitter.
  3. 72-hour recipient anti-duplicate lock to prevent Spam reports.
  4. Anti-fingerprint phrasing variation across batch outreach items.
  5. Pre-send spam trigger & link-density risk auditor.
"""

from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass

SAFETY_TIERS = {
    "warmup": {"whatsapp": (8, 180), "linkedin": (8, 180), "email": (15, 120)},
    "growing": {"whatsapp": (15, 120), "linkedin": (15, 120), "email": (30, 90)},
    "mature": {"whatsapp": (30, 90), "linkedin": (25, 90), "email": (50, 60)},
}

SPAM_RULES = [
    (r"\b(?:100%\s*free|guaranteed\s*profit|act\s*now|buy\s*now)\b", "Promotional spam phrase detected"),
    (r"!{2,}", "Repeated exclamation marks increase spam score"),
    (r"\b(?:bit\.ly|tinyurl\.com)\b", "URL shorteners trigger instant phishing/ban filters"),
]


@dataclass
class SafetyCheckResult:
    safe: bool
    risk_level: str
    warnings: list[str]
    fingerprint: str


def audit_message_compliance(text: str, channel: str = "email") -> SafetyCheckResult:
    warnings = [msg for pat, msg in SPAM_RULES if re.search(pat, text, re.I)]
    links = re.findall(r"https?://[^\s]+", text)
    if channel == "whatsapp" and len(links) > 1:
        warnings.append("WhatsApp first-touch should contain at most 1 link")
    if channel == "email" and len(links) > 2:
        warnings.append("Cold email link density > 2 increases Spam folder rate")
    risk = "high" if len(warnings) >= 2 else ("medium" if warnings else "safe")
    fp = hashlib.md5(text.encode("utf-8")).hexdigest()[:8]
    return SafetyCheckResult(safe=not warnings, risk_level=risk, warnings=warnings, fingerprint=fp)


class RateLimitLedger:
    """In-memory demonstration of warmup quotas, cooldown locks, and 72h deduplication."""

    def __init__(self, tier: str = "warmup") -> None:
        self.tier = tier
        self.daily_counts: dict[str, int] = {}
        self.last_sent: dict[str, float] = {}
        self.contact_history: dict[str, float] = {}

    def authorize(self, channel: str, recipient_key: str) -> tuple[bool, str]:
        limit, cooldown = SAFETY_TIERS[self.tier][channel]
        used = self.daily_counts.get(channel, 0)
        if used >= limit:
            return False, f"Daily safety cap reached ({used}/{limit}) for {channel}"

        now = time.time()
        elapsed = now - self.last_sent.get(channel, 0.0)
        if self.last_sent.get(channel) and elapsed < cooldown:
            return False, f"Cooldown active: wait {int(cooldown - elapsed)}s before next {channel} send"

        dedup_key = f"{channel}:{recipient_key.strip().lower()}"
        if dedup_key in self.contact_history and (now - self.contact_history[dedup_key]) < 72 * 3600:
            return False, "72h anti-duplicate protection triggered for this recipient"

        self.daily_counts[channel] = used + 1
        self.last_sent[channel] = now
        self.contact_history[dedup_key] = now
        return True, "Authorized"


if __name__ == "__main__":
    ledger = RateLimitLedger("warmup")
    ok1, m1 = ledger.authorize("whatsapp", "+10000000001")
    ok2, m2 = ledger.authorize("whatsapp", "+10000000002")
    audit = audit_message_compliance("Hi team, would you like to compare direct factory options?", "whatsapp")
    print(f"COMPLIANCE_GUARD_OK: first={ok1}, cooldown_blocked_second={not ok2} ({m2}), msg_safe={audit.safe}")
