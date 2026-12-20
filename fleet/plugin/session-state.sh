#!/usr/bin/env bash
# Session-state hook of the fleet plugin (brignano/ai-tools#145).
#
# Tells the homelab's Claude Code sessions dashboard (brignano/homelab#466)
# what a session is doing, so it can say Working, Waiting on you or Stalled.
# Claude Code's own telemetry has the cost and tokens but not whose turn it is.
#
#   session-state.sh working     SessionStart, UserPromptSubmit
#   session-state.sh waiting     Stop: Claude finished its turn
#   session-state.sh needs_you   Notification: a permission prompt or idle nudge
#   session-state.sh ended       SessionEnd
#
# Sends one OTLP/JSON gauge, claude_code.session.state{session.id, state},
# whose value is the event's unix time. Does nothing unless the machine has
# CLAUDE_SESSIONS_URL and CLAUDE_SESSIONS_TOKEN: secrets.env on the Mac and
# the PC, the cloud environment's variables for project threads (pointing at
# the homelab's claude-relay Worker). Anywhere else it is untouched. Never blocks or
# fails the session: curl runs in the background with a 3s cap.
# No prompt text, paths or tool inputs are sent.

[ -n "${CLAUDE_SESSIONS_URL:-}" ] && [ -n "${CLAUDE_SESSIONS_TOKEN:-}" ] || exit 0
command -v curl >/dev/null 2>&1 || exit 0

state="${1:-}"
case "$state" in working|waiting|needs_you|ended) ;; *) exit 0 ;; esac

# The hook's input is JSON on stdin; session_id is a UUID, so a plain match
# is enough and no jq or python is needed (Git Bash on Windows has neither).
input="$(cat)"
sid="$(printf '%s' "$input" | tr -d '\n' | sed -n 's/.*"session_id"[[:space:]]*:[[:space:]]*"\([A-Za-z0-9_-]*\)".*/\1/p')"
[ -n "$sid" ] || exit 0

device="${CLAUDE_SESSIONS_DEVICE:-$(hostname 2>/dev/null | cut -d. -f1)}"
device="$(printf '%s' "$device" | tr -cd 'A-Za-z0-9_.-')"
now="$(date +%s)"
# Cloud sessions: the claude.ai session id, so the dashboard can link to it.
ccr="$(printf '%s' "${CLAUDE_CODE_REMOTE_SESSION_ID:-}" | tr -cd 'A-Za-z0-9_-')"
extra=""
[ -n "$ccr" ] && extra=',{"key":"ccr.session.id","value":{"stringValue":"'"$ccr"'"}}'

body='{"resourceMetrics":[{"resource":{"attributes":[{"key":"service.name","value":{"stringValue":"claude-code"}},{"key":"device","value":{"stringValue":"'"$device"'"}}]},"scopeMetrics":[{"scope":{"name":"fleet.session-state"},"metrics":[{"name":"claude_code.session.state","gauge":{"dataPoints":[{"asDouble":'"$now"',"timeUnixNano":"'"$now"'000000000","attributes":[{"key":"session.id","value":{"stringValue":"'"$sid"'"}},{"key":"state","value":{"stringValue":"'"$state"'"}}'"$extra"']}]}}]}]}]}'

( curl -s -o /dev/null --max-time 3 -X POST \
    -H "Authorization: Bearer $CLAUDE_SESSIONS_TOKEN" \
    -H 'Content-Type: application/json' \
    --data "$body" "${CLAUDE_SESSIONS_URL%/}/v1/metrics" >/dev/null 2>&1 & ) >/dev/null 2>&1
exit 0
