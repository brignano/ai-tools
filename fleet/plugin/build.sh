#!/usr/bin/env bash
# Build the fleet plugin as one zip to upload at claude.ai (Customize > Plugins),
# which is how every cloud project and thread gets it.
#   fleet/plugin/build.sh [out.zip]     default: dist/fleet-plugin.zip
# The zip holds only what the plugin needs: no workflows, installers or secrets.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
OUT="${1:-dist/fleet-plugin.zip}"
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT" ;; esac

python3 -c 'import json,sys; [json.load(open(f)) for f in sys.argv[1:]]' \
  .claude-plugin/plugin.json hooks/hooks.json
python3 fleet/plugin/test_guard.py
python3 fleet/memory/test_gate.py
python3 fleet/test_repo_settings.py

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/.claude-plugin" "$STAGE/fleet/plugin" "$STAGE/agents" "$STAGE/skills"
cp .claude-plugin/plugin.json .claude-plugin/icon.png "$STAGE/.claude-plugin/"
cp -R hooks commands "$STAGE/"
cp fleet/plugin/session-start.sh fleet/plugin/content-hash.sh fleet/plugin/guard.py \
  fleet/plugin/memory-prompt.py "$STAGE/fleet/plugin/"
# Fleet memory: the loader, and memory/ itself as the offline fallback (the
# start hook reads the live copy when it can).
mkdir -p "$STAGE/fleet/memory"
cp fleet/memory/memlib.py fleet/memory/load.py "$STAGE/fleet/memory/"
cp -R memory "$STAGE/"
cp fleet/README.md fleet/ESSENTIALS.md "$STAGE/fleet/"
cp -R fleet/roles "$STAGE/fleet/"
mkdir -p "$STAGE/fleet/ui-check"
cp fleet/ui-check/*.mjs "$STAGE/fleet/ui-check/"
cp AGENTS.md LICENSE "$STAGE/"
cp agents/*.md "$STAGE/agents/"
for d in skills/*/; do
  [ -f "$d/SKILL.md" ] && cp -RL "${d%/}" "$STAGE/skills/"
done

# Stamp the content hash, so the start hook can tell whether this upload is
# behind main without re-hashing a copy the upload step may have rewritten.
bash fleet/plugin/content-hash.sh . > "$STAGE/fleet/plugin/BUILD"

mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"
(cd "$STAGE" && zip -qr "$OUT" .)
echo "$OUT (content $(cat "$STAGE/fleet/plugin/BUILD"))"
