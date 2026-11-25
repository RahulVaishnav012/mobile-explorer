#!/bin/bash
# runs ON the execution host: owner-only permissions for ME-owned backup material under ~/.me-runs/*/lifecycle/backup (permissions only; no content is read, moved or deleted)
cd ~/.me-runs || exit 1
echo "== before (mode count kind)"; find . -path "*/lifecycle/backup*" \( -type d -o -type f \) -user "$(id -un)" -printf "%m %y\n" | sort | uniq -c
find . -path "*/lifecycle/backup" -type d -user "$(id -un)" -exec chmod 700 {} +
find . -path "*/lifecycle/backup/*" -type d -user "$(id -un)" -exec chmod 700 {} +
find . -path "*/lifecycle/backup/*" -type f -user "$(id -un)" -exec chmod 600 {} +
echo "== after (mode count kind)"; find . -path "*/lifecycle/backup*" \( -type d -o -type f \) -user "$(id -un)" -printf "%m %y\n" | sort | uniq -c
echo "== any backup file or directory not owner-only:"; find . -path "*/lifecycle/backup*" \( -type d -o -type f \) -perm /077 | wc -l
