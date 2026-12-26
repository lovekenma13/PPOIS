"""Undirected graph stored as an incidence matrix."""

from __future__ import annotations

import copy
from typing import Any, Generic, Iterator, TypeVar

from incidence_graph.constants import (
    EDGE_ENDPOINTS,
    INCIDENT,
    KIND_EDGE,
    KIND_VERTEX,
    NOT_INCIDENT,
)
from incidence_graph.errors import (
    ConstIteratorError,
    DuplicateEdgeError,
    EdgeNotFoundError,
    InvalidIteratorError,
    SelfLoopError,
    VertexNotFoundError,
)
from incidence_graph.handles import Edge, Vertex
from incidence_graph.iterators import GraphIterator, for_each

ValueType = TypeVar("ValueType")


def _vertex_value(vertex: Vertex[Any]) -> Any:
    return vertex.value


def _edge_values(edge: Edge[Any]) -> tuple[Any, Any]:
    first, second = edge.endpoints()
    return first.value, second.value


class IncidenceMatrixGraph(Generic[ValueType]):
    """Undirected simple graph (no loops, no parallel edges) whose vertices store values of `ValueType`.

    The graph is kept in an incidence matrix: one row per vertex, one column per edge,
    a cell is 1 when the vertex is an endpoint of the edge. The matrix is never exposed:
    clients work with `Vertex`/`Edge` handles and iterators only.

    Comparison: `==`/`!=` compare the structure (vertex values in order and the set of edges);
    `<`, `<=`, `>`, `>=` compare the size as a pair (vertex count, edge count).
    """

    vertex_type = Vertex
    edge_type = Edge
    iterator_type = GraphIterator
    __hash__ = None  # type: ignore[assignment]

    def __init__(self) -> None:
        self._vertices: list[Vertex[ValueType]] = []
        self._edges: list[Edge[ValueType]] = []
        self._matrix: list[list[int]] = []
        self._version = 0

    # ----- construction, copying, assignment -----

    def copy(self) -> IncidenceMatrixGraph[ValueType]:
        """Deep copy: new handles, deeply copied values."""
        duplicate: IncidenceMatrixGraph[ValueType] = type(self)()
        self._replicate_into(duplicate)
        return duplicate

    def assign_from(self, other: IncidenceMatrixGraph[ValueType]) -> None:
        """Copy assignment: replace the content of this graph with a deep copy of `other`."""
        if other is self:
            return
        self.clear()
        other._replicate_into(self)

    def __copy__(self) -> IncidenceMatrixGraph[ValueType]:
        return self.copy()

    def __deepcopy__(self, memo: dict[int, Any]) -> IncidenceMatrixGraph[ValueType]:
        return self.copy()

    def clear(self) -> None:
        for vertex in self._vertices:
            vertex.detach()
        for edge in self._edges:
            edge.detach()
        self._vertices, self._edges, self._matrix = [], [], []
        self._touch()

    # ----- queries -----

    def is_empty(self) -> bool:
        return not self._vertices

    def vertex_count(self) -> int:
        return len(self._vertices)

    def edge_count(self) -> int:
        return len(self._edges)

    def has_vertex(self, vertex: Vertex[ValueType]) -> bool:
        return isinstance(vertex, Vertex) and vertex.belongs_to(self)

    def has_edge(self, first: Vertex[ValueType], second: Vertex[ValueType]) -> bool:
        if not (self.has_vertex(first) and self.has_vertex(second)):
            return False
        return self.find_edge(first, second) is not None

    def find_vertex(self, value: ValueType) -> Vertex[ValueType]:
        for vertex in self._vertices:
            if vertex.value == value:
                return vertex
        raise VertexNotFoundError(f"No vertex with value {value!r}")

    def find_edge(self, first: Vertex[ValueType], second: Vertex[ValueType]) -> Edge[ValueType] | None:
        first_row, second_row = self._row_of(first), self._row_of(second)
        for column, edge in enumerate(self._edges):
            if self._matrix[first_row][column] and self._matrix[second_row][column]:
                return edge
        return None

    def degree(self, vertex: Vertex[ValueType]) -> int:
        """Number of edges incident to the vertex."""
        return sum(self._matrix[self._row_of(vertex)])

    def edge_degree(self, edge: Edge[ValueType]) -> int:
        """Number of other edges that share an endpoint with the edge."""
        first, second = self.endpoints(edge)
        return self.degree(first) + self.degree(second) - EDGE_ENDPOINTS

    def endpoints(self, edge: Edge[ValueType]) -> tuple[Vertex[ValueType], Vertex[ValueType]]:
        first_row, second_row = self._incident_rows(self._column_of(edge))
        return self._vertices[first_row], self._vertices[second_row]

    # ----- modification -----

    def add_vertex(self, value: ValueType) -> Vertex[ValueType]:
        vertex = Vertex(value, self)
        self._vertices.append(vertex)
        self._matrix.append([NOT_INCIDENT] * len(self._edges))
        self._touch()
        return vertex

    def add_edge(self, first: Vertex[ValueType], second: Vertex[ValueType]) -> Edge[ValueType]:
        first_row, second_row = self._row_of(first), self._row_of(second)
        if first_row == second_row:
            raise SelfLoopError("An edge must connect two different vertices")
        if self.find_edge(first, second) is not None:
            raise DuplicateEdgeError(f"{first!r} and {second!r} are already connected")
        edge = Edge(self)
        self._edges.append(edge)
        for row, cells in enumerate(self._matrix):
            cells.append(INCIDENT if row in (first_row, second_row) else NOT_INCIDENT)
        self._touch()
        return edge

    def remove_vertex(self, vertex: Vertex[ValueType]) -> None:
        """Remove the vertex together with all its incident edges."""
        row = self._row_of(vertex)
        for column in reversed(range(len(self._edges))):
            if self._matrix[row][column]:
                self._delete_column(column)
        del self._matrix[row]
        del self._vertices[row]
        vertex.detach()
        self._touch()

    def remove_edge(self, first: Vertex[ValueType], second: Vertex[ValueType]) -> None:
        edge = self.find_edge(first, second)
        if edge is None:
            raise EdgeNotFoundError(f"{first!r} and {second!r} are not connected")
        self._delete_column(self._column_of(edge))

    # ----- iterators -----

    def vertices(self, *, reverse: bool = False, read_only: bool = False) -> GraphIterator[Any]:
        """Iterator over all vertices (handles, or values when `read_only`)."""
        return self._iterator(list(self._vertices), KIND_VERTEX, reverse, read_only)

    def edges(self, *, reverse: bool = False, read_only: bool = False) -> GraphIterator[Any]:
        """Iterator over all edges (handles, or pairs of endpoint values when `read_only`)."""
        return self._iterator(list(self._edges), KIND_EDGE, reverse, read_only)

    def incident_edges(
        self, vertex: Vertex[ValueType], *, reverse: bool = False, read_only: bool = False
    ) -> GraphIterator[Any]:
        """Iterator over the edges that have `vertex` as an endpoint."""
        row = self._row_of(vertex)
        items = [edge for column, edge in enumerate(self._edges) if self._matrix[row][column]]
        return self._iterator(items, KIND_EDGE, reverse, read_only)

    def adjacent_vertices(
        self, vertex: Vertex[ValueType], *, reverse: bool = False, read_only: bool = False
    ) -> GraphIterator[Any]:
        """Iterator over the vertices connected to `vertex` by an edge."""
        row = self._row_of(vertex)
        columns = [column for column in range(len(self._edges)) if self._matrix[row][column]]
        items = [self._opposite_vertex(column, row) for column in columns]
        return self._iterator(items, KIND_VERTEX, reverse, read_only)

    def erase_vertex(self, iterator: GraphIterator[Any]) -> None:
        """Remove the vertex the iterator points to; the iterator then points to the next element."""
        self._check_erasable(iterator, KIND_VERTEX)
        self.remove_vertex(iterator.current_handle())
        iterator.drop_current(self._version)

    def erase_edge(self, iterator: GraphIterator[Any]) -> None:
        """Remove the edge the iterator points to; the iterator then points to the next element."""
        self._check_erasable(iterator, KIND_EDGE)
        self._delete_column(self._column_of(iterator.current_handle()))
        iterator.drop_current(self._version)

    def __iter__(self) -> Iterator[ValueType]:
        return self.vertices(read_only=True)

    # ----- comparison -----

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, IncidenceMatrixGraph):
            return NotImplemented
        return self._structure() == other._structure()

    def __ne__(self, other: object) -> bool:
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    def __lt__(self, other: IncidenceMatrixGraph[Any]) -> bool:
        return self._size() < other._size() if isinstance(other, IncidenceMatrixGraph) else NotImplemented

    def __le__(self, other: IncidenceMatrixGraph[Any]) -> bool:
        return self._size() <= other._size() if isinstance(other, IncidenceMatrixGraph) else NotImplemented

    def __gt__(self, other: IncidenceMatrixGraph[Any]) -> bool:
        return self._size() > other._size() if isinstance(other, IncidenceMatrixGraph) else NotImplemented

    def __ge__(self, other: IncidenceMatrixGraph[Any]) -> bool:
        return self._size() >= other._size() if isinstance(other, IncidenceMatrixGraph) else NotImplemented

    # ----- text -----

    def __str__(self) -> str:
        names: list[str] = []
        pairs: list[str] = []
        for_each(self.vertices(read_only=True), lambda value: names.append(str(value)))
        for_each(self.edges(read_only=True), lambda pair: pairs.append(f"{pair[0]}-{pair[1]}"))
        return f"Graph(vertices=[{', '.join(names)}], edges=[{', '.join(pairs)}])"

    def __repr__(self) -> str:
        return f"IncidenceMatrixGraph({self.vertex_count()} vertices, {self.edge_count()} edges)"

    # ----- internals -----

    def _touch(self) -> None:
        self._version += 1

    def _row_of(self, vertex: Vertex[ValueType]) -> int:
        if not self.has_vertex(vertex):
            raise VertexNotFoundError(f"{vertex!r} does not belong to this graph")
        return self._vertices.index(vertex)

    def _column_of(self, edge: Edge[ValueType]) -> int:
        if not (isinstance(edge, Edge) and edge.belongs_to(self)):
            raise EdgeNotFoundError(f"{edge!r} does not belong to this graph")
        return self._edges.index(edge)

    def _incident_rows(self, column: int) -> tuple[int, int]:
        rows = [row for row, cells in enumerate(self._matrix) if cells[column]]
        return rows[0], rows[1]

    def _opposite_vertex(self, column: int, row: int) -> Vertex[ValueType]:
        first_row, second_row = self._incident_rows(column)
        return self._vertices[second_row if first_row == row else first_row]

    def _delete_column(self, column: int) -> None:
        self._edges.pop(column).detach()
        for cells in self._matrix:
            del cells[column]
        self._touch()

    def _replicate_into(self, target: IncidenceMatrixGraph[ValueType]) -> None:
        copies = [target.add_vertex(copy.deepcopy(vertex.value)) for vertex in self._vertices]
        for column in range(len(self._edges)):
            first_row, second_row = self._incident_rows(column)
            target.add_edge(copies[first_row], copies[second_row])

    def _structure(self) -> tuple[list[ValueType], set[frozenset[int]]]:
        values = [vertex.value for vertex in self._vertices]
        links = {frozenset(self._incident_rows(column)) for column in range(len(self._edges))}
        return values, links

    def _size(self) -> tuple[int, int]:
        return len(self._vertices), len(self._edges)

    def _iterator(self, items: list[Any], kind: str, reverse: bool, read_only: bool) -> GraphIterator[Any]:
        view = None
        if read_only:
            view = _vertex_value if kind == KIND_VERTEX else _edge_values
        return GraphIterator(
            items, kind=kind, owner=self, version_source=lambda: self._version, reverse=reverse, view=view
        )

    def _check_erasable(self, iterator: GraphIterator[Any], kind: str) -> None:
        if not isinstance(iterator, GraphIterator) or not iterator.belongs_to(self):
            raise InvalidIteratorError("The iterator does not belong to this graph")
        if iterator.read_only:
            raise ConstIteratorError("A read-only iterator cannot erase elements")
        if iterator.kind != kind:
            raise InvalidIteratorError(f"Expected an iterator over {kind}s, got an iterator over {iterator.kind}s")
