#!/usr/bin/env bash
# PreToolUse(Bash) hook: publication requires the owner's explicit approval.
# Blocks upload/publish commands unless DIRECTOR_PUBLISH_APPROVED=1 is set in
# that same command (which Claude may only add after the owner says so).
input=$(cat)
cmd=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("command",""))' 2>/dev/null)
if printf '%s' "$cmd" | grep -qiE 'youtube_upload|youtube\.py|upload-youtube|videos\.insert|youtube/v3/videos|workflows/upload'; then
  if printf '%s' "$cmd" | grep -q 'DIRECTOR_PUBLISH_APPROVED=1'; then exit 0; fi
  echo "Blocked by DIRECTOR: publishing needs the owner's explicit approval in this conversation. Ask them first; if they approve, prefix the command with DIRECTOR_PUBLISH_APPROVED=1." >&2
  exit 2
fi
if printf '%s' "$cmd" | grep -qE 'rm -[a-zA-Z]*r[a-zA-Z]* .*director/(jobs|memory)(/|[[:space:]]|$)'; then
  echo "Blocked by DIRECTOR: deleting production state needs the owner's explicit approval." >&2
  exit 2
fi
exit 0
