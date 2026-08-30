# NetSage AI - Cisco Lab Network Troubleshooting Assistant

> **PROJECT 2 | Applied AI + Network Troubleshooting**
> Built as part of our Modern AI coursework assignment.

---

## What Is NetSage AI?

Ever spent an hour staring at a Cisco Packet Tracer lab wondering why pings are dropping, only to find you had the wrong default gateway typed in? That is exactly why we built **NetSage AI**.

NetSage AI is an AI-powered troubleshooting assistant for Cisco-style lab networks. You give it the symptoms, topology notes, and output of a few show commands - it tells you the likely root cause, which OSI layer the problem lives on, the next command to run, and suggested fix steps.

**The key rule:** The AI never acts alone. A human reviewer must approve every diagnosis before any fix is applied. That is hard-coded into every response as human_review_required: true.

---

## The Problem We Wanted to Solve

Junior network engineers usually know the individual commands. The struggle is connecting a symptom to the actual root cause. When a PC gets an IP address but cannot reach the server, is it VLAN, routing, DHCP, DNS, ACL, or NAT? Working through all possibilities manually takes time and experience.

NetSage AI acts like a knowledgeable senior engineer looking over your shoulder. It gives you the likely cause, the evidence it used, and the next logical step. You still verify and apply the fix yourself.

---

## How It Works

Two-stage analysis pipeline:

1. **Rule Checker** (scripts/rule_checker.py) - fast deterministic checks. Catches APIPA addresses, shutdown interfaces, missing VLANs. No AI needed for these patterns.
2. **AI Diagnosis** (scripts/diagnose_cases.py) - takes the case and rule findings, asks the AI to reason about the root cause. Output is always structured JSON.

JSON diagnosis fields: root_cause, confidence (low/medium/high), osi_layer, evidence, next_command, fix_steps, human_review_required.

---

## Dataset - 30 Cases

Categories covered:
- VLAN (creation, trunking, inter-VLAN routing): 5 cases
- DHCP (pool config, wrong subnet, exhaustion): 4 cases
- ACL (standard, extended, inbound blocks): 4 cases
- NAT (overload, static, ACL interaction): 4 cases
- Routing (static routes, missing routes): 4 cases
- Inter-VLAN Routing and 802.1Q: 3 cases
- DNS (resolution and reachability): 3 cases
- IP Addressing / Subnet Mask / Gateway: 3 cases
- Wireless connectivity: 2 cases
- Interface status (shutdown): 2 cases

Each case includes: title, symptom, topology note, show command output, expected fault, OSI layer, concept, severity.

---

## AI Model Used

- Model: qwen/qwen3.8-27b
- Provider: Groq API (free tier)
- Output: Structured JSON
- Prompt template: prompts/diagnose_prompt.md

We switched from OpenAI to Groq because the OpenAI account had no credits. Groq free tier worked great - fast responses and reliable JSON output.

---

## Responsible AI and Human Review

Every diagnosis contains human_review_required: true. This is enforced in the prompt and verified in code. The AI only ever suggests. A human then marks it:

- Accepted: AI correct, fix can proceed
- Edited: AI partially correct, human corrected
- Rejected: AI wrong, human identified real cause

Out of 7 reviewed cases: 1 Accepted, 3 Edited, 3 Rejected. AI agreement rate: 14.3%. That low number proves the human review step is essential, not optional.

---

## How to Run

1. Add your Groq API key to the .env file: GROQ_API_KEY=your_key_here
2. Run AI diagnosis: python scripts\diagnose_cases.py
3. Run rule checker: python scripts\rule_checker.py
4. Generate dashboard: python scripts\generate_dashboard.py
5. Open dashboard: double-click data\dashboard.html (no server needed)

---

## File Structure

`
scripts/
  diagnose_cases.py      - Main AI diagnosis script (Groq integration)
  rule_checker.py        - Deterministic rule-based pre-check
  generate_dashboard.py  - Builds the animated HTML dashboard

prompts/
  diagnose_prompt.md     - AI instruction template

data/
  cases.csv                   - 30 troubleshooting cases
  ai_diagnosis_results.json   - All 30 AI diagnoses
  rule_checker_results.json   - Deterministic findings
  human_review_log.md         - Our review notes (7 cases)
  reviews.csv                 - Structured Accepted/Edited/Rejected log
  dashboard.html              - Interactive visual dashboard
`

---

## Tech Stack

- Python 3.11
- Groq API with qwen3.8-27b (free tier)
- CSV and JSON for data storage
- HTML with Chart.js for the dashboard
- Cisco Packet Tracer for the lab scenarios

No Docker. No server. No cloud hosting needed. Everything runs locally.

---

## Team

Built by a 2-person team. We designed all 30 cases from scratch, wrote the rule checker, set up the Groq API integration, manually reviewed 7 diagnoses, and built the full animated dashboard. This is entirely our own work.
