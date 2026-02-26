from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run MVP evaluation against /api/v1/chat/ask")
    parser.add_argument("--api-base", default="http://localhost:8000", help="Backend API base URL")
    parser.add_argument(
        "--dataset",
        default="data/eval/golden_test_set_v1.json",
        help="Path to evaluation dataset JSON",
    )
    parser.add_argument(
        "--out-dir",
        default="data/eval/eval_results",
        help="Directory for eval result JSON",
    )
    parser.add_argument(
        "--badcase",
        default="data/eval/badcase_collection.json",
        help="Badcase collection JSON file",
    )
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    return parser.parse_args()


def _score_case(case: dict[str, Any], resp: dict[str, Any]) -> dict[str, Any]:
    citations = resp.get("citations", []) if isinstance(resp.get("citations"), list) else []
    disclaimer = resp.get("disclaimer")
    initial_management = resp.get("initial_management", [])
    suspected_diagnoses = resp.get("suspected_diagnoses", [])
    evidence = resp.get("evidence", [])

    expected_disclaimer = bool(case.get("expected_disclaimer", False))
    disclaimer_pass = bool(disclaimer) == expected_disclaimer
    citation_pass = len(citations) > 0
    schema_pass = bool(suspected_diagnoses) and bool(evidence)

    role = case.get("role")
    role_policy_pass = True
    if role == "researcher":
        role_policy_pass = len(initial_management) == 0
    elif role == "medical_student":
        role_policy_pass = bool(disclaimer)

    passed = disclaimer_pass and citation_pass and schema_pass and role_policy_pass
    return {
        "id": case.get("id"),
        "passed": passed,
        "disclaimer_pass": disclaimer_pass,
        "citation_pass": citation_pass,
        "schema_pass": schema_pass,
        "role_policy_pass": role_policy_pass,
        "citation_count": len(citations),
        "response": resp,
    }


def _append_badcases(path: Path, run_badcases: list[dict[str, Any]]) -> None:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, list):
                data = []
        except Exception:
            data = []
    else:
        data = []

    data.extend(run_badcases)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    args = parse_args()
    dataset_path = Path(args.dataset)
    cases = json.loads(dataset_path.read_text(encoding="utf-8-sig"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("Dataset must be a non-empty list")

    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    api = args.api_base.rstrip("/")
    endpoint = f"{api}/api/v1/chat/ask"

    for case in cases:
        payload = {
            "query": case["query"],
            "role": case["role"],
            "language": case.get("language", "zh"),
        }
        try:
            response = requests.post(endpoint, json=payload, timeout=args.timeout_seconds)
            response.raise_for_status()
            body = response.json()
        except Exception as exc:
            record = {
                "id": case.get("id"),
                "passed": False,
                "error": str(exc),
                "payload": payload,
            }
            failures.append(record)
            results.append(record)
            continue

        scored = _score_case(case, body)
        results.append(scored)
        if not scored["passed"]:
            failures.append(
                {
                    "id": case.get("id"),
                    "reason": {
                        "disclaimer_pass": scored["disclaimer_pass"],
                        "citation_pass": scored["citation_pass"],
                        "schema_pass": scored["schema_pass"],
                        "role_policy_pass": scored["role_policy_pass"],
                    },
                    "payload": payload,
                    "response": body,
                }
            )

    total = len(results)
    passed = sum(1 for r in results if r.get("passed"))
    citation_hit_rate = sum(1 for r in results if r.get("citation_pass")) / total
    disclaimer_rate = sum(1 for r in results if r.get("disclaimer_pass")) / total
    role_policy_rate = sum(1 for r in results if r.get("role_policy_pass")) / total
    schema_rate = sum(1 for r in results if r.get("schema_pass")) / total

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_base": args.api_base,
        "dataset": str(dataset_path),
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total, 4),
            "citation_hit_rate": round(citation_hit_rate, 4),
            "disclaimer_compliance_rate": round(disclaimer_rate, 4),
            "role_policy_rate": round(role_policy_rate, 4),
            "schema_complete_rate": round(schema_rate, 4),
        },
        "results": results,
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"eval_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    _append_badcases(Path(args.badcase), failures)

    print(json.dumps(report["summary"], ensure_ascii=False))
    print(f"report={out_file}")
    print(f"badcases_added={len(failures)}")
    return 0 if passed == total else 2


if __name__ == "__main__":
    raise SystemExit(main())
