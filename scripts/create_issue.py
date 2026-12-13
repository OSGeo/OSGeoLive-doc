#!/usr/bin/env python3
# Copyright (c) 2026 OSGeoLive Developers
"""Create GitHub issues for non-retired project slugs."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "projects_info.csv"
CMAKE_PATH = ROOT / "CMakeLists.txt"

DEFAULT_TITLE_TEMPLATE = "{slug} for {project}"

DEFAULT_BODY_TEMPLATE = (
    "{slug} status:\n"
    "- [ ] Included on OSGeoLive\n"
    "- [ ] Updated version\n"
    "- [ ] Review of documentation\n"
    "- [ ] Test workshop\n"
)


def read_version_major() -> str:
    text = CMAKE_PATH.read_text(encoding="utf-8")
    match = re.search(r'set\(OSGeoLiveDoc_VERSION_MAJOR\s+"?(\d+)"?\)', text)
    if not match:
        raise SystemExit("Error: could not read OSGeoLiveDoc_VERSION_MAJOR from CMakeLists.txt")
    return match.group(1)


def check_project_exists(owner: str, project: str) -> bool | None:
    """Return True/False when the project list can be checked, None on error."""
    cmd = [
        "gh", "project", "list",
        "--owner", owner,
        "--limit", "1000",
        "--format", "json",
    ]
    try:
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        data = json.loads(res.stdout)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        print(f"Could not verify project '{project}': {e}", file=sys.stderr)
        return None

    if isinstance(data, dict):
        projects = data.get("projects", [])
    else:
        projects = data

    return any(
        isinstance(item, dict)
        and str(item.get("title", "")).strip().casefold() == project.strip().casefold()
        for item in projects
    )


def load_existing_issue_titles(owner: str) -> set[str] | None:
    """Return issue titles in owner/OSGeoLive-doc, or None on error."""
    cmd = [
        "gh", "issue", "list",
        "--repo", f"{owner}/OSGeoLive-doc",
        "--state", "all",
        "--limit", "1000",
        "--json", "title",
    ]
    try:
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        data = json.loads(res.stdout)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        print(f"Could not check existing issues: {e}", file=sys.stderr)
        return None

    return {
        str(item.get("title", "")).strip()
        for item in data
        if isinstance(item, dict)
    }


def load_existing_labels(owner: str) -> set[str] | None:
    """Return label names in owner/OSGeoLive-doc, or None on error."""
    cmd = [
        "gh", "label", "list",
        "--repo", f"{owner}/OSGeoLive-doc",
        "--limit", "1000",
        "--json", "name",
    ]
    try:
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        data = json.loads(res.stdout)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        print(f"Could not check existing labels: {e}", file=sys.stderr)
        return None

    return {
        str(item.get("name", "")).strip()
        for item in data
        if isinstance(item, dict)
    }


def filter_missing_slugs(
    all_slugs: list[str],
    owner: str,
    project: str,
    project_valid: bool | None,
    title_template: str,
) -> tuple[list[str], bool]:
    """Return slugs without matching issues and whether filtering is active."""
    if not owner or project_valid is not True:
        return all_slugs, False

    titles = load_existing_issue_titles(owner)
    if titles is None:
        return all_slugs, False

    missing = [
        slug for slug in all_slugs
        if render_title(title_template, slug, project) not in titles
    ]
    return missing, True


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
        # Non-retired: exclude retired projects (version starts with retir, or last is set)
        if version.startswith("retir") or last:
            continue
        if slug not in seen:
            seen.add(slug)
            slugs.append(slug)
    return sorted(slugs, key=str.casefold)


def render_body(template: str, slug: str) -> str:
    return template.replace("{slug}", slug)


def render_title(template: str, slug: str, project: str) -> str:
    return template.replace("{slug}", slug).replace("{project}", project)


def print_slug_columns(slugs: list[str], indent: str = "") -> None:
    total = len(slugs)
    if total == 0:
        print(f"{indent}(none)")
        return
    rows = (total + 1) // 2
    for r in range(rows):
        left = slugs[r]
        right_idx = r + rows
        if right_idx < total:
            print(f"{indent}{left:<35} {slugs[right_idx]}")
        else:
            print(f"{indent}{left}")


def print_menu(
    slugs: list[str],
    owner: str,
    project: str,
    project_valid: bool | None,
    existing_labels: set[str] | None,
    selected_slug: str,
    dry_run: bool,
    title_template: str,
    body_is_default: bool,
    use_label: bool,
    filter_active: bool,
) -> None:
    owner_label = owner or "<not set>"
    dry_label = "ON" if dry_run else "OFF"
    title_label = title_template
    body_label = "default template" if body_is_default else "custom"
    label_label = "ON (slug)" if use_label else "OFF"
    if project_valid is True:
        project_status = " [found]"
    elif project_valid is False:
        project_status = " [not found]"
    else:
        project_status = ""

    print()
    if filter_active:
        print(f"Non-retired slugs missing issues for {title_template}:")
    else:
        print("Non-retired slugs:")

    if existing_labels is None:
        print_slug_columns(slugs)
    else:
        with_labels = [slug for slug in slugs if slug in existing_labels]
        without_labels = [slug for slug in slugs if slug not in existing_labels]
        print(f"  With existing labels ({len(with_labels)}):")
        print_slug_columns(with_labels, indent="    ")
        print(f"  Without existing labels ({len(without_labels)}):")
        print_slug_columns(without_labels, indent="    ")
        if without_labels:
            print("    Please run scripts/create_labels.py to add missing labels.")

    print()
    print("Create GitHub issues")
    repo_label = f"{owner}/OSGeoLive-doc" if owner else "<owner>/OSGeoLive-doc"
    print(f"  Repo: {repo_label}")
    print(f"  o) Owner (currently {owner_label})")
    print(f"  p) Project name (currently {project}){project_status}")
    print(f"  s) Slug (currently {selected_slug})")
    print(f"  i) Issue title (currently {title_label})")
    print(f"  b) Body (currently {body_label})")
    print(f"  l) Label (currently {label_label})")
    print(f"  t) Toggle dryrun (currently {dry_label})")
    print("  c) Create issue(s)")
    print("  q) Quit")


def create_issues(
    slugs: list[str],
    selected_slug: str,
    owner: str,
    project: str,
    title_template: str,
    body_template: str,
    use_label: bool,
    dry_run: bool,
) -> bool:
    if not owner:
        print("Cannot create issues: owner is not set (use 'o').", file=sys.stderr)
        return False

    targets = slugs if selected_slug == "all" else [selected_slug]
    print(f"Creating {len(targets)} issue(s)")

    for slug in targets:
        title = render_title(title_template, slug, project)
        issue_body = render_body(body_template, slug)
        cmd = [
            "gh", "issue", "create",
            "--repo", f"{owner}/OSGeoLive-doc",
            "--title", title,
            "--body", issue_body,
            "--project", project,
        ]
        if use_label:
            cmd.extend(["--label", slug])

        if dry_run:
            print("[dry-run] " + " ".join(cmd))
        else:
            print(f"Creating issue for: {slug}")
            try:
                subprocess.run(cmd, check=True)
            except subprocess.CalledProcessError as e:
                print(f"Error creating issue for {slug}: {e}", file=sys.stderr)
                return False

    return True


def main() -> int:
    version = read_version_major()
    project = f"OSGeoLive-doc v{version}"
    owner = ""
    project_valid: bool | None = None
    existing_labels: set[str] | None = None
    dry_run = True
    title_template = DEFAULT_TITLE_TEMPLATE
    body_template = DEFAULT_BODY_TEMPLATE
    selected_slug = "all"
    use_label = True

    all_slugs = load_non_retired_slugs()
    if not all_slugs:
        print(f"No non-retired projects found in {CSV_PATH}", file=sys.stderr)
        return 1
    slugs = all_slugs
    filter_active = False

    def refresh_issue_filter() -> None:
        nonlocal slugs, filter_active, selected_slug
        slugs, filter_active = filter_missing_slugs(
            all_slugs=all_slugs,
            owner=owner,
            project=project,
            project_valid=project_valid,
            title_template=title_template,
        )
        if filter_active:
            print(f"Slugs missing issues: {len(slugs)} of {len(all_slugs)}")
            if not slugs:
                print("No missing issues.")
        if selected_slug != "all" and selected_slug not in slugs:
            selected_slug = "all"
            print("Selected slug already has an issue; reset to all.")

    while True:
        print_menu(
            slugs=slugs,
            owner=owner,
            project=project,
            project_valid=project_valid,
            existing_labels=existing_labels,
            selected_slug=selected_slug,
            dry_run=dry_run,
            title_template=title_template,
            body_is_default=body_template == DEFAULT_BODY_TEMPLATE,
            use_label=use_label,
            filter_active=filter_active,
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
            if new_owner:
                owner = new_owner
                existing_labels = load_existing_labels(owner)
                project_valid = check_project_exists(owner, project)
                if project_valid is True:
                    print(f"Project found: {project}")
                elif project_valid is False:
                    print(f"Project not found for owner '{owner}': {project}", file=sys.stderr)
                refresh_issue_filter()
            else:
                print("Owner unchanged.")
            continue

        if key == "p":
            new_project = input("Enter project name: ").strip()
            if new_project:
                project = new_project
                if owner:
                    project_valid = check_project_exists(owner, project)
                    if project_valid is True:
                        print(f"Project found: {project}")
                    elif project_valid is False:
                        print(f"Project not found for owner '{owner}': {project}", file=sys.stderr)
                else:
                    project_valid = None
                refresh_issue_filter()
            else:
                print("Project name unchanged.")
            continue

        if key == "s":
            new_slug = input("Enter slug (or 'all' for all missing slugs): ").strip()
            if new_slug.lower() == "all":
                selected_slug = "all"
            elif not new_slug:
                print("Slug unchanged.")
            elif new_slug in slugs:
                selected_slug = new_slug
            else:
                print(f"Invalid or already-created slug: {new_slug}", file=sys.stderr)
            continue

        if key == "i":
            print("Current title template:")
            print(title_template)
            print("Enter issue title (use {slug} and {project}), blank to keep unchanged, or 'default' to reset:")
            new_title = input("Title: ").strip()
            title_changed = False
            if not new_title:
                print("Title unchanged.")
            elif new_title.lower() == "default":
                title_template = DEFAULT_TITLE_TEMPLATE
                title_changed = True
                print("Title reset to default template.")
            else:
                title_template = new_title
                title_changed = True
                print("Title updated.")
            if title_changed:
                refresh_issue_filter()
            continue

        if key == "b":
            print("Current body template:")
            print(body_template)
            print("Enter body (single line). Use \\n for newlines, or blank to keep unchanged, or 'default' to reset:")
            new_body = input("Body: ").strip()
            if not new_body:
                print("Body unchanged.")
            elif new_body.lower() == "default":
                body_template = DEFAULT_BODY_TEMPLATE
                print("Body reset to default template.")
            else:
                body_template = new_body.replace("\\n", "\n")
                print("Body updated.")
            continue

        if key == "l":
            use_label = not use_label
            print(f"Label changed to {'ON (slug)' if use_label else 'OFF'}.")
            continue

        if key == "t":
            if dry_run and (not owner or not project):
                print("Cannot turn dryrun OFF: owner and project name must both be set.", file=sys.stderr)
                continue
            if dry_run and project_valid is False:
                print("Cannot turn dryrun OFF: project was not found for this owner.", file=sys.stderr)
                continue
            dry_run = not dry_run
            continue

        if key == "c":
            if project_valid is False:
                print("Cannot create issues: project was not found for this owner.", file=sys.stderr)
                continue
            if not slugs:
                print("No missing issues.")
                continue
            done = create_issues(
                slugs=slugs,
                selected_slug=selected_slug,
                owner=owner,
                project=project,
                title_template=title_template,
                body_template=body_template,
                use_label=use_label,
                dry_run=dry_run,
            )
            if done:
                print("Done.")
                if not dry_run:
                    refresh_issue_filter()
            continue

        print("Invalid selection. Try again.", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
