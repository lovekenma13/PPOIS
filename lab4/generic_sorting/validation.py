"""Helpers shared by the sorting algorithms."""

from __future__ import annotations

from collections.abc import MutableSequence
from typing import Any, Callable

from generic_sorting.errors import UnsupportedCollectionError


def ensure_mutable_sequence(items: object) -> None:
    """Reject tuples, strings, sets and other collections that cannot be reordered in place."""
    if not isinstance(items, MutableSequence):
        raise UnsupportedCollectionError(f"{type(items).__name__} cannot be sorted in place")


def make_precedes(reverse: bool) -> Callable[[Any, Any], bool]:
    """Return a strict ordering predicate for ascending or descending sort."""
    if reverse:
        return lambda first, second: second < first
    return lambda first, second: first < second
