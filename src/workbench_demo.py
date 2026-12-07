#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anonymized Interactive Demo Workbench for Technical Interviews
--------------------------------------------------------------
Run: python src/workbench_demo.py
Opens: http://127.0.0.1:8788
Uses 100% synthetic/mock leads in data/mock_leads.csv with zero personal data.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from agent_extractor import extract_company_profile  # noqa: E402
from llm_scorer import qualify_buyer  # noqa: E402

MOCK_CSV = ROOT / "data" / "mock_leads.csv"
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


DEMO_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cross-Border B2B AI Lead Agent — Architecture Demo</title>
  <style>
    :root { --bg:#0F172A; --card:#1E293B; --line:#334155; --text:#F8FAFC; --muted:#94A3B8; --accent:#38BDF8; --green:#10B981; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:var(--bg); color:var(--text); line-height:1.55; }
    header { padding:20px 28px; border-bottom:1px solid var(--line); background:#0B1120; }
    header h1 { margin:0; font-size:20px; color:var(--accent); }
    header p { margin:4px 0 0; font-size:13px; color:var(--muted); }
    main { max-width:1200px; margin:24px auto 48px; padding:0 20px; display:grid; gap:20px; }
    .grid { display:grid; grid-template-columns:1fr 1fr; gap:20px; }
    @media (max-width:900px){ .grid{ grid-template-columns:1fr; } }
    .card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:20px; }
    .card h2 { margin:0 0 8px; font-size:16px; color:#E2E8F0; }
    .sub { margin:0 0 14px; font-size:12.5px; color:var(--muted); }
    input, select, textarea { width:100%; padding:9px 11px; border-radius:8px; border:1px solid var(--line); background:#0F172A; color:#fff; font-size:13px; }
    .btn { padding:9px 15px; border-radius:8px; border:none; font-weight:600; cursor:pointer; font-size:13px; }
    .btn-primary { background:var(--accent); color:#0F172A; }
    .btn-green { background:var(--green); color:#052E16; }
    pre { background:#0B1120; border:1px solid var(--line); border-radius:8px; padding:12px; overflow:auto; font-size:12px; color:#A5F3FC; max-height:320px; }
    table { width:100%; border-collapse:collapse; font-size:12.5px; }
    th, td { text-align:left; padding:9px 8px; border-bottom:1px solid var(--line); }
    th { color:var(--muted); font-weight:600; }
    .badge { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; background:rgba(56,189,248,0.15); color:var(--accent); }
  </style>
</head>
<body>
  <header>
    <h1>Cross-Border B2B AI Lead &amp; Qualification Agent (Anonymized Demo)</h1>
    <p>Dual-Layer Funnel: Multi-Path Web Extractor &amp; Noise Filter → Layer-1 Deterministic Gate → Layer-2 LLM Structured JSON Scorer → Human-in-the-Loop CRM</p>
  </header>
  <main>
    <div class="grid">
      <section class="card">
        <h2>1. Live Dual-Layer Agent Pipeline Probe</h2>
        <p class="sub">Enter any public B2B website URL to inspect DOM cleaning, contact extraction, Layer-1 rule gate, and Layer-2 structured JSON output.</p>
        <div style="display:flex; gap:8px; margin-bottom:12px;">
          <input id="urlInput" type="text" placeholder="https://example.com" />
          <button class="btn btn-primary" id="runBtn" onclick="runPipeline()">Run Agent</button>
        </div>
        <pre id="jsonOutput">{ "status": "Ready — submit any public URL to inspect structured JSON output." }</pre>
      </section>

      <section class="card">
        <h2>2. Human-in-the-Loop Outreach Draft (Demo Brand)</h2>
        <p class="sub">Generated strictly from extracted signals; requires human review before sending to prevent hallucination and channel bans.</p>
        <textarea id="draftBox" rows="10" placeholder="Run the Agent pipeline on the left to auto-compose an outreach draft..."></textarea>
        <div style="margin-top:10px; display:flex; justify-content:flex-end;">
          <button class="btn btn-green" onclick="saveMockLead()">Approve &amp; Save to Mock CRM</button>
        </div>
      </section>
    </div>

    <section class="card">
      <h2>3. Anonymized Demo CRM Pipeline (Synthetic Dataset)</h2>
      <p class="sub">Backed by <code>data/mock_leads.csv</code> — contains zero real personal or production commercial records.</p>
      <table>
        <thead>
          <tr><th>ID</th><th>Company</th><th>Market</th><th>Role</th><th>Score</th><th>Mode</th><th>Status</th></tr>
        </thead>
        <tbody id="crmRows"></tbody>
      </table>
    </section>
  </main>
  <script>
    let latestResult = null;
    async function runPipeline() {
      const url = document.getElementById('urlInput').value.trim();
      if (!url) return;
      const btn = document.getElementById('runBtn');
      btn.disabled = true; btn.textContent = 'Running...';
      document.getElementById('jsonOutput').textContent = 'Probing homepage & contact routes...';
      try {
        const res = await fetch('/api/qualify', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ url })
        });
        const data = await res.json();
        latestResult = data;
        document.getElementById('jsonOutput').textContent = JSON.stringify(data, null, 2);
        if (data.draft) document.getElementById('draftBox').value = data.draft;
      } catch (e) {
        document.getElementById('jsonOutput').textContent = 'Error: ' + e.message;
      } finally {
        btn.disabled = false; btn.textContent = 'Run Agent';
      }
    }

    async function saveMockLead() {
      if (!latestResult || !latestResult.profile) return;
      await fetch('/api/mock-leads', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          company: latestResult.profile.company_name,
          market: 'Demo Market',
          company_type: latestResult.qualification.company_type,
          score: String(latestResult.qualification.buyer_intent_score) + '/10',
          email: (latestResult.profile.emails || ['demo@example.com'])[0],
          scoring_mode: latestResult.qualification.scoring_mode
        })
      });
      loadCrm();
    }

    async function loadCrm() {
      const res = await fetch('/api/mock-leads');
      const rows = await res.json();
      document.getElementById('crmRows').innerHTML = rows.map(r => `
        <tr>
          <td>${r.id}</td><td><strong>${r.company}</strong></td><td>${r.market}</td>
          <td><span class="badge">${r.company_type}</span></td><td>${r.score}</td>
          <td>${r.scoring_mode}</td><td>${r.status}</td>
        </tr>
      `).join('');
    }
    loadCrm();
  </script>
