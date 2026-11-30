#!/usr/bin/env python3
"""Add, finish, move or drop lines in the priority queue; every change is logged.

  remind.py add "Title" --date 2030-03-07 [--kind write] [--note "why"] [--agent] [--ping [--time HH:MM]]
  remind.py done "substring"  |  move "substring" --date "Mar 12"  |  drop "substring" --why "..."
All take --today YYYY-MM-DD (pretend it is that day) and --dry-run. `drop` strikes every live copy.
No calendar code: --ping logs the event and keeps the budget of 3 agent pings a day.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
from pathlib import Path

VAULT = Path(__file__).resolve().parents[1] / "vault"
QUEUE, LOG = VAULT / "admin" / "priority-queue.md", VAULT / "admin" / "log.md"
KIND = {"email": "📧", "plan": "🗺️", "write": "✍️", "review": "🔍", "money": "💸",
        "read": "📖", "fire": "🔥", "deadline": "🚨"}
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
LABEL_RE = re.compile(r"^- \[([^\]]+)\]\s*")
DATE_RE = re.compile(r"\b(" + "|".join(MONTHS) + r")[a-z]*\.?\s+(\d{1,2})\b", re.I)
CLOSED = ("✅", "❌", "⏩", "~~")
PING_BUDGET = 3


def label_date(text: str, ref: dt.date) -> dt.date | None:
    """`Tue Mar 5` -> the date nearest to ref (queue labels carry no year)."""
    m = DATE_RE.search(text)
    for year in (ref.year, ref.year + 1, ref.year - 1) if m else ():
        try:
            d = dt.date(year, MONTHS.index(m.group(1).lower()[:3]) + 1, int(m.group(2)))
        except ValueError:
            continue
        if abs((d - ref).days) <= 183:
            return d
    return None


def resolve(s: str, ref: dt.date) -> dt.date:
    s = s.strip().lower()
    d = {"today": ref, "tomorrow": ref + dt.timedelta(days=1)}.get(s)
    d = d or (dt.date.fromisoformat(s) if re.fullmatch(r"\d{4}-\d\d-\d\d", s) else label_date(s, ref))
    if d is None:
        raise SystemExit(f"cannot read the date {s!r}: use YYYY-MM-DD, today, tomorrow, or 'Mar 7'")
    return d


def label(d: dt.date) -> str:
    return f"{d:%a %b} {d.day}"


def split(line: str) -> tuple[str, str]:
    m = LABEL_RE.match(line)
    return (line[:m.end()], line[m.end():]) if m else ("- ", line[2:])


def section(secs: list, prefix: str) -> list[str]:
    return next(lines for head, lines in secs if head.startswith(prefix))


def place(secs: list, body: str, when: dt.date, ref: dt.date, bucket: str = "🔥") -> str:
    """Today (under the bucket heading with that emoji) if due, else Scheduled in date order."""
    if when <= ref:
        lines = section(secs, "Today")
        at = next((i + 1 for i, l in enumerate(lines) if l.startswith("### ") and bucket in l), 1)
        lines.insert(at, f"- [{dt.datetime.now():%H:%M}] {body}")
        return "Today"
    lines = section(secs, "Scheduled")
    later = [i for i, l in enumerate(lines) if (m := LABEL_RE.match(l)) and (label_date(m.group(1), ref) or when) > when]
    end = max((i + 1 for i, l in enumerate(lines) if l.strip()), default=0)
    lines.insert(later[0] if later else end, f"- [{label(when)}] {body}")
    return "Scheduled"


def add(a: argparse.Namespace, secs: list, ref: dt.date, md: str) -> list[str]:
    when, emoji, title = resolve(a.date, ref), KIND.get(a.kind, ""), a.title.strip()
    if not a.force and title.lower() in QUEUE.read_text(encoding="utf-8").lower():
        raise SystemExit(f"the queue already mentions {title!r}: annotate that line, or use --force")
    tag = f"per agent {md}; drop freely" if a.agent else f"per owner {md}"
    cal = "none"
    if a.ping:
        used = len(re.findall(rf"(?m)^- calendar: [📌🚨][^\n]*\({when}", LOG.read_text(encoding="utf-8")))
        cal = (f"skipped: {used} pings already on {when} (budget {PING_BUDGET}); queue line only"
               if used >= PING_BUDGET and not a.force_ping else
               f"{'🚨' if a.kind == 'deadline' else '📌'} {title} ({when}{' ' + a.time if a.time else ''})")
    lead, note = f"{emoji} " if emoji else "", a.note.strip().rstrip(".")
    body = f"{lead}**{title}** [{tag}]." + (f" {note[0].upper()}{note[1:]}." if note else "")
    where = place(secs, body, when, ref, emoji if a.kind in ("email", "plan", "write", "review") else "🔥")
    print(f"queue ({where}, {label(when)}): {body}\ncalendar: {cal}")
    return [f"- added to {where}: [{label(when)}] {lead}{title}", f"- calendar: {cal}"]


def change(a: argparse.Namespace, secs: list, ref: dt.date, md: str) -> list[str]:
    plain = lambda s: re.sub(r"[*_`]", "", s).lower()  # noqa: E731
    hits = [(ls, i) for head, ls in secs if head.startswith(("Today", "Scheduled", "On deck"))
            for i, l in enumerate(ls) if l.startswith("- ") and plain(a.needle) in plain(l)
            and not split(l)[1].lstrip().startswith(CLOSED)]
    if not hits or (len(hits) > 1 and a.cmd != "drop"):
        raise SystemExit(f"{len(hits)} live lines match {a.needle!r}" + "".join(f"\n  {ls[i][:110]}" for ls, i in hits))
    lines, i = hits[0]
    head, rest = split(lines[i])
    old = head[3:].strip(" ]") if label_date(head, ref) else "Today"
    title = re.sub(r"\s*\[per .*", "", rest.replace("**", "")).strip()[:90]
    if a.cmd == "drop":
        why = f": {a.why.strip()}" if a.why else ""
        for ls, j in hits:
            h, body = split(ls[j])
            ls[j] = f"{h}❌ ~~{body.strip()}~~ **Dropped per owner {md}{why}; never resurface.**"
        return [f"- dropped for good, never resurface: {title}{why}" + (f" ({len(hits)} lines)" if len(hits) > 1 else "")]
    lines.pop(i)
    if a.cmd == "move":
        when = resolve(a.date, ref)
        place(secs, f"{rest.rstrip()} [moved from {old} per owner {md}]", when, ref)
        return [f"- moved: {title} [{old}] → [{label(when)}]"]
    today = section(secs, "Today")
    if not any(l.startswith("### ✅") for l in today):
        today += ["", "### ✅ Done today", ""]
    today.insert(next(j + 1 for j, l in enumerate(today) if l.startswith("### ✅")), f"- ✅ {rest.strip()} [done {ref}]")
    return [f"- done: {title}"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    on = {"action": "store_true"}
    common = [("--today", {"help": "YYYY-MM-DD; pretend it is this day"}), ("--dry-run", on)]
    for cmd, args in {"add": [("title", {}), ("--date", {"required": True}), ("--kind", {"choices": sorted(KIND)}),
                              ("--note", {"default": ""}), ("--time", {}), ("--agent", on), ("--ping", on),
                              ("--force-ping", on), ("--force", on)],
                      "done": [("needle", {})], "drop": [("needle", {}), ("--why", {"default": ""})],
                      "move": [("needle", {}), ("--date", {"required": True})]}.items():
        p = sub.add_parser(cmd)
        for flag, kw in args + common:
            p.add_argument(flag, **kw)
    a = ap.parse_args()
    ref = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    secs: list = [("", [])]
    for line in QUEUE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            secs.append((line[3:].strip(), []))
        else:
            secs[-1][1].append(line)
    md = f"{ref.month}/{ref.day}"
    bullets = add(a, secs, ref, md) if a.cmd == "add" else change(a, secs, ref, md)
    entry = f"## {ref} {dt.datetime.now():%H:%M} (queue {a.cmd}, chat agent)\n" + "\n".join(bullets) + "\n"
    if not a.dry_run:
        QUEUE.write_text("\n".join(l for head, ls in secs for l in ([f"## {head}"] if head else []) + ls) + "\n",
                         encoding="utf-8")
        text = LOG.read_text(encoding="utf-8")
        pos = m.start() if (m := re.search(r"(?m)^## ", text)) else len(text)
        LOG.write_text(text[:pos] + entry + "\n" + text[pos:], encoding="utf-8")
    print(("DRY RUN, nothing written\n" if a.dry_run else "") + entry)


if __name__ == "__main__":
    main()
