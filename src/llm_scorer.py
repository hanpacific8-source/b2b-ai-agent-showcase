#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Layer-2 LLM Structured Buyer Qualification Scorer (with Graceful Fallback)
--------------------------------------------------------------------------
Demonstrates production AI Agent patterns:
  1. Dual-layer token savings: skip LLM call if Layer-1 already flagged a competitor.
  2. Strict JSON Schema prompt enforcement + low-temperature sampling (0.1).
  3. Defensive JSON parsing (strips markdown fences, validates types).
  4. Automatic graceful degradation when LLM_API_KEY is absent or API times out.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import asdict, dataclass

from agent_extractor import ExtractedCompanyProfile


@dataclass
class BuyerQualificationResult:
    scoring_mode: str  # "llm_live" | "rule_fallback" | "layer1_filtered"
    buyer_intent_score: int  # 0-10 normalized score
    company_type: str  # importer | distributor | wholesaler | contractor | supplier_skip | unknown
    buyer_intent_reason: str
    needs_identified: list[str]
    suggested_outreach_angle: str
    recommended_language: str  # "en" | "es"

    def to_dict(self) -> dict:
        return asdict(self)


def build_scoring_prompt(profile: ExtractedCompanyProfile, target_market: str = "Global") -> str:
    return f"""You are a B2B lead qualification specialist for a cross-border supply chain sourcing agent.
Evaluate whether this website belongs to a qualified overseas B2B buyer (importer, distributor, wholesaler, contractor, or OEM brand).

Return score 0 if it is clearly a competing export factory or generic B2B directory.
Return score 7-10 if it is a verified importer, wholesaler, regional distributor, or commercial contractor.

Target Market: {target_market}
Company Guess: {profile.company_name}
Meta Description: {profile.meta_description}
Layer-1 Signals: {", ".join(profile.buyer_signals) or "None"}
Clean Website Excerpt:
{profile.clean_excerpt[:900]}

Return STRICTLY a valid JSON object with NO markdown fences and NO extra commentary:
{{
  "buyer_intent_score": <integer 0-10>,
  "company_type": "<importer | distributor | wholesaler | contractor | brand | supplier_skip | unknown>",
  "buyer_intent_reason": "<concise 1-sentence justification>",
  "needs_identified": ["<category or pain point 1>", "<category or pain point 2>"],
  "suggested_outreach_angle": "<concise 1-sentence B2B outreach angle>",
  "recommended_language": "<en | es>"
}}"""


def _call_openai_compatible_llm(prompt: str) -> dict:
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("LLM_API_KEY not configured")

    base_url = os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "deepseek-chat")
    endpoint = f"{base_url}/chat/completions"

    payload = json.dumps(
        {
            "model": model,
            "temperature": 0.1,
            "max_tokens": 400,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        cleaned = re.sub(r"^```(?:json)?|```$", "", content.strip(), flags=re.M).strip()
        return json.loads(cleaned)


def qualify_buyer(profile: ExtractedCompanyProfile, target_market: str = "Global") -> BuyerQualificationResult:
    # Step 1: Layer-1 cost-saving gatekeeper
    if profile.should_skip_llm:
        return BuyerQualificationResult(
            scoring_mode="layer1_filtered",
            buyer_intent_score=1,
            company_type="supplier_skip",
            buyer_intent_reason=profile.skip_reason,
            needs_identified=[],
            suggested_outreach_angle="Skip outreach (competing supplier/directory detected).",
            recommended_language="en",
        )

    # Step 2: Try Layer-2 LLM structured scoring if API key is present
    try:
        raw = _call_openai_compatible_llm(build_scoring_prompt(profile, target_market))
        return BuyerQualificationResult(
            scoring_mode="llm_live",
            buyer_intent_score=max(0, min(10, int(raw.get("buyer_intent_score", 5)))),
            company_type=str(raw.get("company_type", "unknown")),
            buyer_intent_reason=str(raw.get("buyer_intent_reason", "Scored by LLM")),
            needs_identified=[str(x) for x in raw.get("needs_identified", [])[:3]],
            suggested_outreach_angle=str(raw.get("suggested_outreach_angle", "Offer transparent factory-direct benchmarking.")),
            recommended_language="es" if raw.get("recommended_language") == "es" else "en",
        )
    except Exception:
        # Step 3: Graceful fallback to deterministic rule-based structured schema
        normalized = max(1, min(10, round(profile.rule_score / 10)))
        inferred_type = "distributor" if any("Distributor" in s or "Wholesaler" in s for s in profile.buyer_signals) else (
            "importer" if any("Importer" in s for s in profile.buyer_signals) else (
                "contractor" if any("Contractor" in s for s in profile.buyer_signals) else "unknown"
            )
        )
        is_es = any("(ES)" in s for s in profile.buyer_signals)
        return BuyerQualificationResult(
            scoring_mode="rule_fallback",
            buyer_intent_score=normalized,
            company_type=inferred_type,
            buyer_intent_reason=(
                f"Deterministic Layer-1 fallback ({len(profile.buyer_signals)} B2B buyer signals matched; "
                "set LLM_API_KEY env var to activate live DeepSeek/OpenAI scoring)."
            ),
            needs_identified=profile.buyer_signals[:3] or ["General B2B supply chain verification"],
            suggested_outreach_angle="Pitch transparent direct-factory benchmarking and on-site pre-shipment QC.",
            recommended_language="es" if is_es else "en",
        )
