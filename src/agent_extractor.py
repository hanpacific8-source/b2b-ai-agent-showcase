#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Layer-1 Web Intelligence Extractor & Deterministic Buyer Qualification Engine
---------------------------------------------------------------------------
Anonymized architecture showcase for Cross-Border B2B AI Lead Agent.
Responsibilities:
  1. Multi-path website probing (homepage + common /contact & /about routes).
  2. Noise-resistant extraction of business emails, phone/WhatsApp links, and socials.
  3. Deterministic Layer-1 rule scoring to filter out directories/competitors
     before invoking costly Layer-2 LLM reasoning.
"""

from __future__ import annotations

import html
import re
import ssl
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,12}")
PHONE_RE = re.compile(r"(?:\+\d{1,3}[\s\-().]?)?(?:\(?\d{2,4}\)?[\s\-().]?){2,4}\d{3,4}")
WA_LINK_RE = re.compile(r"(?:https?://)?(?:api\.whatsapp\.com/send\?phone=|wa\.me/)(\d{7,15})", re.I)
SOCIAL_RE = re.compile(
    r"https?://(?:www\.)?(?:linkedin\.com/(?:company|in)/[^\s\"'<>?#]+|instagram\.com/[^\s\"'<>?#]+|facebook\.com/[^\s\"'<>?#]+)",
    re.I,
)

# Prevent regex false positives from asset filenames, monitoring SDKs, and placeholder sites
NOISE_EMAIL_DOMAINS = {
    "sentry.io",
    "wixpress.com",
    "example.com",
    "domain.com",
    "email.com",
    "yoursite.com",
    "yourdomain.com",
    "w3.org",
    "schema.org",
    "cloudflare.com",
}
NOISE_EMAIL_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js", ".woff", ".ttf")

BUYER_SIGNAL_WEIGHTS: dict[str, tuple[str, int]] = {
    "importer": ("Direct Importer", 20),
    "importador": ("LATAM Importer (ES)", 20),
    "distributor": ("Regional Distributor", 18),
    "distribuidor": ("LATAM Distributor (ES)", 18),
    "wholesaler": ("Wholesaler", 18),
    "wholesale": ("Wholesale Operations", 15),
    "mayorista": ("LATAM Wholesaler (ES)", 18),
    "contractor": ("Project Contractor", 16),
    "showroom": ("Physical Showroom", 14),
    "dealer": ("Authorized Dealer", 14),
    "procurement": ("Dedicated Procurement", 12),
    "oem": ("OEM / Private Label Demand", 15),
    "building materials": ("Vertical Match: Building Materials", 14),
    "electronics": ("Vertical Match: Electronics", 14),
    "lighting": ("Vertical Match: Commercial Lighting", 10),
}

COMPETITOR_MARKERS = [
    "china factory direct",
    "china sourcing agent",
    "alibaba gold supplier",
    "made-in-china.com",
    "icp备",
]


@dataclass
class ExtractedCompanyProfile:
    url: str
    company_name: str
    title: str
    meta_description: str
    clean_excerpt: str
    visited_pages: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    whatsapp_numbers: list[str] = field(default_factory=list)
    socials: list[str] = field(default_factory=list)
    rule_score: int = 0
    buyer_signals: list[str] = field(default_factory=list)
    should_skip_llm: bool = False
    skip_reason: str = ""


def _fetch_html(url: str, timeout: int = 10) -> str:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        raw = resp.read(300_000)
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="ignore")


def strip_html_noise(raw_html: str) -> str:
    no_scripts = re.sub(r"(?is)<(script|style|noscript|svg).*?>.*?</\1>", " ", raw_html)
    no_tags = re.sub(r"(?s)<[^>]+>", " ", no_scripts)
    return re.sub(r"\s+", " ", html.unescape(no_tags)).strip()


def parse_meta(raw_html: str) -> tuple[str, str]:
    title_match = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw_html)
    title = re.sub(r"\s+", " ", html.unescape(title_match.group(1))).strip() if title_match else ""

    desc = ""
    for pattern in (
        r'(?is)<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        r'(?is)<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']description["\']',
        r'(?is)<meta[^>]+property=["\']og:description["\'][^>]+content=["\'](.*?)["\']',
    ):
        m = re.search(pattern, raw_html)
        if m:
            desc = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()
            break
    return title, desc


def extract_clean_emails(raw_html: str) -> list[str]:
    found: list[str] = []
    for candidate in EMAIL_RE.findall(raw_html):
        em = candidate.strip().lower().rstrip(".")
        domain = em.split("@")[-1]
        if any(em.endswith(ext) for ext in NOISE_EMAIL_EXTENSIONS):
            continue
        if domain in NOISE_EMAIL_DOMAINS or em.startswith(("noreply@", "no-reply@")):
            continue
        if em not in found:
            found.append(em)
    return found[:8]


def extract_company_profile(target_url: str, max_subpages: int = 2) -> ExtractedCompanyProfile:
    url = target_url.strip()
    if not url:
        raise ValueError("URL cannot be empty")
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urllib.parse.urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    probe_urls = [url] + [
        origin + suffix
        for suffix in ("/contact", "/contact-us", "/about", "/about-us", "/contacto")
        if (origin + suffix) != url
    ]

    html_chunks: list[str] = []
    visited: list[str] = []
    title, meta_desc = "", ""

    for idx, page in enumerate(probe_urls):
        if idx > 0 and len(visited) >= (1 + max_subpages):
            break
        try:
            body = _fetch_html(page, timeout=8 if idx > 0 else 12)
            html_chunks.append(body)
            visited.append(page)
            if idx == 0:
                title, meta_desc = parse_meta(body)
        except Exception:
            if idx == 0:
                raise

    merged_html = "\n".join(html_chunks)
    plain_text = strip_html_noise(merged_html)
    lower_text = plain_text.lower()

    emails = extract_clean_emails(merged_html)
    wa_numbers = list(dict.fromkeys("+" + m.lstrip("+") for m in WA_LINK_RE.findall(merged_html)))

    phones = list(wa_numbers)
    for ph in PHONE_RE.findall(plain_text):
        digits = re.sub(r"\D", "", ph)
        if 8 <= len(digits) <= 15 and not (re.match(r"^202\d", digits) and len(digits) == 8):
            pretty = ph.strip()
            if pretty not in phones and len(phones) < 6:
                phones.append(pretty)

    socials = list(dict.fromkeys(s.rstrip("/\"' ") for s in SOCIAL_RE.findall(merged_html)))[:6]

    # Layer-1 deterministic pre-filter & buyer signal scoring
    score = 35
    signals: list[str] = []
    for kw, (label, weight) in BUYER_SIGNAL_WEIGHTS.items():
        if kw in lower_text:
            signals.append(label)
            score += weight

    competitor_hits = [m for m in COMPETITOR_MARKERS if m in lower_text]
    should_skip = len(competitor_hits) >= 2
    skip_reason = f"Filtered by Layer-1 rule engine (supplier markers: {', '.join(competitor_hits[:2])})" if should_skip else ""

    if should_skip:
        score = max(10, score - 50)
    if emails:
        score += 10
    if wa_numbers:
        score += 10
        signals.append("Direct WhatsApp Channel Present")

    score = min(98, max(10, score))
    company_name = (title.split("|")[0].split("–")[0].split("-")[0].strip() if title else parsed.netloc)
    if not company_name or len(company_name) > 55:
        company_name = parsed.netloc.replace("www.", "")

    return ExtractedCompanyProfile(
        url=url,
        company_name=company_name,
        title=title,
        meta_description=meta_desc,
        clean_excerpt=plain_text[:1200],
        visited_pages=visited,
        emails=emails,
        phones=phones,
        whatsapp_numbers=wa_numbers,
        socials=socials,
        rule_score=score,
        buyer_signals=signals,
        should_skip_llm=should_skip,
        skip_reason=skip_reason,
    )
