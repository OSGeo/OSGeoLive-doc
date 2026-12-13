#!/usr/bin/env python3
# Copyright (c) 2026 OSGeoLive Developers
"""Fix projects_info.csv for disabled/retired projects whose docs do not exist.

For rows where document? is N, this sets Overview?/Quickstart? to N when the
corresponding doc file is missing but CSV says Y.

Usage:
  python3 scripts/check_consistency_projects_info.py | python3 scripts/fix_disabled_projects_info.py [--dry-run] [projects_info.csv]

The script reads DISABLED-MISMATCH/RETIRED-MISMATCH rows from piped input and updates only those slugs.
By default the CSV file is updated in place.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
OVERVIEW_DIR = ROOT / "doc" / "overview"
QUICKSTART_DIR = ROOT / "doc" / "quickstart"


def set_field(field: str, value: str) -> str:
    stripped = field.strip()
    if stripped == "":
        return field
    leading = field[: len(field) - len(field.lstrip())]
    trailing = field[len(field.rstrip()) :]
    return f"{leading}{value}{trailing}"


def slugs_from_stdin() -> set[str]:
    data = sys.stdin.read()
    if not data.strip():
        raise SystemExit(
            "Expected piped input.\n"
            "Usage:\n"
            "  python3 scripts/check_consistency_projects_info.py | "
            "python3 scripts/fix_disabled_projects_info.py [--dry-run] [projects_info.csv]"
        )

    slugs: set[str] = set()
    for line in data.splitlines():
        line = line.strip()
        if not line or line.startswith("-") or line.lower().startswith("status"):
            continue
        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 3 and parts[0] in {"DISABLED-MISMATCH", "RETIRED-MISMATCH"}:
                slugs.add(parts[2])
        else:
            # Allow plain slug lines as input.
            slugs.add(line.split()[0])

    return slugs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Show changes without writing")
    parser.add_argument("csv", nargs="?", default=str(ROOT / "projects_info.csv"))
    args = parser.parse_args()

    selected = slugs_from_stdin()
    if not selected:
        print("No DISABLED-MISMATCH/RETIRED-MISMATCH entries found in piped input.")
        return 0

    csv_path = Path(args.csv)
    lines = csv_path.read_text(encoding="utf-8").splitlines(keepends=True)
    changed = 0

    for i, raw in enumerate(lines):
        line = raw.rstrip("\n")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        parts = line.split("|")
        if len(parts) < 6:
            continue

        doc_flag = parts[0].strip().upper()
        slug = parts[1].strip()
        if not slug or slug.lower() == "slug" or set(slug) <= {"#"}:
            continue
        if slug not in selected:
            continue
        if doc_flag != "N":
            continue

        quickstart_csv = parts[3].strip().upper()
        overview_csv = parts[4].strip().upper()
        overview_file = OVERVIEW_DIR / f"{slug}_overview.rst"
        quickstart_file = QUICKSTART_DIR / f"{slug}_quickstart.rst"

        new_parts = list(parts)
        reasons = []

        if overview_csv == "Y" and not overview_file.exists():
            new_parts[4] = set_field(new_parts[4], "N")
            reasons.append("overview Y->N (file missing)")

        if quickstart_csv == "Y" and not quickstart_file.exists():
            new_parts[3] = set_field(new_parts[3], "N")
            reasons.append("quickstart Y->N (file missing)")

        if reasons:
            changed += 1
            new_line = "|".join(new_parts)
            print(f"{slug}: {', '.join(reasons)}")
            lines[i] = new_line + ("\n" if raw.endswith("\n") else "")

    if changed == 0:
        print("No disabled/retired mismatches to fix.")
        return 0

    if args.dry_run:
        print(f"Dry run: {changed} line(s) would be updated.")
    else:
        csv_path.write_text("".join(lines), encoding="utf-8")
        print(f"Updated {csv_path}: {changed} line(s) changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
