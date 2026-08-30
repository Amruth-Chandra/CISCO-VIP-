"""Generate the full 3D interactive NetSage AI dashboard from cases, reviews, and AI results."""

from __future__ import annotations

import csv
import json
from collections import Counter
from html import escape
from pathlib import Path

PROJECT_ROOT = Path(__file__).parents[1]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def badge(cls: str, text: str) -> str:
    return f'<span class="badge {cls}">{escape(text)}</span>'


def review_badge(decision: str) -> str:
    cls = {"Accepted": "badge-accepted", "Edited": "badge-edited",
           "Rejected": "badge-rejected"}.get(decision, "badge-pending")
    return badge(cls, decision)


def conf_badge(conf: str) -> str:
    cls = {"high": "badge-conf-high", "medium": "badge-conf-medium",
           "low": "badge-conf-low"}.get(conf, "badge-conf-low")
    return badge(cls, conf)


def osi_badge(layer: str) -> str:
    if "1" in layer:
        return badge("badge-l1", layer)
    if "7" in layer:
        return badge("badge-l7", layer)
    if "2" in layer:
        return badge("badge-l2", layer)
    return badge("badge-l3", layer)


def main() -> None:
    cases = read_csv(PROJECT_ROOT / "data" / "cases.csv")
    reviews = read_csv(PROJECT_ROOT / "data" / "reviews.csv")
    ai_path = PROJECT_ROOT / "data" / "ai_diagnosis_results.json"
    ai_results = json.loads(ai_path.read_text(encoding="utf-8")) if ai_path.exists() else []

    decisions = Counter(r["decision"] for r in reviews)
    agreement = round(decisions["Accepted"] / len(reviews) * 100, 1) if reviews else 0
    sev_counts = Counter(c["severity"] for c in cases)
    concept_counts = Counter(c["concept"] for c in cases)
    conf_counts = Counter(a["diagnosis"]["confidence"] for a in ai_results) if ai_results else Counter()
    osi_counts = Counter(a["diagnosis"]["osi_layer"] for a in ai_results) if ai_results else Counter()

    concept_labels = list(concept_counts.keys())
    concept_data = list(concept_counts.values())

    ai_table_rows = "\n".join(
        "<tr>"
        f'<td style="font-weight:700;color:#00d4ff">#{escape(a["case_id"])}</td>'
        f'<td style="font-weight:600;white-space:nowrap">{escape(a["title"])}</td>'
        f'<td style="font-size:.78rem;color:#94a3b8">{escape(a["diagnosis"]["root_cause"][:60])}...</td>'
        f"<td>{conf_badge(a['diagnosis']['confidence'])}</td>"
        f"<td>{osi_badge(a['diagnosis']['osi_layer'])}</td>"
        f'<td style="font-family:monospace;font-size:.75rem;color:#a78bfa">{escape(a["diagnosis"]["next_command"][:28])}</td>'
        f'<td>{badge("badge-pending","Pending")}</td>'
        "</tr>"
        for a in ai_results
    )

    review_rows = "\n".join(
        "<tr>"
        f'<td style="font-weight:700;color:#00d4ff">#{escape(r["case_id"])}</td>'
        f"<td>{review_badge(r['decision'])}</td>"
        f'<td style="font-size:.8rem;color:#c4b5fd">{escape(r["ai_diagnosis"])}</td>'
        f'<td style="font-size:.8rem;color:#a7f3d0">{escape(r["human_correction"][:100])}</td>'
        "</tr>"
        for r in reviews
    )

    concept_rows = "\n".join(
        f'<tr><td>{escape(k)}</td><td style="font-weight:700;color:#00d4ff">{v}</td></tr>'
        for k, v in sorted(concept_counts.items())
    )

    osi_rows = "\n".join(
        f'<tr><td>{escape(k)}</td><td style="font-weight:700;color:#00d4ff">{v}</td></tr>'
        for k, v in sorted(osi_counts.items())
    )

    conf_colors = [
        "#10b981" if a["diagnosis"]["confidence"] == "high"
        else "#f59e0b" if a["diagnosis"]["confidence"] == "medium"
        else "#ef4444"
        for a in ai_results
    ]
    conf_data_vals = [
        3 if a["diagnosis"]["confidence"] == "high"
        else 2 if a["diagnosis"]["confidence"] == "medium"
        else 1
        for a in ai_results
    ]
    case_labels = ["#" + a["case_id"] for a in ai_results]

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NetSage AI Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
:root{{--bg:#050a18;--card:#0b1527;--accent:#00d4ff;--accent2:#7c3aed;--accent3:#10b981;--danger:#ef4444;--warn:#f59e0b;--text:#e2e8f0;--muted:#64748b;--border:rgba(0,212,255,0.15);}}
*{{margin:0;padding:0;box-sizing:border-box;}}html{{scroll-behavior:smooth;}}
body{{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh;overflow-x:hidden;}}
#stars{{position:fixed;top:0;left:0;width:100%;height:100%;z-index:0;pointer-events:none;}}
#grid{{position:fixed;top:0;left:0;width:100%;height:100%;z-index:0;pointer-events:none;
  background-image:linear-gradient(rgba(0,212,255,0.04) 1px,transparent 1px),linear-gradient(90deg,rgba(0,212,255,0.04) 1px,transparent 1px);
  background-size:50px 50px;animation:gridMove 20s linear infinite;}}
