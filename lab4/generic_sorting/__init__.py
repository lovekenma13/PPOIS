"""Generic sorting algorithms: comb sort and tournament sort."""

from __future__ import annotations

from collections.abc import MutableSequence
from typing import Any, Callable, TypeVar

from generic_sorting.comb_sort import comb_sort
from generic_sorting.errors import SortingError, UnknownAlgorithmError, UnsupportedCollectionError
from generic_sorting.tournament_sort import tournament_sort

ItemType = TypeVar("ItemType")

ALGORITHMS: dict[str, Callable[..., None]] = {
    "comb": comb_sort,
    "tournament": tournament_sort,
}


def sort_in_place(
    items: MutableSequence[ItemType],
    algorithm: str,
    *,
    key: Callable[[ItemType], Any] | None = None,
    reverse: bool = False,
) -> None:
    """Sort `items` with the algorithm registered under the given name."""
    if algorithm not in ALGORITHMS:
        raise UnknownAlgorithmError(f"Unknown algorithm '{algorithm}', choose from {sorted(ALGORITHMS)}")
    ALGORITHMS[algorithm](items, key=key, reverse=reverse)


__all__ = [
    "ALGORITHMS",
    "SortingError",
    "UnknownAlgorithmError",
    "UnsupportedCollectionError",
    "comb_sort",
    "sort_in_place",
    "tournament_sort",
]
