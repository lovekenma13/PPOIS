"""Generic comb sort."""

from __future__ import annotations

from collections.abc import MutableSequence
from typing import Any, Callable, TypeVar

from generic_sorting.constants import COMB_MIN_GAP, COMB_SHRINK_FACTOR
from generic_sorting.validation import ensure_mutable_sequence, make_precedes

ItemType = TypeVar("ItemType")


def next_gap(gap: int) -> int:
    """Shrink the comparison distance, never below the minimal gap."""
    return max(COMB_MIN_GAP, int(gap / COMB_SHRINK_FACTOR))


def comb_pass(
    keys: list[Any], items: MutableSequence[ItemType], gap: int, precedes: Callable[[Any, Any], bool]
) -> bool:
    """Compare elements `gap` apart and swap the wrong ones; return True if something was swapped."""
    swapped = False
    for left in range(len(items) - gap):
        right = left + gap
        if precedes(keys[right], keys[left]):
            keys[left], keys[right] = keys[right], keys[left]
            items[left], items[right] = items[right], items[left]
            swapped = True
    return swapped


def comb_sort(
    items: MutableSequence[ItemType],
    *,
    key: Callable[[ItemType], Any] | None = None,
    reverse: bool = False,
) -> None:
    """Sort a list, an array.array or any other mutable sequence in place.

    The sort is not stable. `key` works as in the built-in `sorted`.
    """
    ensure_mutable_sequence(items)
    keys = [key(item) if key else item for item in items]
    precedes = make_precedes(reverse)
    gap = len(items)
    swapped = True
    while gap > COMB_MIN_GAP or swapped:
        gap = next_gap(gap)
        swapped = comb_pass(keys, items, gap, precedes)