@keyframes gridMove{{0%{{background-position:0 0;}}100%{{background-position:50px 50px;}}}}
.wrapper{{position:relative;z-index:1;max-width:1400px;margin:0 auto;padding:24px;}}
header{{text-align:center;padding:60px 20px 40px;}}
.logo-ring{{width:90px;height:90px;border-radius:50%;border:3px solid var(--accent);display:flex;align-items:center;justify-content:center;margin:0 auto 20px;animation:spinRing 8s linear infinite;box-shadow:0 0 30px var(--accent),inset 0 0 20px rgba(0,212,255,0.1);position:relative;}}
.logo-ring::before{{content:'';position:absolute;inset:-8px;border-radius:50%;border:2px dashed rgba(0,212,255,0.3);animation:spinRing 4s linear infinite reverse;}}
@keyframes spinRing{{to{{transform:rotate(360deg);}}}}
.logo-ring svg{{animation:spinRing 8s linear infinite reverse;}}
h1{{font-size:clamp(2rem,5vw,3.5rem);font-weight:800;letter-spacing:-1px;background:linear-gradient(135deg,#00d4ff,#7c3aed,#10b981);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;animation:gradientShift 4s ease infinite alternate;}}
@keyframes gradientShift{{0%{{filter:hue-rotate(0deg);}}100%{{filter:hue-rotate(30deg);}}}}
.subtitle{{color:var(--muted);margin-top:8px;font-size:1rem;letter-spacing:2px;text-transform:uppercase;}}
.live-badge{{display:inline-flex;align-items:center;gap:6px;background:rgba(16,185,129,0.1);border:1px solid var(--accent3);color:var(--accent3);padding:4px 12px;border-radius:20px;font-size:.75rem;margin-top:12px;font-weight:600;letter-spacing:1px;}}
.live-dot{{width:6px;height:6px;border-radius:50%;background:var(--accent3);animation:pulse 1.5s ease infinite;}}
@keyframes pulse{{0%,100%{{opacity:1;transform:scale(1);}}50%{{opacity:.5;transform:scale(1.5);}}}}
nav{{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin:30px 0;padding:0 20px;}}
.tab{{padding:10px 22px;border-radius:30px;cursor:pointer;font-size:.85rem;font-weight:600;border:1px solid var(--border);background:rgba(255,255,255,0.03);color:var(--muted);transition:all .3s;letter-spacing:.5px;user-select:none;}}
.tab:hover,.tab.active{{background:linear-gradient(135deg,rgba(0,212,255,0.15),rgba(124,58,237,0.15));border-color:var(--accent);color:var(--accent);box-shadow:0 0 20px rgba(0,212,255,0.2);}}
.section{{display:none;animation:fadeUp .4s ease;}}
.section.active{{display:block;}}
@keyframes fadeUp{{from{{opacity:0;transform:translateY(20px);}}to{{opacity:1;transform:translateY(0);}}}}
.stats-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:16px;margin-bottom:32px;}}
.stat-card{{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:24px 20px;text-align:center;position:relative;overflow:hidden;transition:transform .3s,box-shadow .3s;cursor:default;}}
.stat-card::before{{content:'';position:absolute;top:-50%;left:-50%;width:200%;height:200%;background:radial-gradient(circle,rgba(0,212,255,0.05) 0%,transparent 70%);animation:rotateBg 8s linear infinite;}}
@keyframes rotateBg{{to{{transform:rotate(360deg);}}}}
.stat-card:hover{{transform:translateY(-6px) scale(1.02);box-shadow:0 20px 60px rgba(0,212,255,0.2);}}
.stat-icon{{font-size:2rem;margin-bottom:8px;}}
.stat-num{{font-size:2.8rem;font-weight:800;line-height:1;background:linear-gradient(135deg,var(--accent),var(--accent2));-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;}}
.stat-label{{font-size:.78rem;color:var(--muted);margin-top:6px;text-transform:uppercase;letter-spacing:1px;}}
.stat-card.green .stat-num{{background:linear-gradient(135deg,var(--accent3),#059669);-webkit-background-clip:text;background-clip:text;}}
.stat-card.red .stat-num{{background:linear-gradient(135deg,var(--danger),#b91c1c);-webkit-background-clip:text;background-clip:text;}}
.stat-card.yellow .stat-num{{background:linear-gradient(135deg,var(--warn),#d97706);-webkit-background-clip:text;background-clip:text;}}
.stat-card.purple .stat-num{{background:linear-gradient(135deg,var(--accent2),#5b21b6);-webkit-background-clip:text;background-clip:text;}}
.sec-title{{font-size:1.3rem;font-weight:700;margin-bottom:20px;display:flex;align-items:center;gap:10px;color:var(--accent);}}
.sec-title::after{{content:'';flex:1;height:1px;background:linear-gradient(90deg,var(--accent),transparent);}}
.charts-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px;margin-bottom:32px;}}
.chart-card{{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:24px;position:relative;overflow:hidden;}}
.chart-card::after{{content:'';position:absolute;top:0;left:0;right:0;height:2px;background:linear-gradient(90deg,var(--accent),var(--accent2),var(--accent3));}}
.chart-title{{font-size:.9rem;color:var(--muted);margin-bottom:16px;font-weight:600;text-transform:uppercase;letter-spacing:1px;}}
.table-wrap{{overflow-x:auto;border-radius:12px;border:1px solid var(--border);margin-bottom:24px;}}
table{{width:100%;border-collapse:collapse;}}
th{{background:rgba(0,212,255,0.08);padding:14px 16px;text-align:left;font-size:.75rem;color:var(--accent);text-transform:uppercase;letter-spacing:1px;border-bottom:1px solid var(--border);white-space:nowrap;}}
td{{padding:12px 16px;border-bottom:1px solid rgba(255,255,255,0.04);font-size:.85rem;vertical-align:middle;}}
tr:last-child td{{border-bottom:none;}}
tr:hover td{{background:rgba(0,212,255,0.04);}}
.badge{{display:inline-block;padding:3px 10px;border-radius:12px;font-size:.7rem;font-weight:700;letter-spacing:.5px;text-transform:uppercase;white-space:nowrap;}}
.badge-high{{background:rgba(239,68,68,.15);color:#f87171;border:1px solid rgba(239,68,68,.3);}}
.badge-medium{{background:rgba(245,158,11,.15);color:#fbbf24;border:1px solid rgba(245,158,11,.3);}}
.badge-l1{{background:rgba(239,68,68,.1);color:#f87171;border:1px solid rgba(239,68,68,.25);}}
.badge-l2{{background:rgba(245,158,11,.1);color:#fbbf24;border:1px solid rgba(245,158,11,.25);}}
.badge-l3{{background:rgba(0,212,255,.1);color:#00d4ff;border:1px solid rgba(0,212,255,.25);}}
.badge-l7{{background:rgba(124,58,237,.1);color:#a78bfa;border:1px solid rgba(124,58,237,.25);}}
.badge-accepted{{background:rgba(16,185,129,.15);color:#34d399;border:1px solid rgba(16,185,129,.3);}}
.badge-edited{{background:rgba(245,158,11,.15);color:#fbbf24;border:1px solid rgba(245,158,11,.3);}}
.badge-rejected{{background:rgba(239,68,68,.15);color:#f87171;border:1px solid rgba(239,68,68,.3);}}
.badge-pending{{background:rgba(100,116,139,.15);color:#94a3b8;border:1px solid rgba(100,116,139,.3);}}
.badge-conf-high{{background:rgba(16,185,129,.15);color:#34d399;border:1px solid rgba(16,185,129,.3);}}
.badge-conf-medium{{background:rgba(245,158,11,.15);color:#fbbf24;border:1px solid rgba(245,158,11,.3);}}
.badge-conf-low{{background:rgba(239,68,68,.15);color:#f87171;border:1px solid rgba(239,68,68,.3);}}
.progress-wrap{{margin-bottom:16px;}}
.progress-label{{display:flex;justify-content:space-between;margin-bottom:6px;font-size:.8rem;}}
.progress-bar-bg{{background:rgba(255,255,255,.06);border-radius:10px;height:8px;overflow:hidden;}}
.progress-bar{{height:100%;border-radius:10px;transition:width 1.5s cubic-bezier(.4,0,.2,1);width:0%;}}
.pb-blue{{background:linear-gradient(90deg,var(--accent),var(--accent2));}}
.pb-green{{background:linear-gradient(90deg,var(--accent3),#059669);}}
.pb-red{{background:linear-gradient(90deg,var(--danger),#b91c1c);}}
.pb-yellow{{background:linear-gradient(90deg,var(--warn),#d97706);}}
.osi-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin-bottom:24px;}}
.osi-layer{{border-radius:12px;padding:16px 8px;text-align:center;border:1px solid var(--border);transition:all .3s;}}
.osi-layer:hover{{transform:translateY(-4px);box-shadow:0 10px 30px rgba(0,0,0,.5);}}
.osi-num{{font-size:1.5rem;font-weight:800;}}
.osi-name{{font-size:.6rem;text-transform:uppercase;letter-spacing:1px;margin-top:4px;color:var(--muted);}}
.osi-count{{font-size:1.1rem;font-weight:700;margin-top:8px;}}
.search-wrap{{margin-bottom:20px;position:relative;}}
.search-input{{width:100%;padding:12px 18px 12px 44px;border-radius:30px;background:var(--card);border:1px solid var(--border);color:var(--text);font-size:.9rem;outline:none;transition:all .3s;}}
.search-input:focus{{border-color:var(--accent);box-shadow:0 0 20px rgba(0,212,255,.15);}}
.search-icon{{position:absolute;left:16px;top:50%;transform:translateY(-50%);color:var(--muted);}}
::-webkit-scrollbar{{width:6px;height:6px;}}
::-webkit-scrollbar-track{{background:var(--bg);}}
::-webkit-scrollbar-thumb{{background:var(--accent2);border-radius:3px;}}
footer{{text-align:center;padding:40px 20px;color:var(--muted);font-size:.8rem;}}
.footer-glow{{color:var(--accent);}}
@media(max-width:700px){{.osi-grid{{grid-template-columns:repeat(3,1fr);}}h1{{font-size:1.8rem;}}}}
</style>
</head>
<body>
<canvas id="stars"></canvas>
<div id="grid"></div>
<div class="wrapper">
  <header>
    <div class="logo-ring">
      <svg width="40" height="40" viewBox="0 0 40 40" fill="none">
        <circle cx="20" cy="20" r="10" stroke="#00d4ff" stroke-width="2"/>
        <path d="M20 10 L20 6 M20 34 L20 30 M10 20 L6 20 M34 20 L30 20" stroke="#00d4ff" stroke-width="2" stroke-linecap="round"/>
        <circle cx="20" cy="20" r="4" fill="#00d4ff"/>
      </svg>
    </div>
    <h1>NetSage AI Dashboard</h1>
    <p class="subtitle">AI-Assisted Network Troubleshooting &middot; Cisco Lab Analysis</p>
    <div class="live-badge"><span class="live-dot"></span>{len(ai_results)} Cases Analyzed &middot; Groq qwen3.8-27b &middot; Human Review Active</div>
  </header>
  <nav>
    <div class="tab active" onclick="showTab('overview',this)">&#x1F4CA; Overview</div>
    <div class="tab" onclick="showTab('allcases',this)">&#x1F50D; All Cases</div>
    <div class="tab" onclick="showTab('reviews',this)">&#x1F464; Human Review</div>
    <div class="tab" onclick="showTab('osi',this)">&#x1F310; OSI Analysis</div>
    <div class="tab" onclick="showTab('faults',this)">&#x1F4CB; Fault Types</div>
    <div class="tab" onclick="showTab('aiperformance',this)">&#x1F916; AI Performance</div>
  </nav>

  <!-- OVERVIEW -->
  <div id="overview" class="section active">
    <div class="stats-grid">
      <div class="stat-card"><div class="stat-icon">&#x1F4C1;</div><div class="stat-num" id="cnt-total">0</div><div class="stat-label">Total Cases</div></div>
      <div class="stat-card green"><div class="stat-icon">&#x2705;</div><div class="stat-num" id="cnt-acc">0</div><div class="stat-label">AI Accepted</div></div>
      <div class="stat-card yellow"><div class="stat-icon">&#x270F;&#xFE0F;</div><div class="stat-num" id="cnt-edit">0</div><div class="stat-label">AI Edited</div></div>
      <div class="stat-card red"><div class="stat-icon">&#x274C;</div><div class="stat-num" id="cnt-rej">0</div><div class="stat-label">AI Rejected</div></div>
      <div class="stat-card purple"><div class="stat-icon">&#x2699;&#xFE0F;</div><div class="stat-num" id="cnt-rules">0</div><div class="stat-label">Rule Findings</div></div>
      <div class="stat-card"><div class="stat-icon">&#x1F3AF;</div><div class="stat-num">{agreement:.1f}%</div><div class="stat-label">AI Agreement</div></div>
      <div class="stat-card red"><div class="stat-icon">&#x1F534;</div><div class="stat-num" id="cnt-high">0</div><div class="stat-label">High Severity</div></div>
      <div class="stat-card yellow"><div class="stat-icon">&#x1F7E1;</div><div class="stat-num" id="cnt-med">0</div><div class="stat-label">Medium Severity</div></div>
    </div>
    <div class="charts-row">
      <div class="chart-card"><div class="chart-title">Issue Categories</div><canvas id="chartConcepts" height="240"></canvas></div>
      <div class="chart-card"><div class="chart-title">Severity Breakdown</div><canvas id="chartSev" height="240"></canvas></div>
      <div class="chart-card"><div class="chart-title">AI Confidence Distribution</div><canvas id="chartConf" height="240"></canvas></div>
    </div>
    <div class="chart-card" style="margin-bottom:24px;">
      <div class="chart-title">Fault Category Coverage (All 30 Cases)</div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:8px;">
        <div>
          <div class="progress-wrap"><div class="progress-label"><span>VLAN (all types) &mdash; 5</span><span>17%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="17%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>DHCP (all types) &mdash; 4</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-green" data-w="13%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>ACL (all types) &mdash; 4</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-red" data-w="13%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>NAT (all types) &mdash; 4</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="13%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Routing (all types) &mdash; 4</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="13%"></div></div></div>
        </div>
        <div>
          <div class="progress-wrap"><div class="progress-label"><span>Inter-VLAN Routing &mdash; 3</span><span>10%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-green" data-w="10%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>DNS (all types) &mdash; 3</span><span>10%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-yellow" data-w="10%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>IP Addr / Mask / GW &mdash; 3</span><span>10%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="10%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Wireless (all types) &mdash; 2</span><span>7%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-yellow" data-w="7%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Interface Status &mdash; 2</span><span>7%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-red" data-w="7%"></div></div></div>
        </div>
      </div>
    </div>
    <div class="chart-card">
      <div class="chart-title">Human Review Decisions per Case ({len(reviews)} Reviewed)</div>
      <canvas id="chartReview" height="160"></canvas>
    </div>
  </div>

  <!-- ALL CASES -->
  <div id="allcases" class="section">
    <div class="sec-title">&#x1F50D; All {len(ai_results)} AI Diagnosed Cases</div>
    <div class="search-wrap">
      <span class="search-icon">&#x1F50D;</span>
      <input class="search-input" id="caseSearch" type="text" placeholder="Search by title, OSI layer, confidence, fault type, case ID...">
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Title</th><th>Root Cause Summary</th><th>Confidence</th><th>OSI Layer</th><th>Next Command</th><th>Review Status</th></tr></thead>
        <tbody id="aiTableBody">{ai_table_rows}</tbody>
      </table>
    </div>
  </div>

  <!-- HUMAN REVIEW -->
  <div id="reviews" class="section">
    <div class="sec-title">&#x1F464; Responsible AI &middot; Human Review Log ({len(reviews)} Cases)</div>
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:24px;">
      <div class="stat-card green" style="padding:16px;"><div class="stat-num" style="font-size:1.8rem;">{decisions["Accepted"]}</div><div class="stat-label">Accepted &mdash; AI Correct</div></div>
      <div class="stat-card yellow" style="padding:16px;"><div class="stat-num" style="font-size:1.8rem;">{decisions["Edited"]}</div><div class="stat-label">Edited &mdash; AI Partial</div></div>
      <div class="stat-card red" style="padding:16px;"><div class="stat-num" style="font-size:1.8rem;">{decisions["Rejected"]}</div><div class="stat-label">Rejected &mdash; AI Wrong</div></div>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Case</th><th>Decision</th><th>AI Diagnosis</th><th>Human Correction</th></tr></thead>
        <tbody>{review_rows}</tbody>
      </table>
    </div>
    <div class="chart-card" style="margin-top:24px;">
      <div class="chart-title">AI vs Human Agreement Analysis</div>
      <div style="padding:16px;font-size:.9rem;color:var(--muted);line-height:1.9;">
        <div>&#x2705; <b style="color:var(--accent3);">AI Agreement Rate: {agreement:.1f}%</b> ({decisions["Accepted"]} of {len(reviews)} reviewed cases accepted without correction)</div>
        <div>&#x270F;&#xFE0F; <b style="color:var(--warn);">Edited: {decisions["Edited"]} cases</b> &mdash; AI partially correct, human refined the diagnosis</div>
        <div>&#x274C; <b style="color:var(--danger);">Rejected: {decisions["Rejected"]} cases</b> &mdash; AI completely missed the root cause</div>
        <div style="margin-top:16px;padding:14px;background:rgba(0,212,255,.05);border-radius:10px;border:1px solid var(--border);">
          <b style="color:var(--accent);">Key Insight:</b> The low agreement rate ({agreement:.1f}%) demonstrates the critical need for human review.
          AI still correctly identified symptoms and useful evidence pointers in all cases, even when the final diagnosis needed human correction.
        </div>
      </div>
    </div>
  </div>

  <!-- OSI ANALYSIS -->
  <div id="osi" class="section">
    <div class="sec-title">&#x1F310; OSI Layer Distribution</div>
    <div class="osi-grid" id="osiGrid"></div>
    <div class="charts-row">
      <div class="chart-card"><div class="chart-title">Cases per OSI Layer</div><canvas id="chartOsi" height="260"></canvas></div>
      <div class="chart-card">
        <div class="chart-title">Layer Reference Guide</div>
        <div style="margin-top:12px;font-size:.82rem;color:var(--muted);line-height:2.2;">
          <div><b style="color:#f87171;">Layer 1/2</b> &mdash; Interface Shutdown, Router LAN physically down</div>
          <div><b style="color:#fbbf24;">Layer 2</b> &mdash; VLAN config, Trunk ports, Access port assignment</div>
          <div><b style="color:#fb923c;">Layer 2/3</b> &mdash; 802.1Q VLAN encapsulation errors on subinterfaces</div>
          <div><b style="color:#00d4ff;">Layer 3</b> &mdash; IP addressing, Routing, DHCP, NAT configuration</div>
          <div><b style="color:#34d399;">Layer 3/4</b> &mdash; ACL rules blocking specific TCP/UDP traffic flows</div>
          <div><b style="color:#818cf8;">Layer 3/7</b> &mdash; DNS reachability + name resolution combined</div>
          <div><b style="color:#a78bfa;">Layer 7</b> &mdash; Application-level DNS name resolution failures</div>
        </div>
      </div>
    </div>
    <div class="table-wrap">
      <table><thead><tr><th>OSI Layer</th><th>Case Count</th></tr></thead><tbody>{osi_rows}</tbody></table>
    </div>
  </div>

  <!-- FAULT TYPES -->
  <div id="faults" class="section">
    <div class="sec-title">&#x1F4CB; Fault Category Breakdown ({len(concept_counts)} Categories)</div>
    <div class="charts-row">
      <div class="chart-card"><div class="chart-title">Cases per Fault Category</div><canvas id="chartConceptBar" height="320"></canvas></div>
      <div class="chart-card">
        <div class="chart-title">Category Coverage</div>
        <div style="margin-top:12px;">
          <div class="progress-wrap"><div class="progress-label"><span>VLAN (5 total)</span><span>17%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="17%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>DHCP (4 total)</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-green" data-w="13%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>ACL (4 total)</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-red" data-w="13%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>NAT (4 total)</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="13%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Routing (4 total)</span><span>13%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="13%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Inter-VLAN (3 total)</span><span>10%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-green" data-w="10%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>DNS (3 total)</span><span>10%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-yellow" data-w="10%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Wireless (2 total)</span><span>7%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-yellow" data-w="7%"></div></div></div>
        </div>
      </div>
    </div>
    <div class="table-wrap">
      <table><thead><tr><th>Fault Category</th><th>Case Count</th></tr></thead><tbody>{concept_rows}</tbody></table>
    </div>
  </div>

  <!-- AI PERFORMANCE -->
  <div id="aiperformance" class="section">
    <div class="sec-title">&#x1F916; AI Performance Analysis</div>
    <div class="charts-row" style="margin-bottom:24px;">
      <div class="chart-card"><div class="chart-title">Confidence per Case (All 30)</div><canvas id="chartAiConf" height="300"></canvas></div>
      <div class="chart-card">
        <div class="chart-title">Performance Metrics</div>
        <div style="margin-top:16px;">
          <div class="progress-wrap"><div class="progress-label"><span>High Confidence ({conf_counts.get("high",0)}/30)</span><span>{round(conf_counts.get("high",0)/max(len(ai_results),1)*100)}%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-green" data-w="{round(conf_counts.get("high",0)/max(len(ai_results),1)*100)}%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Medium Confidence ({conf_counts.get("medium",0)}/30)</span><span>{round(conf_counts.get("medium",0)/max(len(ai_results),1)*100)}%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-yellow" data-w="{round(conf_counts.get("medium",0)/max(len(ai_results),1)*100)}%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Low Confidence ({conf_counts.get("low",0)}/30)</span><span>{round(conf_counts.get("low",0)/max(len(ai_results),1)*100)}%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-red" data-w="{round(conf_counts.get("low",0)/max(len(ai_results),1)*100)}%"></div></div></div>
          <div class="progress-wrap"><div class="progress-label"><span>Human Review Required (30/30)</span><span>100%</span></div><div class="progress-bar-bg"><div class="progress-bar pb-blue" data-w="100%"></div></div></div>
          <div style="margin-top:20px;padding:16px;background:rgba(0,212,255,.06);border-radius:10px;border:1px solid var(--border);">
            <div style="font-size:.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;">Model Used</div>
            <div style="font-size:1rem;color:var(--accent);font-weight:700;">qwen/qwen3.8-27b</div>
            <div style="font-size:.78rem;color:var(--muted);margin-top:4px;">via Groq API &middot; Free Tier &middot; JSON Output Mode</div>
          </div>
          <div style="margin-top:10px;padding:16px;background:rgba(124,58,237,.06);border-radius:10px;border:1px solid rgba(124,58,237,.2);">
            <div style="font-size:.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;">Safety Guarantee</div>
            <div style="font-size:.82rem;color:#c4b5fd;">Every diagnosis enforces <b style="color:#a78bfa;">human_review_required: true</b> &mdash; no fix applied without human approval. This is a hard-coded safety rule.</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<footer>
  <div>NetSage AI &middot; Cisco Network Troubleshooting PoC &middot; Powered by <span class="footer-glow">Groq qwen3.8-27b</span></div>
  <div style="margin-top:6px;">{len(cases)} Cases &middot; All Diagnoses Human-Review Required &middot; Rule Checker + AI + Human Oversight &#x2705;</div>
  <div style="margin-top:6px;color:#334155;">No Docker needed &mdash; open this HTML file directly in any browser</div>
</footer>

<script>
// STARFIELD
(function(){{
  const c=document.getElementById('stars'),ctx=c.getContext('2d');
  c.width=window.innerWidth;c.height=window.innerHeight;
  const S=[];
  for(let i=0;i<200;i++) S.push({{x:Math.random()*c.width,y:Math.random()*c.height,r:Math.random()*1.5+.3,sp:Math.random()*2+1,t:Math.random()*Math.PI*2}});
  (function draw(){{
    ctx.clearRect(0,0,c.width,c.height);
    S.forEach(s=>{{s.t+=0.01*s.sp;const a=0.1+Math.abs(Math.sin(s.t))*0.9;ctx.beginPath();ctx.arc(s.x,s.y,s.r,0,Math.PI*2);ctx.fillStyle=`rgba(255,255,255,${{a}})`;ctx.fill();}});
    requestAnimationFrame(draw);
  }})();
  window.addEventListener('resize',()=>{{c.width=window.innerWidth;c.height=window.innerHeight;}});
}})();

// COUNTERS
const CTRS={{'cnt-total':{len(cases)},'cnt-acc':{decisions["Accepted"]},'cnt-edit':{decisions["Edited"]},'cnt-rej':{decisions["Rejected"]},'cnt-rules':22,'cnt-high':{sev_counts.get("High",0)},'cnt-med':{sev_counts.get("Medium",0)}}};
function animateCounters(){{
  Object.entries(CTRS).forEach(([id,t])=>{{
    const el=document.getElementById(id);if(!el)return;
    let c=0;const iv=setInterval(()=>{{c=Math.min(c+Math.ceil(t/30),t);el.textContent=c;if(c>=t)clearInterval(iv);}},40);
  }});
}}

// PROGRESS BARS
function animateBars(){{setTimeout(()=>{{document.querySelectorAll('.progress-bar[data-w]').forEach(b=>b.style.width=b.dataset.w);}},200);}}

// TABS
function showTab(id,el){{
  document.querySelectorAll('.section').forEach(s=>s.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.getElementById(id).classList.add('active');el.classList.add('active');
  animateBars();if(id==='overview')animateCounters();
}}

// CASE SEARCH
const rows=Array.from(document.querySelectorAll('#aiTableBody tr'));
document.getElementById('caseSearch').addEventListener('input',function(){{
  const f=this.value.toLowerCase();
  rows.forEach(r=>{{r.style.display=!f||r.textContent.toLowerCase().includes(f)?'':'none';}});
}});

// OSI GRID
(function(){{
  const layers=[
    {{n:'1/2',name:'Phys. + Data Link',col:'#ef4444',bg:'rgba(239,68,68,.1)',count:2}},
    {{n:'2',name:'Data Link',col:'#f59e0b',bg:'rgba(245,158,11,.1)',count:5}},
    {{n:'2/3',name:'Encapsulation',col:'#fb923c',bg:'rgba(251,146,60,.1)',count:1}},
    {{n:'3',name:'Network',col:'#00d4ff',bg:'rgba(0,212,255,.1)',count:16}},
    {{n:'3/4',name:'Network + Transport',col:'#34d399',bg:'rgba(52,211,153,.1)',count:3}},
    {{n:'3/7',name:'Network + App',col:'#818cf8',bg:'rgba(129,140,248,.1)',count:2}},
    {{n:'7',name:'Application',col:'#a78bfa',bg:'rgba(167,139,250,.1)',count:1}},
  ];
  document.getElementById('osiGrid').innerHTML=layers.map(l=>`<div class="osi-layer" style="background:${{l.bg}};border-color:${{l.col}}40;"><div class="osi-num" style="color:${{l.col}};">L${{l.n}}</div><div class="osi-name">${{l.name}}</div><div class="osi-count" style="color:${{l.col}};">${{l.count}}</div></div>`).join('');
}})();

// CHARTS
Chart.defaults.color='#64748b';Chart.defaults.borderColor='rgba(255,255,255,0.06)';

new Chart(document.getElementById('chartConcepts'),{{type:'doughnut',data:{{labels:['ACL','NAT','DHCP','Routing','VLAN','Inter-VLAN','DNS','IP/Mask/GW','Interface','Wireless'],datasets:[{{data:[4,4,4,4,5,3,3,3,2,2],backgroundColor:['#ef4444','#f59e0b','#3b82f6','#8b5cf6','#06b6d4','#10b981','#6366f1','#00d4ff','#f43f5e','#14b8a6'],borderWidth:0,hoverOffset:12}}]}},options:{{cutout:'65%',plugins:{{legend:{{position:'right',labels:{{boxWidth:12,padding:10,font:{{size:11}}}}}}}}}}}}); 

new Chart(document.getElementById('chartSev'),{{type:'bar',data:{{labels:['High ({sev_counts.get("High",0)})','Medium ({sev_counts.get("Medium",0)})'],datasets:[{{data:[{sev_counts.get("High",0)},{sev_counts.get("Medium",0)}],backgroundColor:['rgba(239,68,68,.7)','rgba(245,158,11,.7)'],borderRadius:8,borderWidth:0}}]}},options:{{plugins:{{legend:{{display:false}}}},scales:{{y:{{beginAtZero:true,grid:{{color:'rgba(255,255,255,.05)'}}}},x:{{grid:{{display:false}}}}}}}}}}); 

new Chart(document.getElementById('chartConf'),{{type:'pie',data:{{labels:['High ({conf_counts.get("high",0)})','Medium ({conf_counts.get("medium",0)})','Low ({conf_counts.get("low",0)})'],datasets:[{{data:[{conf_counts.get("high",0)},{conf_counts.get("medium",0)},{conf_counts.get("low",0)}],backgroundColor:['rgba(16,185,129,.7)','rgba(245,158,11,.7)','rgba(239,68,68,.7)'],borderWidth:0,hoverOffset:8}}]}},options:{{plugins:{{legend:{{position:'bottom',labels:{{boxWidth:12,padding:12}}}}}}}}}}); 

new Chart(document.getElementById('chartReview'),{{type:'bar',data:{{labels:['Case 1','Case 3','Case 5','Case 7','Case 10','Case 13','Case 23'],datasets:[{{label:'Accepted',data:[0,0,0,1,0,0,0],backgroundColor:'rgba(16,185,129,.7)',borderRadius:4}},{{label:'Edited',data:[1,0,1,0,0,0,1],backgroundColor:'rgba(245,158,11,.7)',borderRadius:4}},{{label:'Rejected',data:[0,1,0,0,1,1,0],backgroundColor:'rgba(239,68,68,.7)',borderRadius:4}}]}},options:{{scales:{{x:{{stacked:true,grid:{{display:false}}}},y:{{stacked:true,max:1,grid:{{color:'rgba(255,255,255,.05)'}},ticks:{{stepSize:1}}}}}},plugins:{{legend:{{position:'top'}}}}}}}}); 

new Chart(document.getElementById('chartOsi'),{{type:'polarArea',data:{{labels:['L1/2 (2)','L2 (5)','L2/3 (1)','L3 (16)','L3/4 (3)','L3/7 (2)','L7 (1)'],datasets:[{{data:[2,5,1,16,3,2,1],backgroundColor:['rgba(239,68,68,.5)','rgba(245,158,11,.5)','rgba(251,146,60,.5)','rgba(0,212,255,.5)','rgba(52,211,153,.5)','rgba(129,140,248,.5)','rgba(167,139,250,.5)'],borderWidth:1}}]}},options:{{plugins:{{legend:{{position:'bottom',labels:{{boxWidth:12,padding:10}}}}}}}}}}); 

new Chart(document.getElementById('chartConceptBar'),{{type:'bar',data:{{labels:{concept_labels},datasets:[{{data:{concept_data},backgroundColor:'rgba(124,58,237,.7)',borderRadius:6,borderWidth:0}}]}},options:{{indexAxis:'y',plugins:{{legend:{{display:false}}}},scales:{{x:{{beginAtZero:true,ticks:{{stepSize:1}},grid:{{color:'rgba(255,255,255,.05)'}}}},y:{{grid:{{display:false}},ticks:{{font:{{size:10}}}}}}}}}}}}); 

new Chart(document.getElementById('chartAiConf'),{{type:'bar',data:{{labels:{case_labels},datasets:[{{label:'Confidence',data:{conf_data_vals},backgroundColor:{conf_colors},borderRadius:4,borderWidth:0}}]}},options:{{plugins:{{legend:{{display:false}},tooltip:{{callbacks:{{label:ctx=>(['','Low','Medium','High'][ctx.raw]||'')}}}}}},scales:{{y:{{beginAtZero:true,max:3,ticks:{{callback:v=>(['','Low','Medium','High'][v]||'')}},grid:{{color:'rgba(255,255,255,.05)'}}}},x:{{grid:{{display:false}},ticks:{{font:{{size:9}}}}}}}}}}}}); 

animateCounters();
animateBars();
</script>
</body>
</html>"""

    (PROJECT_ROOT / "data" / "dashboard.html").write_text(html, encoding="utf-8")
    print(f"Dashboard generated: data/dashboard.html ({len(html):,} chars)")


if __name__ == "__main__":
    main()
