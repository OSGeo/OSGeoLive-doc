#!/bin/bash
# Copyright (c) 2026 OSGeoLive Developers

set -e

if [ $# -ne 1 ]
then
  echo "Usage from the root of the repository:"
  echo "bash scripts/remove-retired-docs.sh <project-slug>"
  echo "Example:"
  echo "bash scripts/remove-retired-docs.sh mapfish"
  echo "Provide exactly one slug."
  exit 1
fi

PROJECT=$1
echo "$PROJECT"

line=$(grep -F "${PROJECT}" projects_info.csv | head -n 1 || true)
if [ -z "$line" ]; then
  echo "Error: ${PROJECT} not found in projects_info.csv"
  exit 1
fi
doc_flag=$(printf '%s\n' "$line" | awk -F'|' '{gsub(/^[ \t]+|[ \t]+$/, "", $1); print $1}')
if [ "$doc_flag" != "N" ]; then
  echo "Error: ${PROJECT} is not marked as retired (document?=${doc_flag}) in projects_info.csv"
  exit 1
fi

VERSION=$(($(grep 'OSGeoLiveDoc_VERSION_MAJOR' CMakeLists.txt | grep -Eo '[0-9]*') -1))

# Make sure no double spaces
tr -s ' ' < projects_info.csv > temp.txt && mv temp.txt projects_info.csv
# Make sure space between '||'
perl -pi -e 's/\|\|/\| \|/' projects_info.csv

for d in ${PROJECT} ; do
  echo "---------------------"
  echo "--- PROCESSING $d ---"
  echo "---------------------"
  if git ls-files | grep "${d}" ;
  then
    git rm -q $(git ls-files | grep "${d}")
  fi

  # No need of documentation licence of retired project
  perl -ni -e "print unless /${d}_overview/" licenses.csv
  perl -ni -e "print unless /${d}_quickstart/" licenses.csv

done

python3 scripts/check_consistency_projects_info.py | python3 scripts/fix_disabled_projects_info.py
git add licenses.csv projects_info.csv

echo "Recommended commit msg:"
echo "Removed project (${PROJECT}) documentation: docs, update licenses and projects_info.csv"
