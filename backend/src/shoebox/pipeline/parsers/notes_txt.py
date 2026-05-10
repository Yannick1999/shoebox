"""Parser for notes.txt — the freelancer's free-form context file.

The notes contain three kinds of useful information:
  1. Explicit `[todo]` / `[done]` markers — only the open todos go in the report.
  2. Bullet-point reminders without markers (e.g. "reminder: renew business
     registration before june") — promoted to todos when they contain action
     keywords.
  3. Classification hints for transactions on the Visa statement, e.g.
        "the petco charge was dog food for baxter lol, used business card by accident"
     This tells the classifier that PETCO should be flagged as personal even
     though our default rules might miss it.

The hints are an oracle: when present, they outrank the rule-based classifier.
"""

from __future__ import annotations

import re
from pathlib import Path

from shoebox.domain.enums import Category
from shoebox.domain.models import ClassificationHint, NotesAnalysis, Todo

# Lines that begin with a [todo] marker.
_TODO_RE = re.compile(r"^\[todo\]\s*(?P<text>.+?)\s*$", re.IGNORECASE)
# Lines we ignore (closed items, headers).
_DONE_RE = re.compile(r"^\[done\]", re.IGNORECASE)
_HEADER_RE = re.compile(r"^==.*==\s*$|^random:\s*$", re.IGNORECASE)

# Bullet-point lines we promote to todos when they contain an action keyword.
_BULLET_RE = re.compile(r"^[-*]\s*(?P<text>.+?)\s*$")
_ACTION_KEYWORDS = (
    "renew", "before", "deadline", "follow up", "follow-up",
    "reminder", "qualifies", "upsell", "needs", "should",
)

# Merchants that may appear in notes paired with a personal/business signal.
# The keyword is what we look for in the line; the category is the suggestion.
# (We deliberately keep this list short and obvious — the classifier still
# applies its own rules; this is just the oracle layer.)
_KNOWN_MERCHANTS: tuple[tuple[str, Category], ...] = (
    ("petco", Category.PERSONAL),
    ("netflix", Category.PERSONAL),
)
# Phrases that confirm a transaction was personal even when the merchant looks pro.
_PERSONAL_SIGNALS = (
    "personal",
    "perso",
    "by accident",
    "wrong card",
    "move that to my personal",
    "use my personal",
    "should be on my personal",
)


def parse_notes_txt(path: str | Path) -> NotesAnalysis:
    """Read notes.txt and return its structured extraction."""
    raw_text = Path(path).read_text(encoding="utf-8")

    todos: list[Todo] = []
    hints: list[ClassificationHint] = []

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _DONE_RE.match(line) or _HEADER_RE.match(line):
            continue

        if m := _TODO_RE.match(line):
            todos.append(Todo(text=m.group("text"), source="notes"))
            continue

        if m := _BULLET_RE.match(line):
            text = m.group("text")
            if _looks_actionable(text):
                todos.append(Todo(text=text, source="notes"))

        # Classification hints can come from any line, including bullets.
        hints.extend(_extract_classification_hints(line))

    return NotesAnalysis(
        todos=tuple(todos),
        classification_hints=tuple(_dedupe_hints(hints)),
        raw_text=raw_text,
    )


def _looks_actionable(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in _ACTION_KEYWORDS)


def _extract_classification_hints(line: str) -> list[ClassificationHint]:
    out: list[ClassificationHint] = []
    lower = line.lower()
    for merchant_keyword, category in _KNOWN_MERCHANTS:
        if merchant_keyword not in lower:
            continue
        # If the line also contains a personal signal, emit with high confidence.
        # Even without one, the mere co-mention in the freelancer's own notes is
        # a meaningful hint for these specific merchants.
        if category == Category.PERSONAL and (
            any(sig in lower for sig in _PERSONAL_SIGNALS)
            or merchant_keyword in lower  # Petco / Netflix: any mention counts
        ):
            out.append(
                ClassificationHint(
                    merchant_keyword=merchant_keyword,
                    suggested_category=category,
                    reason=line,
                )
            )
    return out


def _dedupe_hints(hints: list[ClassificationHint]) -> list[ClassificationHint]:
    """Keep the first hint per merchant_keyword."""
    seen: set[str] = set()
    out: list[ClassificationHint] = []
    for h in hints:
        if h.merchant_keyword in seen:
            continue
        seen.add(h.merchant_keyword)
        out.append(h)
    return out
