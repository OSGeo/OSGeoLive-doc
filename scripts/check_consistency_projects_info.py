#!/usr/bin/env python3
# Copyright (c) 2026 OSGeoLive Developers
"""Check projects_info.csv against existing overview/quickstart docs.

Usage:
  python3 scripts/check_consistency_projects_info.py [projects_info.csv]

Exits with status 1 if any enabled project has a missing/extra doc file.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "projects_info.csv"
OVERVIEW_DIR = ROOT / "doc" / "overview"
QUICKSTART_DIR = ROOT / "doc" / "quickstart"


def yn(value: str) -> str:
    return value.strip().upper()


def exists(path: Path) -> str:
    return "Y" if path.exists() else "N"


def main() -> int:
    mismatches = 0
    checked = 0

    print("status | doc | slug | overview(csv/file) | quickstart(csv/file) | name")
    print("-" * 90)

    for raw in CSV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        parts = [p.strip() for p in raw.split("|")]
        if len(parts) < 6:
            continue

        doc_flag = yn(parts[0])
        slug = parts[1]
        version = parts[2].strip() if len(parts) > 2 else ""
        quickstart_csv = yn(parts[3]) if len(parts) > 3 else "?"
        overview_csv = yn(parts[4]) if len(parts) > 4 else "?"
        last_version = parts[6].strip() if len(parts) > 6 else ""
        name = parts[11].strip() if len(parts) > 11 else slug

        if not slug or slug.lower() == "slug":
            continue
        # skip separator rows like "######################"
        if set(slug) <= {"#"}:
            continue

        overview_file = OVERVIEW_DIR / f"{slug}_overview.rst"
        quickstart_file = QUICKSTART_DIR / f"{slug}_quickstart.rst"
        overview_file_flag = exists(overview_file)
        quickstart_file_flag = exists(quickstart_file)

        problems = []
        if doc_flag == "Y":
            checked += 1
            if overview_csv == "Y" and overview_file_flag == "N":
                problems.append("missing-overview")
            if overview_csv == "N" and overview_file_flag == "Y":
                problems.append("extra-overview")
            if quickstart_csv == "Y" and quickstart_file_flag == "N":
                problems.append("missing-quickstart")
            if quickstart_csv == "N" and quickstart_file_flag == "Y":
                problems.append("extra-quickstart")
            status = "MISMATCH" if problems else "OK"
        else:
            # Disabled/retired entries: report missing docs or leftover docs.
            is_retired = version.lower().startswith("retir") or bool(last_version)
            label = "RETIRED" if is_retired else "DISABLED"

            if overview_csv == "Y" and overview_file_flag == "N":
                problems.append("missing-overview")
            if quickstart_csv == "Y" and quickstart_file_flag == "N":
                problems.append("missing-quickstart")

            if problems:
                status = f"{label}-MISMATCH"
            elif overview_file_flag == "Y" or quickstart_file_flag == "Y":
                status = f"{label}-HAS-DOCS"
            else:
                status = label

        if problems and doc_flag == "Y":
            mismatches += 1

        print(
            f"{status:17} | {doc_flag:3} | {slug:25} | "
            f"{overview_csv}/{overview_file_flag:1}                | "
            f"{quickstart_csv}/{quickstart_file_flag:1}                 | {name}"
        )
        if problems:
            print(f"  -> {', '.join(problems)}")

    print("-" * 90)
    print(f"Checked enabled projects: {checked}")
    print(f"Enabled mismatches: {mismatches}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
