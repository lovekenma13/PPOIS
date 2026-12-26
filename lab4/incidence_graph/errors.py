"""Exceptions of the incidence matrix graph."""


class GraphError(Exception):
    """Base class of every error raised by the graph package."""


class VertexNotFoundError(GraphError):
    """The vertex does not belong to the graph (never added or already removed)."""


class EdgeNotFoundError(GraphError):
    """There is no such edge in the graph."""


class DuplicateEdgeError(GraphError):
    """The two vertices are already connected by an edge."""


class SelfLoopError(GraphError):
    """An edge must connect two different vertices."""


class IteratorBoundsError(GraphError):
    """The iterator is moved or dereferenced outside of its range."""


class StaleIteratorError(GraphError):
    """The graph was modified after the iterator was created."""


class InvalidIteratorError(GraphError):
    """The iterator belongs to another graph or iterates over the wrong kind of elements."""


class ConstIteratorError(GraphError):
    """A read-only iterator cannot be used to modify the graph."""
