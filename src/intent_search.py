#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Multi-Platform High-Intent B2B Search Query Decomposer (Anonymized Showcase)
----------------------------------------------------------------------------
Transforms a natural-language sourcing goal (Chinese or English) into 6 targeted
search strategies across high-intent platforms:
  - Reddit buyer help/sourcing threads (explicit customer requirements)
  - LinkedIn sourcing posts & procurement decision-makers
  - ImportYeti public customs/importer records (verified China importers)
  - Europages / Thomasnet / Kompass regional B2B directories
  - Google Maps local showrooms & wholesale yards
  - Independent corporate websites with WhatsApp/contact footprints
"""

from __future__ import annotations

import re
import urllib.parse

EXCLUSIONS = "-site:alibaba.com -site:made-in-china.com -site:aliexpress.com -site:amazon.com -site:temu.com"

BILINGUAL_PRODUCT_MAP: list[tuple[list[str], str, str]] = [
    (["瓷砖", "岩板", "tiles", "porcelain"], '"porcelain tiles" OR "ceramic tiles"', "porcelain tiles"),
    (["门窗", "铝型材", "aluminum", "window"], '"aluminum windows" OR "aluminum profiles"', "aluminum windows"),
    (["五金", "hardware", "locks"], '"architectural hardware" OR "door hardware"', "architectural hardware"),
    (["建材", "building materials", "construction"], '"building materials" OR "construction materials"', "building materials"),
    (["照明", "灯具", "led", "lighting"], '"LED lighting" OR "commercial lighting"', "LED lighting"),
    (["电子", "智能", "oem", "electronics", "pcb"], '"consumer electronics" OR "PCB assembly" OR "smart devices"', "consumer electronics"),
    (["验厂", "验货", "audit", "qc", "sourcing"], '"China sourcing" OR "factory audit" OR "quality inspection China"', "China sourcing"),
]

MARKETS = {
    "UAE": ("UAE", "Dubai", "ae", ["迪拜", "阿联酋", "uae", "dubai"]),
    "United Kingdom": ("United Kingdom", "London", "co.uk", ["英国", "伦敦", "uk", "london"]),
    "United States": ("United States", "Los Angeles", "com", ["美国", "北美", "usa", "united states"]),
    "Australia": ("Australia", "Sydney", "au", ["澳洲", "澳大利亚", "australia", "sydney"]),
    "Mexico": ("Mexico", "Mexico City", "mx", ["墨西哥", "拉美", "mexico"]),
}


def generate_intent_queries(natural_query: str, default_market: str = "UAE") -> dict:
    q = natural_query.strip()
    q_low = q.lower()

    country, city, tld = MARKETS.get(default_market, MARKETS["UAE"])[:3]
    for _, (c, ct, t, aliases) in MARKETS.items():
        if any(a in q_low for a in aliases):
            country, city, tld = c, ct, t
            break

    matched_exprs: list[str] = []
    plain_kw = ""
    for triggers, expr, pl in BILINGUAL_PRODUCT_MAP:
        if any(t in q_low for t in triggers):
            matched_exprs.append(expr)
            if not plain_kw:
                plain_kw = pl

    if not matched_exprs:
        ascii_terms = re.findall(r"[A-Za-z][A-Za-z0-9\- ]{2,35}", q)
        if ascii_terms:
            matched_exprs.append(f'"{ascii_terms[0].strip()}"')
            plain_kw = ascii_terms[0].strip()
        else:
            matched_exprs.append('"building materials" OR "electronics"')
            plain_kw = "building materials"

    kw = "(" + " OR ".join(matched_exprs[:2]) + ")"
    role = '("importer" OR "distributor" OR "wholesaler" OR "contractor")'

    channels = [
        {
            "platform": "Reddit Buyer Intent Threads",
            "signal_type": "Explicit Requirements",
            "query": f'site:reddit.com {kw} ("looking for supplier" OR "sourcing agent" OR "China manufacturer" OR "factory audit")',
        },
        {
            "platform": "LinkedIn Active Sourcing Posts",
            "signal_type": "B2B Decision Makers",
            "query": f'site:linkedin.com/posts {kw} ("looking for supplier" OR "China sourcing" OR "factory visit" OR "RFQ")',
        },
        {
            "platform": "ImportYeti Customs Importer Index",
            "signal_type": "Verified China Importers",
            "query": f'site:importyeti.com {kw} "China"',
        },
        {
            "platform": "Europages / Thomasnet / Kompass",
            "signal_type": "Regional B2B Wholesalers",
            "query": f'(site:europages.com OR site:thomasnet.com OR site:kompass.com) {kw} {role}',
        },
        {
            "platform": f"Google Maps Showrooms ({city})",
            "signal_type": "Local Brick-and-Mortar Buyers",
            "query": f"{plain_kw} wholesale distributor {city} {country}",
            "is_maps": True,
        },
        {
            "platform": f"Corporate Sites & WhatsApp ({country})",
            "signal_type": "Noise-Filtered Direct Sites",
            "query": f'{kw} {role} "{country}" ("whatsapp" OR intitle:contact) {EXCLUSIONS}',
        },
    ]

    for ch in channels:
        if ch.get("is_maps"):
            ch["url"] = "https://www.google.com/maps/search/" + urllib.parse.quote(ch["query"])
        else:
            ch["url"] = "https://www.google.com/search?q=" + urllib.parse.quote(ch["query"])

    return {
        "detected_market": f"{country} ({city}, .{tld})",
        "expanded_keywords": kw,
        "channels": channels,
    }
