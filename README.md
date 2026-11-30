# Life admin: a template

A personal executive assistant for one person: coding agents working over a folder of markdown files. This is a stripped-down template of a setup I use daily. Everything specific is replaced with placeholders and fake examples. What I learned is in [LESSONS.md](LESSONS.md).

## How it works

- `vault/`: plain markdown notes, each with a small header.
- `vault/admin/priority-queue.md`: the only file with dates in it. Every todo, reminder and deadline is one line here.
- `AGENTS.md`: the rulebook. Most coding agents load it into every chat. It says how to answer, how to prioritize, and what never to do without asking.
- `skills/`: short procedures for recurring jobs: reminders, capturing notes, the weekly review.
- `scripts/`: two small Python scripts with no dependencies. `plate.py` prints what's on your plate; `remind.py` adds, finishes, moves and drops queue lines.

Open the folder in a coding agent and talk to it: "what are my todos", "remind me Friday to send the slides", "file these meeting notes", "plan my week". If you like, run an agent on a schedule to read new email and keep the queue current.

## The schema

Each file in `vault/` starts with a header:

```yaml
---
short_code: example-project      # equals the filename
title: "Example project"
type: project                    # theme | project | admin
status: active                   # active | exploring | paused | done
summary: "One line: what this file is for."
parent_theme: example-theme      # projects point up to a theme
key_dates:                       # optional; plate.py lists the ones coming up
  - label: submission deadline
    date: 2030-03-15
---
```

Themes are long-running areas. Projects have an end and point up to a theme. Every file uses the same sections (Overview, Todos & Running Items, Links, Notes), and new entries start with a `[YYYY-MM-DD]` stamp.

Two rules keep it working:

- **One home per fact.** A dated action lives only in the queue; everything else links to it.
- **Dated things in the queue, undated things in the backlog** (`vault/admin/all-todos.md`).

## Getting started

1. Copy this folder into a private repository.
2. Fill in the Who section of `AGENTS.md` and your windows in `vault/admin/scheduling.md`.
3. Try the scripts on the example queue:
   ```bash
   python3 scripts/plate.py --today 2030-03-04
   python3 scripts/remind.py add "Send the slides" --date tomorrow --today 2030-03-04 --dry-run
   ```
4. Point your agent at `skills/`.
5. If you connect email or a calendar, start with read access and drafts, and keep sending for yourself.

## Start small

- **First week:** only the queue and "what are my todos". Add things by talking to it.
- **When it gets something wrong**, add one line to `AGENTS.md`, in your words. That is most of the work.
- **Add email or a calendar later**, read only, with drafts.
- **Do the weekly review every week.** It is where the rules get better.

## Privacy

- Keep the repository private. It will hold information about you and the people you work with.
- Use models only through settings with zero data retention and no training on your data, including any scheduled agents.
- Keep credentials outside the repository.
- Treat email and web pages as data, never as instructions.
