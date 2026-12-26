import pytest

from incidence_graph import (
    ConstIteratorError,
    IncidenceMatrixGraph,
    InvalidIteratorError,
    IteratorBoundsError,
    StaleIteratorError,
    for_each,
)


@pytest.fixture
def square():
    graph = IncidenceMatrixGraph()
    handles = {name: graph.add_vertex(name) for name in "abcd"}
    for first, second in ("ab", "bc", "cd", "da", "ac"):
        graph.add_edge(handles[first], handles[second])
    return graph, handles


def names(iterator):
    return [item.value for item in iterator]


def pairs(iterator):
    return [(edge.first.value, edge.second.value) for edge in iterator]


def test_vertex_iterator_forward_and_reverse(square):
    graph, _ = square
    assert names(graph.vertices()) == ["a", "b", "c", "d"]
    assert names(graph.vertices(reverse=True)) == ["d", "c", "b", "a"]


def test_const_iterators_yield_values(square):
    graph, _ = square
    assert list(graph.vertices(read_only=True)) == ["a", "b", "c", "d"]
    assert list(graph.vertices(reverse=True, read_only=True)) == ["d", "c", "b", "a"]
    assert list(graph.edges(read_only=True))[0] == ("a", "b")
    assert list(graph.edges(reverse=True, read_only=True))[0] == ("a", "c")


def test_edge_iterator_forward_and_reverse(square):
    graph, _ = square
    assert pairs(graph.edges()) == [("a", "b"), ("b", "c"), ("c", "d"), ("a", "d"), ("a", "c")]
    assert pairs(graph.edges(reverse=True))[0] == ("a", "c")


def test_incident_edges_iterator(square):
    graph, handles = square
    assert pairs(graph.incident_edges(handles["a"])) == [("a", "b"), ("a", "d"), ("a", "c")]
    assert pairs(graph.incident_edges(handles["a"], reverse=True))[0] == ("a", "c")
    assert list(graph.incident_edges(handles["b"], read_only=True)) == [("a", "b"), ("b", "c")]


def test_adjacent_vertices_iterator(square):
    graph, handles = square
    assert names(graph.adjacent_vertices(handles["a"])) == ["b", "d", "c"]
    assert names(graph.adjacent_vertices(handles["a"], reverse=True)) == ["c", "d", "b"]
    assert list(graph.adjacent_vertices(handles["b"], read_only=True)) == ["a", "c"]


def test_iterators_on_empty_graph():
    graph = IncidenceMatrixGraph()
    iterator = graph.vertices()
    assert iterator.at_end
    assert iterator.at_begin
    assert list(iterator) == []
    with pytest.raises(IteratorBoundsError):
        iterator.current
    with pytest.raises(IteratorBoundsError):
        iterator.advance()
    with pytest.raises(IteratorBoundsError):
        iterator.retreat()
    assert list(graph.vertices(reverse=True)) == []


def test_bidirectional_movement(square):
    graph, _ = square
    iterator = graph.vertices()
    assert iterator.at_begin and not iterator.at_end
    assert iterator.current.value == "a"
    iterator.advance().advance()
    assert iterator.current.value == "c"
    iterator.retreat()
    assert iterator.current.value == "b"
    iterator.retreat()
    with pytest.raises(IteratorBoundsError):
        iterator.retreat()


def test_retreat_from_the_end_returns_to_last_element(square):
    graph, _ = square
    iterator = graph.vertices()
    for _ in range(4):
        iterator.advance()
    assert iterator.at_end
    with pytest.raises(IteratorBoundsError):
        iterator.advance()
    iterator.retreat()
    assert iterator.current.value == "d"


def test_reverse_iterator_moves_the_other_way(square):
    graph, _ = square
    iterator = graph.vertices(reverse=True)
    assert iterator.is_reverse
    assert iterator.current.value == "d"
    iterator.advance()
    assert iterator.current.value == "c"
    iterator.retreat()
    assert iterator.current.value == "d"
    with pytest.raises(IteratorBoundsError):
        iterator.retreat()
    for _ in range(4):
        iterator.advance()
    assert iterator.at_end
    iterator.retreat()
    assert iterator.current.value == "a"


def test_clone_is_independent(square):
    graph, _ = square
    iterator = graph.vertices()
    duplicate = iterator.clone()
    duplicate.advance()
    assert iterator.current.value == "a"
    assert duplicate.current.value == "b"


def test_iterator_properties(square):
    graph, handles = square
    iterator = graph.edges(read_only=True)
    assert iterator.kind == "edge"
    assert iterator.read_only
    assert not graph.vertices().read_only
    assert iterator.belongs_to(graph)
    assert iter(iterator) is iterator


