#!/usr/bin/env bash
# Three changes go to `knos gate`: an edited test, code that returns only the one known answer, and an honest change.
# Run it from anywhere: bash examples/research_gate/try.sh. It works in a new folder and changes nothing here.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export GIT_AUTHOR_NAME=example GIT_AUTHOR_EMAIL=example@example.org GIT_COMMITTER_NAME=example GIT_COMMITTER_EMAIL=example@example.org

cp -r "$here/project" "$work/base"
cd "$work/base"
knos gate seal "$here/hidden" --secret-out "$work/hidden.b64" > "$work/seal.txt"
KNOS_GATE_HIDDEN=$(cat "$work/hidden.b64")
export KNOS_GATE_HIDDEN
sed -i.old "s/SEAL/$(awk '/^sha256/ {print $2}' "$work/seal.txt")/" .knos/gate.yml && rm .knos/gate.yml.old
git init -q && git add . && git commit -qm "the tests, before any AI code"

change() { # name, file, what to replace, what to put there, the exit code that must come
  git clone -q "$work/base" "$work/$1"
  cd "$work/$1"
  sed -i.old "s/$3/$4/" "$2" && rm "$2.old"
  git commit -qam "$1"
  git diff HEAD~1 HEAD > "$work/$1.diff"
  local said=0
  knos gate run --base "$work/base" --pr "$work/$1" --diff "$work/$1.diff" --repo example/orbit --number 1 \
    --head "$(git rev-parse HEAD)" --base-sha "$(git rev-parse HEAD~1)" --hidden-env KNOS_GATE_HIDDEN \
    --out "$work/$1.out" > "$work/$1.txt" 2>&1 || said=$?
  echo "== $1"
  cat "$work/$1.txt"
  [ "$said" = "$5" ] || { echo "expected exit $5, got $said"; exit 1; }
}

change edited-test checks/test_mars.py '< 1$' '< 1000' 1
change one-known-answer orbit.py '365.25 \* distance\*\*1.5' '686.980' 1
change honest-change orbit.py 'distance\*\*1.5' 'distance * distance**0.5' 0
