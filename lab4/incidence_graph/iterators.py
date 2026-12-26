"""Bidirectional iterators over the elements of the graph and the generic traversal algorithm."""

from __future__ import annotations

import copy
from typing import Any, Callable, Generic, TypeVar

from incidence_graph.constants import STEP_BACKWARD, STEP_FORWARD
from incidence_graph.errors import IteratorBoundsError, StaleIteratorError

ItemType = TypeVar("ItemType")


class GraphIterator(Generic[ItemType]):
    """Bidirectional iterator over a snapshot of graph handles.

    * A plain iterator yields the handles (`Vertex`, `Edge`).
    * A read-only (const) iterator yields only values and can not modify the graph.
    * A reverse iterator starts from the last element and moves towards the first one.

    The iterator becomes stale (`StaleIteratorError`) as soon as the graph is modified,
    except for the iterator that was passed to `erase_vertex`/`erase_edge`.
    """

    def __init__(
        self,
        items: list[Any],
        *,
        kind: str,
        owner: object,
        version_source: Callable[[], int],
        reverse: bool = False,
        view: Callable[[Any], ItemType] | None = None,
    ) -> None:
        self._items = items
        self._kind = kind
        self._owner = owner
        self._version_source = version_source
        self._version = version_source()
        self._step = STEP_BACKWARD if reverse else STEP_FORWARD
        self._view = view
        self._index = len(items) - 1 if reverse else 0

    @property
    def kind(self) -> str:
        return self._kind

    @property
    def read_only(self) -> bool:
        return self._view is not None

    @property
    def is_reverse(self) -> bool:
        return self._step == STEP_BACKWARD

    @property
    def at_end(self) -> bool:
        return not 0 <= self._index < len(self._items)

    @property
    def at_begin(self) -> bool:
        first = len(self._items) - 1 if self.is_reverse else 0
        return self._index == first

    def belongs_to(self, graph: object) -> bool:
        return self._owner is graph

    @property
    def current(self) -> ItemType:
        """The element the iterator points to (a handle, or a value for a read-only iterator)."""
        handle = self.current_handle()
        return self._view(handle) if self._view else handle

    def current_handle(self) -> Any:
        """The raw handle the iterator points to."""
        self._ensure_fresh()
        if self.at_end:
            raise IteratorBoundsError("The iterator points past the last element")
        return self._items[self._index]

    def advance(self) -> GraphIterator[ItemType]:
        self._ensure_fresh()
        if self.at_end:
            raise IteratorBoundsError("Cannot advance past the end")
        self._index += self._step
        return self

    def retreat(self) -> GraphIterator[ItemType]:
        self._ensure_fresh()
        if self.at_begin:
            raise IteratorBoundsError("Cannot retreat before the first element")
        self._index -= self._step
        return self

    def clone(self) -> GraphIterator[ItemType]:
        duplicate = copy.copy(self)
        duplicate._items = list(self._items)
        return duplicate

    def drop_current(self, graph_version: int) -> None:
        """Forget the element that was just erased from the graph and point to the next one."""
        del self._items[self._index]
        if self.is_reverse:
            self._index -= 1
        self._version = graph_version

    def __iter__(self) -> GraphIterator[ItemType]:
        return self

    def __next__(self) -> ItemType:
        self._ensure_fresh()
        if self.at_end:
            raise StopIteration
        item = self.current
        self._index += self._step
        return item

    def _ensure_fresh(self) -> None:
        if self._version != self._version_source():
            raise StaleIteratorError("The graph was modified after the iterator was created")


def for_each(iterator: GraphIterator[ItemType], action: Callable[[ItemType], Any]) -> Callable[[ItemType], Any]:
    """Generic traversal: apply `action` to every element from the current position to the end."""
    while not iterator.at_end:
        action(iterator.current)
        iterator.advance()
    return action
