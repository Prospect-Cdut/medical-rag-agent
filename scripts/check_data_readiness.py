#!/usr/bin/env python
"""Quick data readiness check for the 7-day MVP sprint.

Usage:
    python scripts/check_data_readiness.py
"""

from __future__ import annotations

from pathlib import Path


def count_files(path: Path, exts: tuple[str, ...] | None = None) -> int:
    if not path.exists():
        return 0
    files = [p for p in path.iterdir() if p.is_file()]
    if exts is None:
        return len(files)
    return sum(1 for p in files if p.suffix.lower() in exts)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    raw = repo_root / "data" / "raw"

    zh = raw / "guidelines_zh"
    en = raw / "guidelines_en"
    pubmed = raw / "pubmed"
    drugs = raw / "drugs"

    zh_pdf = count_files(zh, (".pdf",))
    en_pdf = count_files(en, (".pdf",))
    pubmed_files = count_files(pubmed)
    drug_jsonl = count_files(drugs, (".jsonl",))

    print("=== Data Readiness (MVP Sprint) ===")
    print(f"guidelines_zh (.pdf): {zh_pdf}")
    print(f"guidelines_en (.pdf): {en_pdf}")
    print(f"pubmed files:         {pubmed_files}")
    print(f"drug jsonl files:     {drug_jsonl}")

    print("\n=== Status ===")
    print("guidelines_zh: PASS" if zh_pdf >= 10 else "guidelines_zh: WARN (target >= 10)")
    print("guidelines_en: PASS" if en_pdf >= 2 else "guidelines_en: WARN (target >= 2)")
    print("pubmed:       OPTIONAL for sprint (recommend >= 20 abstracts later)")
    print("drugs:        PASS" if drug_jsonl >= 1 else "drugs: WARN (run fetch_drug_labels.py first)")

    print("\n=== Next Action ===")
    print("1) If drug jsonl missing, run scripts/fetch_drug_labels.py")
    print("2) Run scripts/ingest_guidelines_to_mcp.ps1 to ingest guidelines")
    print("3) PubMed can be added in phase-2 hardening")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

