---
name: capture
description: File a note, idea, meeting summary or decision into the right vault file. Use when the owner pastes notes or says "capture this", "note that", "we decided" or "met with".
---

# Capture

1. Find the home: `rg -n -i "<keyword>" vault/`. Prefer the project over the theme. If nothing fits, create `vault/projects/<kebab-name>.md` with the header from `README.md`.
2. Add a dated entry in the right section: meetings and notes under Notes, links under Links, undated follow-ups under Todos & Running Items.
3. Keep the owner's words. Clean up lightly, and don't explain their shorthand back to them.
4. Dated follow-ups go to the queue (skill `queue-remind`), not into the note.
5. Notes stay notes. Don't turn them into todos unless the owner asks.
6. Reply in one line: where it went.
