"""Turn detected labels into a short spoken phrase. Pure logic."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable


def clean_label(label: str) -> str:
    """Make a class name easier for TTS: underscores to spaces, drop punctuation."""
    label = label.replace("_", " ")
    return "".join(ch for ch in label if ch.isalnum() or ch.isspace()).strip()


def build_announcement(labels: Iterable[str]) -> str | None:
    """E.g. ["chair", "chair", "bed", "person"] -> "2 chairs, bed and person".

    Order follows first appearance. Returns None when there is nothing to say.
    """
    counts = Counter(clean_label(label) for label in labels)
    counts.pop("", None)
    if not counts:
        return None

    items = [label if n == 1 else f"{n} {label}s" for label, n in counts.items()]
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + f" and {items[-1]}"
