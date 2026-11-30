#!/usr/bin/env python3
"""What's on my plate, from the queue, in well under a second. Read only.

The week's ranking, today (plus anything due from Scheduled), tomorrow, the rest of the week, the
weekend, next week, deadlines in 14 days (key_dates in any vault file, 🚨 queue lines), On deck,
the Inbox, and the 🧠 note. --today 2030-03-04 pretends it is that day (try it on the example queue).
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
from pathlib import Path

VAULT = Path(__file__).resolve().parents[1] / "vault"
QUEUE = VAULT / "admin" / "priority-queue.md"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
LABEL_RE = re.compile(r"^- \[([^\]]+)\]\s*")
DATE_RE = re.compile(r"\b(" + "|".join(MONTHS) + r")[a-z]*\.?\s+(\d{1,2})\b", re.I)
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
CLOSED = ("✅", "❌", "⏩", "~~")
DONE_STATUSES = ("done", "archived")


def label_date(label: str, ref: dt.date) -> dt.date | None:
    """`Tue Mar 5` -> the date nearest to ref (queue labels carry no year)."""
    m = DATE_RE.search(label)
    for year in (ref.year, ref.year + 1, ref.year - 1) if m else ():
        try:
            d = dt.date(year, MONTHS.index(m.group(1).lower()[:3]) + 1, int(m.group(2)))
        except ValueError:
            continue
        if abs((d - ref).days) <= 183:
            return d
    return None


def sections(text: str) -> list[tuple[str, list[str]]]:
    out: list[tuple[str, list[str]]] = [("", [])]
    for line in text.splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        else:
            out[-1][1].append(line)
    return out


def live(line: str) -> bool:
    m = LABEL_RE.match(line)
    return line.startswith("- ") and not (line[m.end():] if m else line[2:]).lstrip().startswith(CLOSED)


def title(line: str, full: bool = False) -> str:
    m = LABEL_RE.match(line)
    rest = (line[m.end():] if m else line[2:]).strip()
    b = BOLD_RE.search(rest)
    if full or not b:
        return rest if len(rest) <= 300 else rest[:299] + "…"
    return f"{rest[:b.start()].strip()} {b.group(1)}".strip()


def horizon(d: dt.date, ref: dt.date, sat: dt.date) -> str:
    if d <= ref:
        return "today"
    if d == ref + dt.timedelta(days=1):
        return "tomorrow"
    if d in (sat, sat + dt.timedelta(days=1)):
        return "weekend"
    return "week" if d < sat else "next"


def key_dates(ref: dt.date, ahead: int) -> list[tuple[dt.date, str]]:
    out = []
    for path in sorted(p for p in VAULT.rglob("*.md") if "admin" not in p.parts):
        text = path.read_text(encoding="utf-8")
        fm = text.split("\n---", 1)[0] if text.startswith("---") else ""
        if re.search(r"(?m)^status:\s*(" + "|".join(DONE_STATUSES) + r")\b", fm):
            continue
        name = re.search(r'(?m)^title:\s*"?(.*?)"?\s*$', fm)
        for label, iso in re.findall(r"label:\s*(.+)\n\s+date:\s*(\d{4}-\d\d-\d\d)", fm):
            d = dt.date.fromisoformat(iso)
            if 0 <= (d - ref).days <= ahead:
                out.append((d, f"{label.strip()} ({name.group(1) if name else path.stem})"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--today", help="YYYY-MM-DD; pretend it is this day")
    ap.add_argument("--days", type=int, default=9, help="how far ahead to look in Scheduled (default 9)")
    ap.add_argument("--full", action="store_true", help="whole lines instead of titles")
    a = ap.parse_args()
    ref = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    sat = ref + dt.timedelta(days=(5 - ref.weekday()) % 7 or 7)
    fmt = lambda d: f"{d:%a %b} {d.day}"  # noqa: E731
    print(f"# Plate for {fmt(ref)}, {ref.year}")
    out: dict[str, list[str]] = {k: [] for k in ("today", "tomorrow", "week", "weekend", "next")}
    deadlines, stale = key_dates(ref, 14), 0
    extra: dict[str, list[str]] = {}
    for head, lines in sections(QUEUE.read_text(encoding="utf-8")):
        if head.startswith("🥇"):
            print(f"\n## {head}\n" + "\n".join(l for l in lines if re.match(r"^\d+\. ", l)))
        elif head.startswith("Today"):
            if label_date(head, ref) != ref:
                print(f"⚠️ the queue's '{head}' is not today: items below come from Scheduled only")
                continue
            bucket = ""
            for line in lines:
                if line.startswith("### "):
                    bucket = line[4:].strip()
                elif live(line) and "Done" not in bucket:
                    out["today"].append(f"- {title(line, a.full)}")
        elif head.startswith("Scheduled"):
            for line in lines:
                m = LABEL_RE.match(line)
                d = label_date(m.group(1), ref) if m else None
                if not d or not live(line) or (ref - d).days > 7:
                    stale += bool(d and live(line))
                    continue
                if (d - ref).days > a.days:
                    if "🚨" in line and (d - ref).days <= 14:
                        deadlines.append((d, f"{title(line)} (queue)"))
                    continue
                tag = "overdue " if d < ref else ""
                out[horizon(d, ref, sat)].append(f"- [{tag}{m.group(1)}] {title(line, a.full)}")
        elif head.startswith(("On deck", "📥 Inbox")):
            items = [f"- {title(l, a.full)}" for l in lines if live(l)]
            if items:
                extra[head.split("(")[0].strip().upper()] = items
    names = {"today": "TODAY", "tomorrow": "TOMORROW", "week": "LATER THIS WEEK",
             "weekend": f"THE WEEKEND ({fmt(sat)} and {fmt(sat + dt.timedelta(days=1))})", "next": "NEXT WEEK"}
    for key, items in out.items():
        if items:
            print(f"\n## {names[key]}\n" + "\n".join(items))
    if stale:
        print(f"\n({stale} Scheduled lines dated over a week ago were never closed: ask about them once.)")
    if deadlines:
        print("\n## DEADLINES (next 14 days)")
        print("\n".join(f"- {fmt(d)}: {t}" for d, t in sorted(deadlines)))
    for head, items in extra.items():
        print(f"\n## {head}\n" + "\n".join(items))
    mind = VAULT / "admin" / "top-of-mind.md"
    if mind.exists():
        for head, lines in sections(mind.read_text(encoding="utf-8")):
            ideas = [title(l) for l in lines if l.startswith("- ")]
            if head.lower().startswith("ideas & problems") and ideas:
                print(f"\n## 🧠 ON YOUR MIND\n- {ideas[0]}")


if __name__ == "__main__":
    main()
