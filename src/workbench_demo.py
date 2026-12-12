#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anonymized Interactive AI Agent + BM25 RAG Demo Workbench (v2.0)
----------------------------------------------------------------
Run: python src/workbench_demo.py
Opens: http://127.0.0.1:8788
Demonstrates:
  1. Multi-Platform High-Intent Search Query Decomposer (Reddit/LinkedIn/ImportYeti/Maps)
  2. Dual-Layer Buyer Qualification & Requirement Extraction (URL or Raw Inquiry Text)
  3. Zero-Dependency Bilingual BM25 RAG Retrieval + Citation-Grounded Outreach Synthesis
  4. Human-in-the-Loop Approval & Synthetic Mock CRM Persistence
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from agent_extractor import extract_company_profile  # noqa: E402
from intent_search import generate_intent_queries  # noqa: E402
from llm_scorer import qualify_buyer  # noqa: E402
from rag_engine import BilingualBM25RAG, synthesize_grounded_demo_reply  # noqa: E402

MOCK_CSV = ROOT / "data" / "mock_leads.csv"
KB_DEMO_DIR = ROOT / "knowledge_base_demo"
RAG = BilingualBM25RAG(KB_DEMO_DIR)

HOST = "127.0.0.1"
PORT = 8788
HEADERS = ["id", "created_at", "company", "market", "company_type", "score", "email", "scoring_mode", "status"]


def read_mock_leads() -> list[dict[str, str]]:
    if not MOCK_CSV.exists():
        return []
    with MOCK_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def write_mock_leads(rows: list[dict[str, str]]) -> None:
    MOCK_CSV.parent.mkdir(parents=True, exist_ok=True)
    with MOCK_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADERS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADERS})


def extract_certs_and_terms(text: str) -> dict:
    certs = [c for pat, c in [(r"\bce\b", "CE"), (r"\bul\b|\betl\b", "UL/ETL"), (r"\bfcc\b", "FCC"), (r"\brohs\b", "RoHS"), (r"\bsaso\b", "SASO"), (r"\bastm\b", "ASTM")] if re.search(pat, text, re.I)]
    terms = [t for pat, t in [(r"oem|odm|private label", "OEM/ODM"), (r"moq|trial order", "MOQ/Trial"), (r"audit|qc|inspect", "Factory Audit/QC"), (r"fob|cif|exw", "Incoterms"), (r"markup|middlem|trading", "Pain: Middleman Markup")] if re.search(pat, text, re.I)]
    return {"certifications": certs, "requirements_and_pain_points": terms}


