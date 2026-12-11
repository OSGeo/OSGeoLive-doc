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
- `DISABLED`: disabled project (`document? = N`) with no reported mismatch.
- `DISABLED-MISMATCH`: disabled project where CSV says `Y` but the doc file is missing.

The script exits with code `1` when an enabled project has a mismatch.

