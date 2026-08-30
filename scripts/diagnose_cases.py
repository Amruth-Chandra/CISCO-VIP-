"""Generate evidence-backed AI diagnoses for NetSage AI lab cases.

The script never changes network devices. It only sends saved lab evidence to the
OpenAI API and stores the returned diagnoses for a human reviewer.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
from pathlib import Path
from typing import Any

from rule_checker import check_case


PROJECT_ROOT = Path(__file__).parents[1]
DEFAULT_CASES = PROJECT_ROOT / "data" / "cases.csv"
DEFAULT_RESULTS = PROJECT_ROOT / "data" / "ai_diagnosis_results.json"
DEFAULT_PROMPT = PROJECT_ROOT / "prompts" / "diagnose_prompt.md"
REQUIRED_RESPONSE_FIELDS = {
    "root_cause",
    "confidence",
    "osi_layer",
    "evidence",
    "next_command",
    "fix_steps",
    "human_review_required",
}


def load_project_env() -> None:
    """Load simple KEY=value entries from the project .env file without overrides."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def load_cases(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def build_prompt(template: str, case: dict[str, str], findings: list[dict[str, str]]) -> str:
    case_data = {
        key: case.get(key, "")
        for key in ("case_id", "title", "symptom", "topology", "topology_note", "show_outputs", "severity")
    }
    return template.replace("{case_json}", json.dumps(case_data, indent=2)).replace(
        "{rule_findings_json}", json.dumps(findings, indent=2)
    )


def parse_response(content: str) -> dict[str, Any]:
    """Accept plain JSON or JSON wrapped in an accidental Markdown fence."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
    result = json.loads(cleaned)
    missing = REQUIRED_RESPONSE_FIELDS - set(result)
    if missing:
        raise ValueError(f"AI response is missing fields: {', '.join(sorted(missing))}")
    if result["confidence"] not in {"low", "medium", "high"}:
        raise ValueError("AI response confidence must be low, medium, or high")
    if result["human_review_required"] is not True:
        raise ValueError("AI response must require human review")
    return result


def request_diagnosis(prompt: str, model: str) -> dict[str, Any]:
    groq_key = os.getenv("GROQ_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    if groq_key:
        from openai import OpenAI
        client = OpenAI(
            api_key=groq_key,
            base_url="https://api.groq.com/openai/v1",
        )
    elif openai_key:
        from openai import OpenAI
        client = OpenAI(api_key=openai_key)
    else:
        raise EnvironmentError("Either GROQ_API_KEY or OPENAI_API_KEY is required to run an AI diagnosis.")

    response = client.chat.completions.create(
        model=model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "Return only valid JSON. Human review is mandatory."},
            {"role": "user", "content": prompt},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The AI returned an empty diagnosis.")
    return parse_response(content)


def write_cases(path: Path, cases: list[dict[str, str]]) -> None:
    if not cases:
        return
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(cases[0].keys()))
        writer.writeheader()
        writer.writerows(cases)


def main() -> None:
    load_project_env()
    parser = argparse.ArgumentParser(description="Create human-reviewable AI diagnoses for NetSage cases.")
    parser.add_argument("--case-id", help="Diagnose one case ID. Omit to diagnose every case.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--output", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--model", default=os.getenv("NETSAGE_OPENAI_MODEL", "qwen/qwen3.8-27b"))
    parser.add_argument("--dry-run", action="store_true", help="Preview prompts without calling OpenAI or writing files.")
    parser.add_argument("--write-csv", action="store_true", help="Copy root cause and confidence into cases.csv after diagnosis.")
    args = parser.parse_args()

    cases = load_cases(args.cases)
    selected = [case for case in cases if not args.case_id or case.get("case_id") == args.case_id]
    if not selected:
        raise ValueError(f"No case found with ID {args.case_id!r}.")

    template = args.prompt.read_text(encoding="utf-8")
    results: list[dict[str, Any]] = []
    for case in selected:
        findings = check_case(case)
        prompt = build_prompt(template, case, findings)
        if args.dry_run:
            print(f"\n--- Case {case['case_id']}: {case['title']} ---\n{prompt}")
            continue

        diagnosis = request_diagnosis(prompt, args.model)
        results.append({
            "case_id": case["case_id"],
            "title": case["title"],
            "expected_fault": case["expected_fault"],
            "rule_checker_findings": findings,
            "diagnosis": diagnosis,
            "human_review_status": "Pending",
        })
        if args.write_csv:
            case["ai_diagnosis"] = diagnosis["root_cause"]
            case["ai_confidence"] = diagnosis["confidence"]

    if args.dry_run:
        return

    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if args.write_csv:
        write_cases(args.cases, cases)
    print(f"Saved {len(results)} diagnosis result(s) to {args.output}")


if __name__ == "__main__":
    main()
