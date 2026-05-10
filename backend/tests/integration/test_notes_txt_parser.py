"""Integration tests for the notes.txt parser against the bundled demo data."""

from pathlib import Path

from shoebox.domain.enums import Category
from shoebox.pipeline.parsers.notes_txt import parse_notes_txt


def test_extracts_two_open_todos_with_explicit_markers(notes_txt: Path) -> None:
    """[todo] greenloop ... and [todo] atelier nomade ..."""
    result = parse_notes_txt(notes_txt)
    explicit = [t for t in result.todos if "greenloop" in t.text.lower() or "atelier" in t.text.lower()]
    assert len(explicit) >= 2
    assert any("greenloop" in t.text.lower() and "follow up" in t.text.lower() for t in explicit)
    assert any("atelier nomade" in t.text.lower() for t in explicit)


def test_done_items_are_excluded(notes_txt: Path) -> None:
    """[done] lines must not appear as todos."""
    result = parse_notes_txt(notes_txt)
    todo_texts = " ".join(t.text.lower() for t in result.todos)
    assert "adobe plan downgraded" not in todo_texts
    assert "returned the toner" not in todo_texts
    assert "brightpath q1 invoices all sent" not in todo_texts


def test_promotes_actionable_bullets_to_todos(notes_txt: Path) -> None:
    """Bullets with words like 'renew', 'follow up', 'reminder' become todos."""
    result = parse_notes_txt(notes_txt)
    texts = [t.text.lower() for t in result.todos]
    assert any("renew business registration before june" in t for t in texts)
    assert any("follow up" in t and "nonna" in t for t in texts)


def test_petco_classification_hint(notes_txt: Path) -> None:
    """notes.txt explicitly says the Petco charge was personal (Baxter the dog)."""
    result = parse_notes_txt(notes_txt)
    petco = next(h for h in result.classification_hints if h.merchant_keyword == "petco")
    assert petco.suggested_category == Category.PERSONAL
    assert "baxter" in petco.reason.lower()


def test_netflix_classification_hint(notes_txt: Path) -> None:
    """Netflix should be flagged personal — the freelancer wants to move it."""
    result = parse_notes_txt(notes_txt)
    netflix = next(h for h in result.classification_hints if h.merchant_keyword == "netflix")
    assert netflix.suggested_category == Category.PERSONAL
    assert "personal" in netflix.reason.lower() or "move that" in netflix.reason.lower()


def test_classification_hints_are_deduped(notes_txt: Path) -> None:
    """At most one hint per merchant_keyword, even if mentioned multiple times."""
    result = parse_notes_txt(notes_txt)
    keywords = [h.merchant_keyword for h in result.classification_hints]
    assert len(keywords) == len(set(keywords))


def test_raw_text_is_preserved(notes_txt: Path) -> None:
    """The full notes content stays available for the report's UI to display."""
    result = parse_notes_txt(notes_txt)
    assert "q1 freelance notes" in result.raw_text.lower()
    assert "wish i could just throw" in result.raw_text.lower()


def test_parser_is_deterministic(notes_txt: Path) -> None:
    a = parse_notes_txt(notes_txt)
    b = parse_notes_txt(notes_txt)
    assert a.model_dump() == b.model_dump()
