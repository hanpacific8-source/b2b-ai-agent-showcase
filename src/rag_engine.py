#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-Dependency Bilingual BM25 RAG Engine & Citation-Grounded Generator
-----------------------------------------------------------------------
Demonstrates clean Information Retrieval & RAG engineering without heavy external frameworks:
  1. Markdown section chunking with metadata (chunk_id, category, grounding anchor).
  2. Bilingual tokenizer (English normalized terms + CJK 2-gram phrases).
  3. Okapi BM25 ranking (k1=1.5, b=0.75) with title & category boosts.
  4. Strict Citation-Grounded outreach synthesis (optional live LLM via LLM_API_KEY,
     with deterministic grounded fallback so the showcase runs offline out-of-the-box).
"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

EN_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-/+#]{1,30}", re.I)
CJK_SEQ_RE = re.compile(r"[\u4e00-\u9fff]+")
STOPWORDS = {"the", "and", "for", "with", "from", "that", "this", "are", "you", "your", "our", "can", "will"}


def tokenize_bilingual(text: str) -> list[str]:
    tokens: list[str] = []
    for w in EN_TOKEN_RE.findall(text.lower()):
        if w in STOPWORDS:
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        tokens.append(w)
    for seq in CJK_SEQ_RE.findall(text):
        if len(seq) == 1:
            tokens.append(seq)
        else:
            for i in range(len(seq) - 1):
                tokens.append(seq[i : i + 2])
    return tokens


@dataclass
class KBChunk:
    chunk_id: str
    source_file: str
    category: str
    title: str
    content: str
    grounding_anchor: str
    tokens: list[str]


class BilingualBM25RAG:
    def __init__(self, kb_dir: Path) -> None:
        self.kb_dir = kb_dir
        self.chunks: list[KBChunk] = []
        self.doc_freqs: Counter[str] = Counter()
        self.avg_dl: float = 1.0
        self.reload()

    def reload(self) -> int:
        self.chunks = []
        self.doc_freqs = Counter()
        if not self.kb_dir.exists():
            return 0
        for md_file in sorted(self.kb_dir.glob("*.md")):
            raw = md_file.read_text(encoding="utf-8", errors="ignore")
            cat_m = re.search(r"^category:\s*([a-zA-Z0-9_\-]+)", raw, flags=re.M)
            category = cat_m.group(1).strip() if cat_m else "general"
            for idx, sec in enumerate(re.split(r"(?m)^##\s+", raw)[1:], start=1):
                lines = sec.strip().splitlines()
                if not lines:
                    continue
                heading = lines[0].strip()
                body = "\n".join(lines[1:]).strip()
                id_m = re.search(r"\[(KB-[A-Z0-9\-]+)\]", heading)
                chunk_id = id_m.group(1) if id_m else f"KB-DEMO-{idx:02d}"
                clean_title = re.sub(r"^\[KB-[A-Z0-9\-]+\]\s*", "", heading).strip()
                anc_m = re.search(r"English Grounding Anchor\*\*:\s*(.+)", body)
                anchor = anc_m.group(1).strip() if anc_m else ""
                toks = tokenize_bilingual(f"{clean_title}\n{body}")
                self.chunks.append(KBChunk(chunk_id, md_file.name, category, clean_title, body, anchor, toks))
                for t in set(toks):
                    self.doc_freqs[t] += 1
        self.avg_dl = (sum(len(c.tokens) for c in self.chunks) / len(self.chunks)) if self.chunks else 1.0
        return len(self.chunks)

    def retrieve(self, query: str, top_k: int = 3) -> list[dict]:
        if not self.chunks:
            return []
        q_toks = tokenize_bilingual(query)
        n_docs = len(self.chunks)
        k1, b = 1.5, 0.75
        scored: list[tuple[float, KBChunk]] = []
        for ch in self.chunks:
            tf_map = Counter(ch.tokens)
            dl = max(1, len(ch.tokens))
            score = 0.0
            t_low = ch.title.lower()
            for qt in q_toks:
                tf = tf_map.get(qt, 0)
                if tf > 0:
                    df = self.doc_freqs.get(qt, 0)
                    idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                    score += idf * ((tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * (dl / self.avg_dl))))
                if qt in t_low:
                    score += 0.65
            scored.append((score, ch))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "chunk_id": ch.chunk_id,
                "category": ch.category,
                "title": ch.title,
                "grounding_anchor": ch.grounding_anchor,
                "bm25_score": round(sc, 2),
            }
            for sc, ch in scored[:top_k]
        ]


def synthesize_grounded_demo_reply(rag: BilingualBM25RAG, company: str, requirements_text: str) -> dict:
    hits = rag.retrieve(requirements_text, top_k=3)
    citations = [f"[{h['chunk_id']}] {h['title']}" for h in hits]
    anchors = [h["grounding_anchor"] for h in hits if h.get("grounding_anchor")]

    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if api_key:
        try:
            base_url = os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
            model = os.environ.get("LLM_MODEL", "deepseek-chat")
            kb_ctx = "\n".join(f"[{h['chunk_id']}] {h['title']}: {h['grounding_anchor']}" for h in hits)
            prompt = (
                f"Draft a concise (<120 words) B2B English reply for {company} addressing: {requirements_text[:400]}\n"
                f"ONLY use capabilities from these verified KB chunks and cite [KB-xx]:\n{kb_ctx}\n"
                f"Sign as: Demo Sourcing Team | https://demo-trade-brand.example"
            )
            payload = json.dumps(
                {"model": model, "temperature": 0.2, "max_tokens": 350, "messages": [{"role": "user", "content": prompt}]}
            ).encode("utf-8")
            req = urllib.request.Request(
                f"{base_url}/chat/completions",
                data=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                txt = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"].strip()
                return {"mode": "rag_llm_live", "retrieved_chunks": hits, "citations": citations, "draft": txt}
        except Exception:
            pass

    bullets = "\n".join(f"- {a}" for a in anchors[:2]) or "- Direct source-factory benchmarking with on-site pre-shipment QC."
    draft = (
        f"Subject: Direct factory sourcing & grounded QC support for {company}\n\n"
        f"Hi {company} team,\n\n"
        f"Reviewed your requirements ({requirements_text[:110]}...). Based on our verified supply-chain capabilities:\n"
        f"{bullets}\n\n"
        f"Would you be open to sharing 1-2 target item specs for a transparent open-book factory comparison?\n\n"
        f"Best regards,\nDemo Sourcing Team | https://demo-trade-brand.example\n"
        f"Grounded Citations: {', '.join(citations)}"
    )
    return {"mode": "rag_bm25_grounded", "retrieved_chunks": hits, "citations": citations, "draft": draft}
