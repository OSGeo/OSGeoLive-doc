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
- `DISABLED`: disabled project (`document? = N`, not marked retired) with no docs/files mismatch.
- `DISABLED-MISMATCH` / `DISABLED-HAS-DOCS`: same as above, but docs/files mismatch or leftover docs exist.
- `RETIRED`: retired project (`document? = N`, with `retired`/last-version marker) with no docs/files mismatch.
- `RETIRED-MISMATCH` / `RETIRED-HAS-DOCS`: retired project with missing expected docs or leftover docs present.

The script exits with code `1` when an enabled project has a mismatch.

## `fix_disabled_projects_info.py`

Fixes `DISABLED-MISMATCH` / `RETIRED-MISMATCH` rows in `projects_info.csv` when the CSV says `Y` but the corresponding doc file is missing.

- missing `doc/overview/<slug>_overview.rst` → sets `Overview?` to `N`
- missing `doc/quickstart/<slug>_quickstart.rst` → sets `Quickstart?` to `N`

This script is intended to be used with piped input from the consistency check:

```bash
# preview
python3 scripts/check_consistency_projects_info.py | python3 scripts/fix_disabled_projects_info.py --dry-run

# apply
python3 scripts/check_consistency_projects_info.py | python3 scripts/fix_disabled_projects_info.py
```

It reads `DISABLED-MISMATCH` / `RETIRED-MISMATCH` rows from the piped input and updates only those slugs.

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

## `retire_project.py`

Marks a project as retired in `projects_info.csv` only.

- requires exactly one project slug
- aborts if the slug is not found or if `document?` is already `N`
- sets `document?` to `N`, version to `retired`, and `last` to the OSGeoLive major version from `CMakeLists.txt`
- moves the row to the end of `projects_info.csv` (retired section)

Usage (from the repository root):

```bash
python3 scripts/retire_project.py <project-slug>
```

## `get_images_size.sh`

Prints image sizes in CSV format (`Width, Height, File`) using ImageMagick `identify`.

Usage (from the repository root):

```bash
bash scripts/get_images_size.sh doc/images/projects/qgis/logo_qgis.png
bash scripts/get_images_size.sh doc/images/projects/*/logo*
```

## `create_labels.py`

Creates missing GitHub labels named after non-retired project slugs in `projects_info.csv`.

- target repository is `<owner>/OSGeoLive-doc`
- shows the missing labels for the selected owner
- can create one selected label or all missing labels
- dry-run is ON by default

Usage (from the repository root):

```bash
python3 scripts/create_labels.py
```

Menu options:

- `o` sets the owner
- `s` selects one missing label, or `all`
- `t` toggles dry-run
- `c` creates the selected label(s)
- `q` quits

Turn dry-run OFF with `t` before using `c` to actually create labels.
