"""Exceptions raised by the sorting functions."""


class SortingError(Exception):
    """Base class of every error raised by the sorting package."""


class UnsupportedCollectionError(SortingError, TypeError):
    """The collection cannot be sorted in place (immutable or not a sequence)."""


class UnknownAlgorithmError(SortingError, ValueError):
    """The requested sorting algorithm is not registered."""
