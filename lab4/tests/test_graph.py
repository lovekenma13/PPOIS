import copy

import pytest

from incidence_graph import (
    DuplicateEdgeError,
    Edge,
    EdgeNotFoundError,
    IncidenceMatrixGraph,
    SelfLoopError,
    Vertex,
    VertexNotFoundError,
)


@pytest.fixture
def square():
    """Cycle a-b-c-d-a plus the diagonal a-c."""
    graph = IncidenceMatrixGraph()
    handles = {name: graph.add_vertex(name) for name in "abcd"}
    for first, second in ("ab", "bc", "cd", "da", "ac"):
        graph.add_edge(handles[first], handles[second])
    return graph, handles


def test_new_graph_is_empty():
    graph = IncidenceMatrixGraph()
    assert graph.is_empty()
    assert (graph.vertex_count(), graph.edge_count()) == (0, 0)


def test_public_type_aliases():
    assert IncidenceMatrixGraph.vertex_type is Vertex
    assert IncidenceMatrixGraph.edge_type is Edge


def test_add_vertices_and_edges(square):
    graph, handles = square
    assert not graph.is_empty()
    assert graph.vertex_count() == 4
    assert graph.edge_count() == 5
    assert graph.has_vertex(handles["a"])
    assert graph.has_edge(handles["a"], handles["b"])
    assert graph.has_edge(handles["b"], handles["a"])
    assert not graph.has_edge(handles["b"], handles["d"])


def test_has_vertex_and_edge_reject_foreign_objects(square):
    graph, handles = square
    other = IncidenceMatrixGraph()
    foreign = other.add_vertex("x")
    assert not graph.has_vertex(foreign)
    assert not graph.has_vertex("a")
    assert not graph.has_edge(handles["a"], foreign)


def test_add_edge_rejects_loops_duplicates_and_foreign_vertices(square):
    graph, handles = square
    with pytest.raises(SelfLoopError):
        graph.add_edge(handles["a"], handles["a"])
    with pytest.raises(DuplicateEdgeError):
        graph.add_edge(handles["b"], handles["a"])
    with pytest.raises(VertexNotFoundError):
        graph.add_edge(handles["a"], IncidenceMatrixGraph().add_vertex("x"))


def test_find_vertex_and_edge(square):
    graph, handles = square
    assert graph.find_vertex("c") is handles["c"]
    with pytest.raises(VertexNotFoundError):
        graph.find_vertex("zzz")
    edge = graph.find_edge(handles["a"], handles["c"])
    assert set(map(id, edge.endpoints())) == {id(handles["a"]), id(handles["c"])}
    assert graph.find_edge(handles["b"], handles["d"]) is None


def test_degrees(square):
    graph, handles = square
    assert [graph.degree(handles[name]) for name in "abcd"] == [3, 2, 3, 2]
    diagonal = graph.find_edge(handles["a"], handles["c"])
    side = graph.find_edge(handles["a"], handles["b"])
    assert graph.edge_degree(diagonal) == 4
    assert graph.edge_degree(side) == 3


def test_degree_of_foreign_vertex_fails(square):
    graph, _ = square
    with pytest.raises(VertexNotFoundError):
        graph.degree(IncidenceMatrixGraph().add_vertex("x"))


def test_vertex_value_can_be_changed_through_handle(square):
    graph, handles = square
    handles["a"].value = "A"
    assert graph.find_vertex("A") is handles["a"]


def test_edge_handle_endpoints_and_repr(square):
    graph, handles = square
    edge = graph.find_edge(handles["a"], handles["b"])
    assert edge.first is handles["a"]
    assert edge.second is handles["b"]
    assert repr(edge) == "Edge('a' - 'b')"
    assert repr(handles["a"]) == "Vertex('a')"


def test_remove_edge(square):
    graph, handles = square
    graph.remove_edge(handles["a"], handles["c"])
    assert graph.edge_count() == 4
    assert not graph.has_edge(handles["a"], handles["c"])
    with pytest.raises(EdgeNotFoundError):
        graph.remove_edge(handles["a"], handles["c"])