</body>
</html>
"""


class DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def _send_json(self, obj: object, code: int = 200) -> None:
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
            self._send_json(read_mock_leads())
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        try:
            if self.path == "/api/qualify":
                profile = extract_company_profile(body.get("url", ""))
                qual = qualify_buyer(profile)
                draft = (
                    f"Subject: Direct China sourcing & on-site QC support for {profile.company_name}\n\n"
                    f"Hi {profile.company_name} team,\n\n"
                    f"Noticed your focus as a {qual.company_type} ({', '.join(qual.needs_identified[:2])}). "
                    f"{qual.suggested_outreach_angle}\n\n"
                    f"Would you be open to comparing transparent factory-direct quotes on 1-2 items?\n\n"
                    f"Best regards,\nDemo Sourcing Team | https://demo-trade-brand.example"
                )
                self._send_json(
                    {
                        "profile": {
                            "url": profile.url,
                            "company_name": profile.company_name,
                            "visited_pages": profile.visited_pages,
                            "emails": profile.emails,
                            "whatsapp_numbers": profile.whatsapp_numbers,
                            "rule_score": profile.rule_score,
                            "buyer_signals": profile.buyer_signals,
                        },
                        "qualification": qual.to_dict(),
                        "draft": draft,
                    }
                )
            elif self.path == "/api/mock-leads":
                rows = read_mock_leads()
                new_id = f"MOCK-{len(rows) + 1:03d}"
                rows.insert(
                    0,
                    {
                        "id": new_id,
                        "created_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "company": body.get("company", "Demo Buyer"),
                        "market": body.get("market", "Global"),
                        "company_type": body.get("company_type", "distributor"),
                        "score": body.get("score", "8/10"),
                        "email": body.get("email", "demo@example.com"),
                        "scoring_mode": body.get("scoring_mode", "rule_fallback"),
                        "status": "Approved (Mock)",
                    },
                )
                write_mock_leads(rows)
                self._send_json({"ok": True})
            else:
                self._send_json({"error": "Not found"}, 404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, 400)


def main() -> None:
    if "--self-test" in sys.argv:
        print(f"SHOWCASE_SELF_TEST_OK: {len(read_mock_leads())} mock lead(s) loaded.")
        return
    url = f"http://{HOST}:{PORT}"
    server = ThreadingHTTPServer((HOST, PORT), DemoHandler)
    print(f"Anonymized AI Agent Demo Workbench running at {url}")
    if "--no-browser" not in sys.argv:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    server.serve_forever()


if __name__ == "__main__":
    main()
