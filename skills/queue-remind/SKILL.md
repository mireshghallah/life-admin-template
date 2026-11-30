---
name: queue-remind
description: Add, finish, move or drop items in vault/admin/priority-queue.md. Use when the owner says "remind me", "todo", "move X to Thursday", "done with X" or "drop X".
---

# Queue and reminders

1. Search the queue and `vault/admin/log.md` first. If the item is already there, annotate that line instead of adding a copy. If it was dropped, add it back only when the owner asks.
2. Run the script:
   ```bash
   python3 scripts/remind.py add "Title" --date 2030-03-07 --kind write --note "why, who, what was promised"
   python3 scripts/remind.py done "substring"
   python3 scripts/remind.py move "substring" --date "Mar 12"
   python3 scripts/remind.py drop "substring" --why "owner: not needed"
   ```
3. Resolve relative dates and say the weekday ("Thu Mar 7").
4. A calendar reminder (`--ping`) only for a hard deadline, a real appointment, or when the owner names a time or says not to miss it. At most three a day; the script enforces it.
5. Reply in one line: the queue line and its date.
