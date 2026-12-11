# Scripts

## `check_consistency_projects_info.py`

Checks consistency between `projects_info.csv` and the documentation files on disk.

- `Overview?` (CSV column 5) vs `doc/overview/<slug>_overview.rst`
- `Quickstart?` (CSV column 4) vs `doc/quickstart/<slug>_quickstart.rst`

Usage:

```bash
python3 scripts/check_consistency_projects_info.py
# or
python3 scripts/check_consistency_projects_info.py projects_info.csv
```

Output statuses:

- `OK`: enabled project (`document? = Y`) matches the files.
- `MISMATCH`: enabled project has missing/extra overview/quickstart files.
- `DISABLED`: disabled project (`document? = N`) with no docs/files mismatch.
- `DISABLED-MISMATCH`: disabled project where CSV says `Y` but the doc file is missing.
- `DISABLED-HAS-DOCS`: disabled project that still has overview/quickstart doc files present.

The script exits with code `1` when an enabled project has a mismatch.

## `fix_disabled_projects_info.py`

Fixes `DISABLED-MISMATCH` rows in `projects_info.csv` when the CSV says `Y` but the corresponding doc file is missing.

- missing `doc/overview/<slug>_overview.rst` → sets `Overview?` to `N`
- missing `doc/quickstart/<slug>_quickstart.rst` → sets `Quickstart?` to `N`

This script is intended to be used with piped input from the consistency check:

```bash
# preview
python3 scripts/check_consistency_projects_info.py | python3 scripts/fix_disabled_projects_info.py --dry-run

# apply
python3 scripts/check_consistency_projects_info.py | python3 scripts/fix_disabled_projects_info.py
```

It reads `DISABLED-MISMATCH` rows from the piped input and updates only those slugs.

## `remove-retired-docs.sh`

Removes documentation files for a project that is already marked as retired in `projects_info.csv`.

- requires exactly one project slug
- aborts if the slug is not found or if `document?` is not `N`
- removes matching tracked doc files, updates `licenses.csv`, and updates the project row in `projects_info.csv`
- prints one recommended commit message

Usage (from the repository root):

```bash
bash scripts/remove-retired-docs.sh <project-slug>
```
