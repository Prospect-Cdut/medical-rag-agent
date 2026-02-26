from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect and close badcases")
    parser.add_argument(
        "--badcase",
        default="data/eval/badcase_collection.json",
        help="Badcase collection json file",
    )
    parser.add_argument(
        "--mark-resolved",
        nargs="*",
        default=[],
        help="Badcase IDs to mark resolved",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = Path(args.badcase)
    if not path.exists():
        print("no_badcase_file")
        return 0

    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        print("badcase_file_invalid")
        return 1

    resolved_ids = set(args.mark_resolved)
    for item in data:
        if not isinstance(item, dict):
            continue
        if item.get("id") in resolved_ids:
            item["resolved"] = True

    unresolved = [x for x in data if isinstance(x, dict) and not x.get("resolved")]
    summary: dict[str, Any] = {
        "total": len(data),
        "unresolved": len(unresolved),
        "resolved": len(data) - len(unresolved),
        "top_unresolved_ids": [x.get("id") for x in unresolved[:10]],
    }

    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
