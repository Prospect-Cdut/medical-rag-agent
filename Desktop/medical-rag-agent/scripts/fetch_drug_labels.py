#!/usr/bin/env python
"""Fetch filtered drug label data from openFDA by whitelist drug names.

Usage (run from repo root):
    python scripts/fetch_drug_labels.py \
      --drug-list data/raw/drugs/drug_whitelist_example.txt \
      --out data/raw/drugs/openfda_drug_labels.jsonl \
      --per-drug 5
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

OPENFDA_ENDPOINT = "https://api.fda.gov/drug/label.json"


@dataclass
class FetchStats:
    requested_drugs: int = 0
    fetched_records: int = 0
    unique_records: int = 0
    missed_drugs: int = 0
    failed_drugs: int = 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch drug labels from openFDA by drug names.")
    parser.add_argument(
        "--drug-list",
        required=False,
        default="data/raw/drugs/drug_whitelist_example.txt",
        help="Path to a text file, one drug name per line.",
    )
    parser.add_argument(
        "--out",
        default="data/raw/drugs/openfda_drug_labels.jsonl",
        help="Output JSONL path.",
    )
    parser.add_argument(
        "--mapping-csv",
        default="",
        help="Optional CSV mapping file with columns: zh_name,query_name . If set, overrides --drug-list.",
    )
    parser.add_argument(
        "--missed-out",
        default="data/raw/drugs/openfda_missed_drugs.txt",
        help="Output path for missed drug names.",
    )
    parser.add_argument(
        "--per-drug",
        type=int,
        default=5,
        help="Max records to fetch per drug name.",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.25,
        help="Sleep seconds between API calls to reduce throttling risk.",
    )
    parser.add_argument(
        "--api-key-env",
        default="OPENFDA_API_KEY",
        help="Env var name for optional openFDA api key.",
    )
    return parser.parse_args()


def read_drug_names(path: Path) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        name = line.strip()
        if not name or name.startswith("#"):
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        names.append(name)
    return names


def read_mapping(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"zh_name", "query_name"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError("mapping csv must contain columns: zh_name,query_name")

        for raw in reader:
            zh_name = (raw.get("zh_name") or "").strip()
            query_name = (raw.get("query_name") or "").strip()
            if not query_name:
                continue
            key = (zh_name, query_name.lower())
            if key in seen:
                continue
            seen.add(key)
            rows.append({"zh_name": zh_name, "query_name": query_name})

    return rows


def build_search_expr(drug_name: str) -> str:
    escaped = drug_name.replace('"', '\\"')
    return (
        f'(openfda.generic_name:"{escaped}" OR '
        f'openfda.brand_name:"{escaped}" OR '
        f'openfda.substance_name:"{escaped}")'
    )


def pick_first(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        if not value:
            return ""
        first = value[0]
        if isinstance(first, str):
            return first.strip()
        return str(first).strip()
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def join_text_field(value: Any, max_chars: int = 3000) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value[:max_chars].strip()
    if isinstance(value, list):
        parts: list[str] = []
        for item in value:
            if isinstance(item, str):
                parts.append(item.strip())
            else:
                parts.append(str(item).strip())
        return "\n".join([p for p in parts if p])[:max_chars]
    return str(value).strip()[:max_chars]


def normalize_record(drug_query: str, raw: dict[str, Any], drug_zh: str = "") -> dict[str, Any]:
    openfda = raw.get("openfda", {}) if isinstance(raw.get("openfda"), dict) else {}
    return {
        "drug_query": drug_query,
        "drug_name_zh": drug_zh,
        "set_id": pick_first(raw.get("set_id")),
        "id": pick_first(raw.get("id")),
        "effective_time": pick_first(raw.get("effective_time")),
        "brand_name": pick_first(openfda.get("brand_name")),
        "generic_name": pick_first(openfda.get("generic_name")),
        "substance_name": pick_first(openfda.get("substance_name")),
        "dosage_form": pick_first(openfda.get("dosage_form")),
        "route": pick_first(openfda.get("route")),
        "manufacturer_name": pick_first(openfda.get("manufacturer_name")),
        "indications_and_usage": join_text_field(raw.get("indications_and_usage")),
        "contraindications": join_text_field(raw.get("contraindications")),
        "warnings": join_text_field(raw.get("warnings")),
        "warnings_and_cautions": join_text_field(raw.get("warnings_and_cautions")),
        "drug_interactions": join_text_field(raw.get("drug_interactions")),
        "adverse_reactions": join_text_field(raw.get("adverse_reactions")),
        "dosage_and_administration": join_text_field(raw.get("dosage_and_administration")),
        "source": "openFDA",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def fetch_for_drug(
    client: httpx.Client,
    drug_name: str,
    per_drug: int,
    drug_zh: str = "",
    api_key: str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    params: dict[str, Any] = {
        "search": build_search_expr(drug_name),
        "limit": per_drug,
    }
    if api_key:
        params["api_key"] = api_key

    try:
        resp = client.get(OPENFDA_ENDPOINT, params=params, timeout=30.0)
    except Exception as exc:
        return [], f"request_error: {exc}"

    if resp.status_code == 404:
        return [], None
    if resp.status_code != 200:
        return [], f"http_{resp.status_code}: {resp.text[:200]}"

    payload = resp.json()
    results = payload.get("results", [])
    if not isinstance(results, list):
        return [], "invalid_response_format"

    normalized = [
        normalize_record(drug_name, item, drug_zh=drug_zh)
        for item in results
        if isinstance(item, dict)
    ]
    return normalized, None


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def deduplicate(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for row in records:
        key = (row.get("set_id") or row.get("id") or "") + "::" + (row.get("drug_query") or "")
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return unique


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    drug_list = (repo_root / args.drug_list).resolve() if not Path(args.drug_list).is_absolute() else Path(args.drug_list)
    out_file = (repo_root / args.out).resolve() if not Path(args.out).is_absolute() else Path(args.out)
    missed_file = (
        (repo_root / args.missed_out).resolve()
        if not Path(args.missed_out).is_absolute()
        else Path(args.missed_out)
    )

    if not drug_list.exists():
        print(f"[FAIL] Drug list not found: {drug_list}")
        return 1

    mappings: list[dict[str, str]] = []
    if args.mapping_csv:
        mapping_path = (
            (repo_root / args.mapping_csv).resolve()
            if not Path(args.mapping_csv).is_absolute()
            else Path(args.mapping_csv)
        )
        if not mapping_path.exists():
            print(f"[FAIL] Mapping file not found: {mapping_path}")
            return 1
        mappings = read_mapping(mapping_path)
        if not mappings:
            print("[FAIL] Mapping csv is empty.")
            return 1
    else:
        drug_names = read_drug_names(drug_list)
        if not drug_names:
            print("[FAIL] Drug list is empty.")
            return 1
        mappings = [{"zh_name": "", "query_name": n} for n in drug_names]

    api_key = os.getenv(args.api_key_env)
    stats = FetchStats(requested_drugs=len(mappings))
    all_records: list[dict[str, Any]] = []
    missed: list[str] = []

    with httpx.Client() as client:
        for idx, item in enumerate(mappings, start=1):
            drug = item["query_name"]
            zh_name = item["zh_name"]
            rows, err = fetch_for_drug(
                client=client,
                drug_name=drug,
                per_drug=args.per_drug,
                drug_zh=zh_name,
                api_key=api_key,
            )
            if err is not None:
                stats.failed_drugs += 1
                print(f"[WARN] ({idx}/{len(mappings)}) {drug}: {err}")
            elif not rows:
                stats.missed_drugs += 1
                missed.append(f"{zh_name}\t{drug}".strip())
                print(f"[MISS] ({idx}/{len(mappings)}) {drug}")
            else:
                all_records.extend(rows)
                stats.fetched_records += len(rows)
                label = f"{zh_name}({drug})" if zh_name else drug
                print(f"[OK] ({idx}/{len(mappings)}) {label}: {len(rows)} records")

            time.sleep(args.sleep)

    unique_records = deduplicate(all_records)
    stats.unique_records = len(unique_records)

    write_jsonl(out_file, unique_records)
    write_lines(missed_file, missed)

    print("\n=== Summary ===")
    print(f"requested_drugs: {stats.requested_drugs}")
    print(f"fetched_records: {stats.fetched_records}")
    print(f"unique_records : {stats.unique_records}")
    print(f"missed_drugs   : {stats.missed_drugs}")
    print(f"failed_drugs   : {stats.failed_drugs}")
    print(f"output_jsonl   : {out_file}")
    print(f"missed_list    : {missed_file}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
