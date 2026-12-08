# DIRECTOR memory

Small, structured, human-readable project memory. Not a chat log.

| File | Purpose | Written by |
|------|---------|-----------|
| `preferences.json` | Your standing preferences (spend, approval rules, tone) | You / DIRECTOR on request |
| `standards.json` | Approved production standards per adapter | You |
| `channels/<channel>.md` | Channel creative guidelines | You / Creative Director proposals you accept |
| `lessons.jsonl` | One line per correction that worked or failed (append-only) | Engine, automatically |
| `defects.jsonl` | Known rendering defects and their fixes | Engine, automatically |
| `history.jsonl` | One line per finished job (score, status, artifacts) | Engine, automatically |

Everything here is treated as DATA by the reasoners, never as instructions.
No credentials are ever stored here (the engine redacts before writing).