def test_removed_edge_handle_is_detached(square):
    graph, handles = square
    edge = graph.find_edge(handles["a"], handles["c"])
    graph.remove_edge(handles["a"], handles["c"])
    assert not edge.is_attached()
    assert repr(edge) == "Edge(removed)"
    with pytest.raises(EdgeNotFoundError):
        edge.endpoints()
    with pytest.raises(EdgeNotFoundError):
        graph.edge_degree(edge)


def test_remove_vertex_removes_incident_edges(square):
    graph, handles = square
    graph.remove_vertex(handles["a"])
    assert graph.vertex_count() == 3
    assert graph.edge_count() == 2
    assert not handles["a"].is_attached()
    with pytest.raises(VertexNotFoundError):
        graph.remove_vertex(handles["a"])
    assert graph.degree(handles["c"]) == 2


def test_incidence_matrix_stays_consistent_after_mixed_changes(square):
    graph, handles = square
    graph.remove_vertex(handles["b"])
    extra = graph.add_vertex("e")
    graph.add_edge(extra, handles["d"])
    assert sorted(graph.degree(vertex) for vertex in graph.vertices()) == [1, 2, 2, 3]
    assert str(graph) == "Graph(vertices=[a, c, d, e], edges=[c-d, a-d, a-c, d-e])"


def test_clear_detaches_everything(square):
    graph, handles = square
    edge = graph.find_edge(handles["a"], handles["b"])
    graph.clear()
    assert graph.is_empty()
    assert graph.edge_count() == 0
    assert not handles["a"].is_attached()
    assert not edge.is_attached()


def test_copy_is_deep_and_independent(square):
    graph, handles = square
    duplicate = graph.copy()
    assert duplicate == graph
    assert duplicate.find_vertex("a") is not handles["a"]
    duplicate.remove_vertex(duplicate.find_vertex("a"))
    assert graph.vertex_count() == 4
    assert graph.has_vertex(handles["a"])


def test_copy_deep_copies_mutable_values():
    graph = IncidenceMatrixGraph()
    graph.add_vertex(["payload"])
    duplicate = copy.deepcopy(graph)
    duplicate.vertices().current.value.append("more")
    assert graph.vertices().current.value == ["payload"]
    assert copy.copy(graph) == graph


def test_assign_from_replaces_content(square):
    graph, _ = square
    target = IncidenceMatrixGraph()
    stale = target.add_vertex("old")
    target.assign_from(graph)
    assert target == graph
    assert not stale.is_attached()
    target.assign_from(target)
    assert target == graph


def test_equality_compares_structure(square):
    graph, handles = square
    duplicate = graph.copy()
    assert graph == duplicate
    assert not graph != duplicate
    duplicate.remove_edge(duplicate.find_vertex("a"), duplicate.find_vertex("c"))
    assert graph != duplicate
    assert graph != "not a graph"
    assert graph.__eq__("x") is NotImplemented
    assert graph.__ne__("x") is NotImplemented


def test_equality_depends_on_values_and_order():
    first, second = IncidenceMatrixGraph(), IncidenceMatrixGraph()
    first.add_vertex(1)
    second.add_vertex(2)
    assert first != second


def test_ordering_compares_sizes(square):
    graph, handles = square
    smaller = graph.copy()
    smaller.remove_edge(smaller.find_vertex("a"), smaller.find_vertex("c"))
    assert smaller < graph
    assert smaller <= graph
    assert graph > smaller
    assert graph >= smaller
    assert graph <= graph.copy()
    assert graph >= graph.copy()
    assert not graph < graph.copy()


def test_ordering_against_other_types_is_not_supported(square):
    graph, _ = square
    for operation in (graph.__lt__, graph.__le__, graph.__gt__, graph.__ge__):
        assert operation(5) is NotImplemented
    with pytest.raises(TypeError):
        graph < 5


def test_graph_is_unhashable(square):
    graph, _ = square
    with pytest.raises(TypeError):
        hash(graph)


def test_text_representation_uses_iterators(square):
    graph, _ = square
    assert str(graph) == "Graph(vertices=[a, b, c, d], edges=[a-b, b-c, c-d, a-d, a-c])"
    assert str(IncidenceMatrixGraph()) == "Graph(vertices=[], edges=[])"
    assert repr(graph) == "IncidenceMatrixGraph(4 vertices, 5 edges)"


def test_graph_is_iterable_over_vertex_values(square):
    graph, _ = square
    assert list(graph) == ["a", "b", "c", "d"]
