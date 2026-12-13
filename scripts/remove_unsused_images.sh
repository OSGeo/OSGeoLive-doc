#!/usr/bin/env bash
# Copyright (c) 2026 OSGeoLive Developers
#
# Safely find (and optionally remove) unused images under doc/images/projects.
#
# Default is dry-run. Pass --delete to actually run `git rm`.

set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  bash scripts/remove_unsused_images.sh            # dry-run
  bash scripts/remove_unsused_images.sh --delete   # remove unused images

Safety notes:
- Must be run from the repository root.
- Dry-run by default; nothing is deleted unless --delete is given.
- An image is considered "used" if its repo-relative path OR basename appears
  in any tracked text file outside doc/images/.
- Only files under doc/images/projects/ with image extensions are considered.
EOF
}

MODE="dry-run"
if [[ "${1:-}" == "--help" || "${1:-}" == "help" ]]; then
  usage
  exit 0
elif [[ "${1:-}" == "--delete" ]]; then
  MODE="delete"
elif [[ "${1:-}" == "dry-run" || -z "${1:-}" ]]; then
  MODE="dry-run"
else
  echo "Unknown argument: $1" >&2
  usage >&2
  exit 1
fi

TOPLEVELPATH=$(git rev-parse --show-toplevel)
THISPATH=$(pwd)
if [[ "$TOPLEVELPATH" != "$THISPATH" ]]; then
  echo "ERROR: run from the repository root" >&2
  exit 1
fi

python3 - "$MODE" <<'PY'
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

mode = sys.argv[1]
root = Path.cwd()
image_root = Path('doc/images/projects')
image_exts = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.xcf', '.odp'}

def git_lines(args: list[str]) -> list[str]:
    res = subprocess.run(['git', *args], check=True, text=True, capture_output=True)
    return [line for line in res.stdout.splitlines() if line]

images = [
    Path(p) for p in git_lines(['ls-files', str(image_root)])
    if Path(p).suffix.lower() in image_exts
    and Path(p).name != 'CMakeLists.txt'
    and 'unknown' not in Path(p).parts
]

# Search only tracked files outside doc/images as reference sources.
source_files = [
    Path(p) for p in git_lines(['ls-files'])
    if not p.startswith('doc/images/') and Path(p).suffix.lower() not in image_exts
]

corpus_parts: list[str] = []
for src in source_files:
    try:
        corpus_parts.append(src.read_text(encoding='utf-8', errors='ignore'))
    except Exception:
        # Skip unreadable/binary files.
        continue
corpus = '\n'.join(corpus_parts)

def placeholder_used(slug: str, name: str, corpus_text: str) -> bool:
    # CMake macros expand these placeholders into logo/screenshot image paths.
    if name == f"logo_{slug}.png":
        return f"@LOGO_{slug}@" in corpus_text
    if name == f"{slug}_screenshot.png":
        return f"@SCREENSHOT_{slug}@" in corpus_text
    # Other images: conservative fallback - if project is referenced by slug in
    # common doc patterns, keep when basename/path not found? No, too risky.
    return False

unused: list[Path] = []
used = 0
for img in images:
    rel = img.as_posix()
    name = img.name
    # Derive project slug from doc/images/projects/<slug>/...
    parts = img.parts
    slug = parts[3] if len(parts) > 3 else ""

    # Conservative: treat as used if full path or basename is referenced,
    # or if a known CMake placeholder references this image.
    if rel in corpus or name in corpus or (slug and placeholder_used(slug, name, corpus)):
        used += 1
    else:
        unused.append(img)

print(f'Mode: {mode}')
print(f'Candidate images: {len(images)}')
print(f'Used (kept): {used}')
print(f'Unused candidates: {len(unused)}')

for img in unused:
    if mode == 'delete':
        subprocess.run(['git', 'rm', '--', img.as_posix()], check=True)
    else:
        print(f'UNUSED {img.as_posix()}')

if mode == 'delete':
    print('Deleted unused images with git rm.')
else:
    print('Dry-run only. Re-run with --delete to remove these files.')
PY
