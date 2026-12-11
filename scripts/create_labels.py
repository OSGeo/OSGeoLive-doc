#!/usr/bin/env python3
# Copyright (c) 2026 OSGeoLive Developers
"""Create missing GitHub labels for non-retired project slugs."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "projects_info.csv"


def load_non_retired_slugs() -> list[str]:
    slugs: list[str] = []
    seen: set[str] = set()
    for line in CSV_PATH.read_text(encoding="utf-8").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        doc, slug, version = parts[0], parts[1], parts[2].lower()
        if doc.lower() not in ("y", "n"):
            continue
        if not slug or slug.lower() in ("project", "slug"):
            continue
        last = parts[6].strip().lower() if len(parts) > 6 else ""
        if version.startswith("retir") or last:
            continue
        if slug not in seen:
            seen.add(slug)
            slugs.append(slug)
    return sorted(slugs, key=str.casefold)


def load_existing_labels(owner: str) -> set[str] | None:
    repo = f"{owner}/OSGeoLive-doc"
    cmd = ["gh", "label", "list", "--repo", repo, "--limit", "1000", "--json", "name"]
    try:
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        data = json.loads(res.stdout)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        print(f"Could not check existing labels: {e}", file=sys.stderr)
        return None

    if isinstance(data, dict):
        data = data.get("labels", [])

    return {
        str(item.get("name", "")).strip()
        for item in data
        if isinstance(item, dict)
    }


def print_columns(labels: list[str], indent: str = "") -> None:
    total = len(labels)
    if total == 0:
        print(f"{indent}(none)")
        return
    rows = (total + 1) // 2
    for r in range(rows):
        left = labels[r]
        right_idx = r + rows
        if right_idx < total:
            print(f"{indent}{left:<35} {labels[right_idx]}")
        else:
            print(f"{indent}{left}")


def print_menu(
    owner: str,
    dry_run: bool,
    all_labels: list[str],
    existing_labels: set[str] | None,
    missing_labels: list[str],
    selected_label: str,
) -> None:
    owner_label = owner or "<not set>"
    dry_label = "ON" if dry_run else "OFF"
    repo_label = f"{owner}/OSGeoLive-doc" if owner else "<owner>/OSGeoLive-doc"

    print()
    print("Create GitHub labels")
    print(f"  Repo: {repo_label}")
    print(f"  o) Owner (currently {owner_label})")

    if not owner:
        print("Missing labels: set owner first.")
    elif existing_labels is None:
        print("Missing labels: could not load existing labels.")
    else:
        print(f"Missing labels ({len(missing_labels)} of {len(all_labels)}):")
        print_columns(missing_labels, indent="  ")

    print(f"  s) Label (currently {selected_label})")
    print(f"  t) Toggle dryrun (currently {dry_label})")
    print("  c) Create label(s)")
    print("  q) Quit")


def main() -> int:
    owner = ""
    dry_run = True
    all_labels = load_non_retired_slugs()
    existing_labels: set[str] | None = None
    missing_labels: list[str] = []
    selected_label = "all"

    if not all_labels:
        print(f"No non-retired projects found in {CSV_PATH}", file=sys.stderr)
        return 1

    while True:
        print_menu(
            owner=owner,
            dry_run=dry_run,
            all_labels=all_labels,
            existing_labels=existing_labels,
            missing_labels=missing_labels,
            selected_label=selected_label,
        )
        try:
            reply = input("> ").strip()
        except EOFError:
            print()
            return 0

        key = reply.lower()

        if key == "q":
            print("Cancelled.")
            return 0

        if key == "o":
            new_owner = input("Enter owner name: ").strip()
            if not new_owner:
                print("Owner unchanged.")
                continue
            owner = new_owner
            existing_labels = load_existing_labels(owner)
            if existing_labels is None:
                missing_labels = []
                selected_label = "all"
            else:
                missing_labels = [s for s in all_labels if s not in existing_labels]
                if selected_label != "all" and selected_label not in missing_labels:
                    selected_label = "all"
                print(f"Missing labels: {len(missing_labels)} of {len(all_labels)}")
            continue

        if key == "s":
            new_label = input("Enter label (or 'all' for all missing labels): ").strip()
            if new_label.lower() == "all":
                selected_label = "all"
            elif not new_label:
                print("Label unchanged.")
            elif new_label in missing_labels:
                selected_label = new_label
            else:
                print(f"Invalid or already-existing label: {new_label}", file=sys.stderr)
            continue

        if key == "t":
            if dry_run and not owner:
                print("Cannot turn dryrun OFF: owner must be set.", file=sys.stderr)
                continue
            dry_run = not dry_run
            continue

        if key == "c":
            if not owner:
                print("Cannot create labels: owner is not set (use 'o').", file=sys.stderr)
                continue
            if existing_labels is None:
                print("Cannot create labels: existing labels could not be loaded.", file=sys.stderr)
                continue
            if not missing_labels:
                print("No missing labels.")
                continue

            targets = missing_labels if selected_label == "all" else [selected_label]
            repo = f"{owner}/OSGeoLive-doc"
            print(f"Creating {len(targets)} label(s)")
            for slug in targets:
                cmd = ["gh", "label", "create", slug, "--repo", repo]
                if dry_run:
                    print("[dry-run] " + " ".join(cmd))
                else:
                    try:
                        subprocess.run(cmd, check=True)
                    except subprocess.CalledProcessError as e:
                        print(f"Error creating label {slug}: {e}", file=sys.stderr)
                        continue
                    print(f"Created label: {slug}")
                    existing_labels.add(slug)

            if dry_run:
                print("Dry-run is ON: no labels were created. Press 't' to turn dry-run OFF.")
            elif existing_labels is not None:
                missing_labels = [s for s in all_labels if s not in existing_labels]
                if selected_label != "all" and selected_label not in missing_labels:
                    selected_label = "all"
            continue

        print("Invalid selection. Try again.", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
