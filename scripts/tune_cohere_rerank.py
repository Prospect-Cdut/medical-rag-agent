from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.mcp_client import MCPKnowledgeClient


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Tune retrieval settings by comparing citation coverage under different top_k. "
            "Use together with MCP-side Cohere rerank on/off for A/B runs."
        )
    )
    parser.add_argument(
        "--dataset",
        default="data/eval/golden_test_set_v1.json",
        help="Evaluation dataset JSON path",
    )
    parser.add_argument(
        "--top-k-list",
        default="3,5,8,10",
        help="Comma-separated top_k values",
    )
    parser.add_argument(
        "--out",
        default="data/eval/eval_results/cohere_tuning_report.json",
        help="Output JSON report",
    )
    return parser.parse_args()


async def _run_for_topk(cases: list[dict[str, Any]], top_k: int) -> dict[str, Any]:
    client = MCPKnowledgeClient()
    hit = 0
    total_citations = 0
    details: list[dict[str, Any]] = []

    for case in cases:
        refs = await client.query_knowledge_hub(
            query=case["query"],
            top_k=top_k,
            collection="medical_guidelines_zh" if case.get("language", "zh") == "zh" else "medical_guidelines_en",
        )
        citation_count = len(refs)
        total_citations += citation_count
        hit += 1 if citation_count > 0 else 0
        details.append(
            {
                "id": case.get("id"),
                "citation_count": citation_count,
            }
        )

    total = len(cases)
    return {
        "top_k": top_k,
        "cases": total,
        "citation_hit_rate": round(hit / total, 4) if total else 0.0,
        "avg_citation_count": round(total_citations / total, 4) if total else 0.0,
        "details": details,
    }


async def main_async(args: argparse.Namespace) -> int:
    dataset = Path(args.dataset)
    cases = json.loads(dataset.read_text(encoding="utf-8-sig"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("dataset must be a non-empty list")

    top_k_values = [int(x.strip()) for x in args.top_k_list.split(",") if x.strip()]
    results: list[dict[str, Any]] = []
    for top_k in top_k_values:
        results.append(await _run_for_topk(cases, top_k))

    report = {
        "dataset": str(dataset),
        "recommendation": "Pick top_k with highest citation_hit_rate, then compare with MCP-side Cohere rerank ON/OFF using same script output.",
        "results": results,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"report={out_path}")
    print(json.dumps(results, ensure_ascii=False))
    return 0


def main() -> int:
    args = parse_args()
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
