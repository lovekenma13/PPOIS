"""Generic undirected graph stored as an incidence matrix."""

from incidence_graph.errors import (
    ConstIteratorError,
    DuplicateEdgeError,
    EdgeNotFoundError,
    GraphError,
    InvalidIteratorError,
    IteratorBoundsError,
    SelfLoopError,
    StaleIteratorError,
    VertexNotFoundError,
)
from incidence_graph.graph import IncidenceMatrixGraph
from incidence_graph.handles import Edge, Vertex
from incidence_graph.iterators import GraphIterator, for_each

__all__ = [
    "ConstIteratorError",
    "DuplicateEdgeError",
    "Edge",
    "EdgeNotFoundError",
    "GraphError",
    "GraphIterator",
    "IncidenceMatrixGraph",
    "InvalidIteratorError",
    "IteratorBoundsError",
    "SelfLoopError",
    "StaleIteratorError",
    "Vertex",
    "VertexNotFoundError",
    "for_each",
]