DEMO_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cross-Border B2B AI Lead &amp; RAG Agent v2.0 — Architecture Demo</title>
  <style>
    :root { --bg:#0F172A; --card:#1E293B; --line:#334155; --text:#F8FAFC; --muted:#94A3B8; --accent:#38BDF8; --green:#10B981; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:var(--bg); color:var(--text); line-height:1.55; }
    header { padding:20px 28px; border-bottom:1px solid var(--line); background:#0B1120; }
    header h1 { margin:0; font-size:20px; color:var(--accent); }
    header p { margin:4px 0 0; font-size:13px; color:var(--muted); }
    main { max-width:1240px; margin:22px auto 48px; padding:0 20px; display:grid; gap:20px; }
    .grid { display:grid; grid-template-columns:1fr 1fr; gap:20px; }
    @media (max-width:920px){ .grid{ grid-template-columns:1fr; } }
    .card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:20px; }
    .card h2 { margin:0 0 8px; font-size:16px; color:#E2E8F0; }
    .sub { margin:0 0 12px; font-size:12.5px; color:var(--muted); }
    input, textarea { width:100%; padding:9px 11px; border-radius:8px; border:1px solid var(--line); background:#0F172A; color:#fff; font-size:13px; font-family:inherit; }
    .btn { padding:8px 14px; border-radius:8px; border:none; font-weight:600; cursor:pointer; font-size:13px; text-decoration:none; display:inline-block; }
    .btn-primary { background:var(--accent); color:#0F172A; }
    .btn-green { background:var(--green); color:#052E16; }
    .btn-ghost { background:#0F172A; color:#CBD5E1; border:1px solid var(--line); }
    pre { background:#0B1120; border:1px solid var(--line); border-radius:8px; padding:12px; overflow:auto; font-size:12px; color:#A5F3FC; max-height:300px; }
    .ch-item { background:#0B1120; border:1px solid var(--line); border-radius:8px; padding:10px 12px; margin-bottom:8px; font-size:12.5px; }
    .badge { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; background:rgba(56,189,248,.16); color:var(--accent); margin-right:4px; }
    .badge-g { background:rgba(16,185,129,.18); color:#34D399; }
    table { width:100%; border-collapse:collapse; font-size:12.5px; }
    th, td { text-align:left; padding:9px 8px; border-bottom:1px solid var(--line); }
    th { color:var(--muted); }
  </style>
</head>
<body>
  <header>
    <h1>Cross-Border B2B AI Lead &amp; RAG Agent v2.0 (Anonymized Showcase)</h1>
    <p>Multi-Platform Intent Search → Requirement Extraction → Dual-Layer Funnel → Bilingual BM25 RAG → Citation-Grounded HITL CRM</p>
  </header>
  <main>
    <section class="card">
      <h2>1. Multi-Platform High-Intent Search Decomposer</h2>
      <p class="sub">Enter a natural-language buyer goal (English or Chinese) to generate 6 platform-targeted intent queries across Reddit, LinkedIn, ImportYeti, Europages/Thomasnet, and Google Maps.</p>
      <div style="display:flex; gap:8px; margin-bottom:12px;">
        <input id="intentInput" value="Dubai contractor sourcing thermal-break aluminum windows and porcelain tiles needing factory audit" />
        <button class="btn btn-primary" onclick="runIntent()">Decompose Queries</button>
      </div>
      <div id="intentChannels" class="grid"></div>
    </section>

    <div class="grid">
      <section class="card">
        <h2>2. Dual-Layer Requirement Extractor + BM25 RAG Probe</h2>
        <p class="sub">Test either a public website URL OR paste a raw buyer post/inquiry (Reddit/LinkedIn/Email) to inspect structured extraction and Top-3 BM25 RAG chunks.</p>
        <input id="urlInput" placeholder="Optional website URL (e.g. https://example.com)" style="margin-bottom:8px;" />
        <textarea id="textInput" rows="4" placeholder="Or paste buyer inquiry / Reddit sourcing post...">We are a commercial contractor in Dubai sourcing porcelain tiles and thermal-break aluminum windows (SASO/CE required), looking to avoid trading company markups with on-site factory audit and pre-shipment QC.</textarea>
        <div style="margin-top:8px; display:flex; gap:8px;">
          <button class="btn btn-primary" id="runBtn" onclick="runPipeline()">Extract + Retrieve RAG</button>
        </div>
        <pre id="jsonOutput" style="margin-top:10px;">{ "status": "Ready — click Extract + Retrieve RAG to test the full pipeline." }</pre>
      </section>

      <section class="card">
        <h2>3. Citation-Grounded Outreach Draft (Human-in-the-Loop)</h2>
        <p class="sub">Every capability statement is strictly grounded in retrieved <code>[KB-xx]</code> knowledge chunks to eliminate hallucination before human approval.</p>
        <div id="kbHits" style="margin-bottom:8px;"></div>
        <textarea id="draftBox" rows="10"></textarea>
        <div style="margin-top:10px; display:flex; justify-content:flex-end;">
          <button class="btn btn-green" onclick="saveMockLead()">Approve &amp; Save to Mock CRM</button>
        </div>
      </section>
    </div>

    <section class="card">
      <h2>4. Anonymized Mock CRM Pipeline (<code>data/mock_leads.csv</code>)</h2>
      <table>
        <thead><tr><th>ID</th><th>Company</th><th>Market</th><th>Role</th><th>Score</th><th>Mode</th><th>Status</th></tr></thead>
        <tbody id="crmRows"></tbody>
      </table>
    </section>
  </main>
  <script>
    let latest = null;
    async function runIntent(){
      const res = await fetch('/api/intent', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ query:document.getElementById('intentInput').value }) });
      const data = await res.json();
      document.getElementById('intentChannels').innerHTML = data.channels.map(c=>`
        <div class="ch-item">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
            <strong>${c.platform}</strong>
            <a class="btn btn-ghost" style="padding:3px 8px;font-size:11.5px;" href="${c.url}" target="_blank">Open ↗</a>
          </div>
          <div style="margin:4px 0;"><span class="badge">${c.signal_type}</span></div>
          <div style="font-family:Consolas,monospace;font-size:11.5px;color:#94A3B8;word-break:break-all;">${c.query.replace(/</g,'&lt;')}</div>
        </div>
      `).join('');
    }

    async function runPipeline(){
      const btn = document.getElementById('runBtn');
      btn.disabled = true; btn.textContent = 'Running...';
      try {
        const res = await fetch('/api/qualify-and-rag', {
          method:'POST', headers:{'Content-Type':'application/json'},
          body: JSON.stringify({ url:document.getElementById('urlInput').value, text:document.getElementById('textInput').value })
        });
        const data = await res.json();
        latest = data;
        document.getElementById('jsonOutput').textContent = JSON.stringify(data, null, 2);
        document.getElementById('kbHits').innerHTML = (data.rag.retrieved_chunks||[]).map(h=>`
          <span class="badge badge-g">[${h.chunk_id}] ${h.title} (BM25: ${h.bm25_score})</span>
        `).join('');
        document.getElementById('draftBox').value = data.rag.draft || '';
      } finally {
        btn.disabled = false; btn.textContent = 'Extract + Retrieve RAG';
      }
    }

    async function saveMockLead(){
      if(!latest) return;
      await fetch('/api/mock-leads', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({
          company: latest.company_name || '[Mock] Extracted Buyer',
          market: 'Demo Market',
          company_type: (latest.qualification && latest.qualification.company_type) || 'contractor',
          score: ((latest.qualification && latest.qualification.buyer_intent_score) || 8) + '/10',
          email: 'demo@example.com',
          scoring_mode: latest.rag.mode
        })
      });
      loadCrm();
    }

    async function loadCrm(){
      const rows = await (await fetch('/api/mock-leads')).json();
      document.getElementById('crmRows').innerHTML = rows.map(r=>`
        <tr><td>${r.id}</td><td><strong>${r.company}</strong></td><td>${r.market}</td>
        <td><span class="badge">${r.company_type}</span></td><td>${r.score}</td><td>${r.scoring_mode}</td><td>${r.status}</td></tr>
      `).join('');
    }
    runIntent();
    loadCrm();
  </script>
</body>
</html>
"""


class DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def _json(self, obj: object, code: int = 200) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            raw = DEMO_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif self.path == "/api/mock-leads":
            self._json(read_mock_leads())
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        n = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
        try:
            if self.path == "/api/intent":
                self._json(generate_intent_queries(body.get("query", "")))
            elif self.path == "/api/qualify-and-rag":
                url = body.get("url", "").strip()
                raw_text = body.get("text", "").strip()
                if url:
                    prof = extract_company_profile(url)
                    qual = qualify_buyer(prof).to_dict()
                    reqs = extract_certs_and_terms(prof.clean_excerpt)
                    rag = synthesize_grounded_demo_reply(RAG, prof.company_name, prof.clean_excerpt)
                    self._json({"company_name": prof.company_name, "emails": prof.emails, "extracted_requirements": reqs, "qualification": qual, "rag": rag})
                else:
                    reqs = extract_certs_and_terms(raw_text)
                    rag = synthesize_grounded_demo_reply(RAG, "Demo Overseas Buyer", raw_text)
                    self._json({"company_name": "Demo Overseas Buyer (Text Input)", "extracted_requirements": reqs, "qualification": {"buyer_intent_score": 9, "company_type": "contractor", "scoring_mode": "text_intent_probe"}, "rag": rag})
            elif self.path == "/api/mock-leads":
                rows = read_mock_leads()
                rows.insert(0, {"id": f"MOCK-{len(rows)+1:03d}", "created_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "company": body.get("company", "Demo Buyer"), "market": body.get("market", "Global"), "company_type": body.get("company_type", "distributor"), "score": body.get("score", "8/10"), "email": body.get("email", "demo@example.com"), "scoring_mode": body.get("scoring_mode", "rag_bm25_grounded"), "status": "Approved (Mock)"})
                write_mock_leads(rows)
                self._json({"ok": True})
            else:
                self._json({"error": "Not found"}, 404)
        except Exception as exc:
            self._json({"error": str(exc)}, 400)


def main() -> None:
    if "--self-test" in sys.argv:
        q = generate_intent_queries("Dubai aluminum windows porcelain tiles factory audit")
        rag = synthesize_grounded_demo_reply(RAG, "Demo Buyer", "porcelain tiles aluminum windows SASO CE factory audit")
        print(f"SHOWCASE_V2_OK: channels={len(q['channels'])}, kb_chunks={len(RAG.chunks)}, citations={rag['citations']}")
        return
    url = f"http://{HOST}:{PORT}"
    server = ThreadingHTTPServer((HOST, PORT), DemoHandler)
    print(f"Anonymized AI Agent + BM25 RAG Demo v2.0 running at {url}")
    if "--no-browser" not in sys.argv:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    server.serve_forever()


if __name__ == "__main__":
    main()
