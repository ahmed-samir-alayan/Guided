#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# Stored under another name, so that no host loads a fixture as a real skill.
find . -name SKILL.fixture.md | while read -r page; do mv "$page" "$(dirname "$page")/SKILL.md"; done
