"""Generic tournament sort (selection by a winner tree)."""

from __future__ import annotations

from collections.abc import MutableSequence
from typing import Any, Callable, TypeVar

from generic_sorting.constants import TOURNAMENT_EMPTY, TOURNAMENT_ROOT, TREE_CHILDREN
from generic_sorting.validation import ensure_mutable_sequence, make_precedes

ItemType = TypeVar("ItemType")


class WinnerTree:
    """Complete binary tree whose inner nodes store the index of the winning element of the subtree.

    Ties are resolved in favour of the smaller index, which makes the sort stable.
    """

    def __init__(self, keys: list[Any], precedes: Callable[[Any, Any], bool]) -> None:
        self._keys = keys
        self._precedes = precedes
        self._leaf_count = self._power_of_two_at_least(len(keys))
        self._nodes = [TOURNAMENT_EMPTY] * (TREE_CHILDREN * self._leaf_count)
        for index in range(len(keys)):
            self._nodes[self._leaf_count + index] = index
        for node in range(self._leaf_count - 1, 0, -1):
            self._play_match(node)

    @staticmethod
    def _power_of_two_at_least(count: int) -> int:
        size = 1
        while size < count:
            size *= TREE_CHILDREN
        return size

    def is_empty(self) -> bool:
        return self._nodes[TOURNAMENT_ROOT] == TOURNAMENT_EMPTY

    def winner(self) -> int:
        """Index of the smallest remaining element."""
        return self._nodes[TOURNAMENT_ROOT]

    def remove_winner(self) -> int:
        """Take the winner out of the tournament and replay the matches on its path."""
        winner = self.winner()
        node = self._leaf_count + winner
        self._nodes[node] = TOURNAMENT_EMPTY
        while node > TOURNAMENT_ROOT:
            node //= TREE_CHILDREN
            self._play_match(node)
        return winner

    def _play_match(self, node: int) -> None:
        left = self._nodes[TREE_CHILDREN * node]
        right = self._nodes[TREE_CHILDREN * node + 1]
        self._nodes[node] = right if self._right_wins(left, right) else left

    def _right_wins(self, left: int, right: int) -> bool:
        if left == TOURNAMENT_EMPTY:
            return True
        if right == TOURNAMENT_EMPTY:
            return False
        return self._precedes(self._keys[right], self._keys[left])


def tournament_sort(
    items: MutableSequence[ItemType],
    *,
    key: Callable[[ItemType], Any] | None = None,
    reverse: bool = False,
) -> None:
    """Sort a list, an array.array or any other mutable sequence in place.

    The sort is stable. `key` works as in the built-in `sorted`.
    """
    ensure_mutable_sequence(items)
    keys = [key(item) if key else item for item in items]
    tree = WinnerTree(keys, make_precedes(reverse))
    original = list(items)
    position = 0
    while not tree.is_empty():
        items[position] = original[tree.remove_winner()]
        position += 1
