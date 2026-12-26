"""Handles of vertices and edges handed out by the graph."""

from __future__ import annotations

from typing import TYPE_CHECKING, Generic, TypeVar

from incidence_graph.errors import EdgeNotFoundError

if TYPE_CHECKING:
    from incidence_graph.graph import IncidenceMatrixGraph

ValueType = TypeVar("ValueType")


class Vertex(Generic[ValueType]):
    """Handle of a vertex. The stored value can be changed through the handle."""

    __slots__ = ("value", "_graph")

    def __init__(self, value: ValueType, graph: IncidenceMatrixGraph[ValueType]) -> None:
        self.value = value
        self._graph: IncidenceMatrixGraph[ValueType] | None = graph

    def belongs_to(self, graph: IncidenceMatrixGraph[ValueType]) -> bool:
        return self._graph is graph

    def is_attached(self) -> bool:
        return self._graph is not None

    def detach(self) -> None:
        """Called by the graph when the vertex is removed."""
        self._graph = None

    def __repr__(self) -> str:
        return f"Vertex({self.value!r})"


class Edge(Generic[ValueType]):
    """Handle of an edge. The endpoints are read from the incidence matrix of the graph."""

    __slots__ = ("_graph",)

    def __init__(self, graph: IncidenceMatrixGraph[ValueType]) -> None:
        self._graph: IncidenceMatrixGraph[ValueType] | None = graph

    def belongs_to(self, graph: IncidenceMatrixGraph[ValueType]) -> bool:
        return self._graph is graph

    def is_attached(self) -> bool:
        return self._graph is not None

    def detach(self) -> None:
        """Called by the graph when the edge is removed."""
        self._graph = None

    def endpoints(self) -> tuple[Vertex[ValueType], Vertex[ValueType]]:
        if self._graph is None:
            raise EdgeNotFoundError("The edge was removed from the graph")
        return self._graph.endpoints(self)

    @property
    def first(self) -> Vertex[ValueType]:
        return self.endpoints()[0]

    @property
    def second(self) -> Vertex[ValueType]:
        return self.endpoints()[1]

    def __repr__(self) -> str:
        if self._graph is None:
            return "Edge(removed)"
        first, second = self.endpoints()
        return f"Edge({first.value!r} - {second.value!r})"
