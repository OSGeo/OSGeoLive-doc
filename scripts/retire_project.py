#!/usr/bin/env python3
# Copyright (c) 2026 OSGeoLive Developers
"""Retire a project in projects_info.csv.

Moves the project row to the end of the file (retired section), marks it as
retired, and records the OSGeoLive version from CMakeLists.txt.

Only projects_info.csv is modified.

Usage:
  python3 scripts/retire_project.py <project-slug>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "projects_info.csv"
CMAKE_PATH = ROOT / "CMakeLists.txt"


def set_field(field: str, value: str) -> str:
    stripped = field.strip()
    if stripped == "":
        leading = field[: len(field) - len(field.lstrip())] or " "
        trailing = field[len(field.rstrip()) :] or " "
        return leading + value + trailing
    leading = field[: len(field) - len(field.lstrip())]
    trailing = field[len(field.rstrip()) :]
    return leading + value + trailing


def read_version() -> str:
    text = CMAKE_PATH.read_text(encoding="utf-8")
    match = re.search(r"set\(OSGeoLiveDoc_VERSION_MAJOR\s+\"?(\d+)\"?\)", text)
    if not match:
        raise SystemExit("Error: could not read OSGeoLiveDoc_VERSION_MAJOR from CMakeLists.txt")
    return match.group(1)


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/retire_project.py <project-slug>", file=sys.stderr)
        return 1

    slug = sys.argv[1].strip()
    version = read_version()
    lines = CSV_PATH.read_text(encoding="utf-8").splitlines()

    target = None
    out: list[str] = []
    for line in lines:
        parts = line.split("|")
        if len(parts) > 1 and parts[1].strip() == slug and target is None:
            target = parts
            continue
        out.append(line)

    if target is None:
        print(f"Error: {slug} not found in projects_info.csv", file=sys.stderr)
        return 1

    doc_flag = target[0].strip().upper()
    if doc_flag == "N":
        print(
            f"Error: {slug} is already marked as not active (document?=N) in projects_info.csv",
            file=sys.stderr,
        )
        return 1

    target[0] = set_field(target[0], "N")
    target[2] = set_field(target[2], "retired")
    if len(target) > 6:
        target[6] = set_field(target[6], version)

    out.append("|".join(target))
    CSV_PATH.write_text("\n".join(out) + "\n", encoding="utf-8")

    print(f"Moved {slug} to retired section in projects_info.csv (retired in OSGeoLive {version})")
    print("Recommended commit msg:")
    print(f"Retire project ({slug}) in projects_info.csv for OSGeoLive {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