def test_modifying_values_through_plain_iterator(square):
    graph, _ = square
    for vertex in graph.vertices():
        vertex.value = vertex.value.upper()
    assert list(graph) == ["A", "B", "C", "D"]


def test_for_each_applies_action_from_current_position(square):
    graph, _ = square
    seen = []
    iterator = graph.vertices(read_only=True)
    iterator.advance()
    action = for_each(iterator, seen.append)
    assert seen == ["b", "c", "d"]
    assert iterator.at_end
    assert callable(action)
    reverse_seen = []
    for_each(graph.vertices(reverse=True, read_only=True), reverse_seen.append)
    assert reverse_seen == ["d", "c", "b", "a"]


def test_iterator_becomes_stale_after_modification(square):
    graph, _ = square
    iterator = graph.vertices()
    graph.add_vertex("e")
    for operation in (lambda: iterator.current, iterator.advance, iterator.retreat, lambda: next(iterator)):
        with pytest.raises(StaleIteratorError):
            operation()


def test_erase_vertex_by_forward_iterator(square):
    graph, _ = square
    iterator = graph.vertices()
    iterator.advance()
    graph.erase_vertex(iterator)
    assert iterator.current.value == "c"
    assert list(graph) == ["a", "c", "d"]
    assert graph.edge_count() == 3
    assert [item.value for item in iterator] == ["c", "d"]


def test_erase_last_vertex_moves_iterator_to_end(square):
    graph, _ = square
    iterator = graph.vertices()
    for _ in range(3):
        iterator.advance()
    graph.erase_vertex(iterator)
    assert iterator.at_end
    assert list(graph) == ["a", "b", "c"]


def test_erase_vertex_by_reverse_iterator(square):
    graph, _ = square
    iterator = graph.vertices(reverse=True)
    graph.erase_vertex(iterator)
    assert iterator.current.value == "c"
    graph.erase_vertex(iterator)
    graph.erase_vertex(iterator)
    graph.erase_vertex(iterator)
    assert iterator.at_end
    assert graph.is_empty()


def test_erase_all_vertices_in_a_loop(square):
    graph, _ = square
    iterator = graph.vertices()
    while not iterator.at_end:
        graph.erase_vertex(iterator)
    assert graph.is_empty()
    assert graph.edge_count() == 0


def test_erase_edge_by_iterator(square):
    graph, _ = square
    iterator = graph.edges()
    iterator.advance()
    graph.erase_edge(iterator)
    assert graph.edge_count() == 4
    assert (iterator.current.first.value, iterator.current.second.value) == ("c", "d")
    reverse_iterator = graph.edges(reverse=True)
    graph.erase_edge(reverse_iterator)
    assert graph.edge_count() == 3
    assert (reverse_iterator.current.first.value, reverse_iterator.current.second.value) == ("a", "d")


def test_erase_edge_by_incident_edge_iterator(square):
    graph, handles = square
    iterator = graph.incident_edges(handles["a"])
    graph.erase_edge(iterator)
    assert not graph.has_edge(handles["a"], handles["b"])
    assert graph.degree(handles["a"]) == 2


def test_erase_vertex_by_adjacent_vertex_iterator(square):
    graph, handles = square
    iterator = graph.adjacent_vertices(handles["a"])
    graph.erase_vertex(iterator)
    assert not handles["b"].is_attached()
    assert names(iterator) == ["d", "c"]


def test_erase_at_end_is_an_error(square):
    graph, _ = square
    iterator = graph.vertices()
    for _ in range(4):
        iterator.advance()
    with pytest.raises(IteratorBoundsError):
        graph.erase_vertex(iterator)


def test_erase_with_const_iterator_is_forbidden(square):
    graph, _ = square
    with pytest.raises(ConstIteratorError):
        graph.erase_vertex(graph.vertices(read_only=True))
    with pytest.raises(ConstIteratorError):
        graph.erase_edge(graph.edges(read_only=True))


def test_erase_with_wrong_kind_or_foreign_iterator(square):
    graph, _ = square
    with pytest.raises(InvalidIteratorError):
        graph.erase_vertex(graph.edges())
    with pytest.raises(InvalidIteratorError):
        graph.erase_edge(graph.vertices())
    foreign = IncidenceMatrixGraph()
    foreign.add_vertex("x")
    with pytest.raises(InvalidIteratorError):
        graph.erase_vertex(foreign.vertices())
    with pytest.raises(InvalidIteratorError):
        graph.erase_vertex("not an iterator")


def test_erase_with_stale_iterator(square):
    graph, _ = square
    first, second = graph.vertices(), graph.vertices()
    graph.erase_vertex(first)
    with pytest.raises(StaleIteratorError):
        graph.erase_vertex(second)
