from collections import deque

import pytest

from lab4_cli.app import LabConsole, main


class ScriptedInput:
    """Feeds prepared answers to the console and fails with EOFError when exhausted."""

    def __init__(self) -> None:
        self.answers: deque[str] = deque()

    def feed(self, *answers: str) -> None:
        self.answers.extend(answers)

    def __call__(self, prompt: str) -> str:
        if not self.answers:
            raise EOFError
        return self.answers.popleft()


@pytest.fixture
def script() -> ScriptedInput:
    return ScriptedInput()


@pytest.fixture
def output() -> list[str]:
    return []


@pytest.fixture
def console(script, output) -> LabConsole:
    return LabConsole(input_func=script, output_func=output.append)


def build_square(console, script) -> None:
    for name in "abcd":
        script.feed(name)
        console.add_vertex()
    for first, second in ("ab", "bc", "cd", "da"):
        script.feed(first, second)
        console.add_edge()


@pytest.mark.parametrize("algorithm", ["comb", "tournament"])
def test_sort_numbers(console, script, output, algorithm):
    script.feed("3 -1 2.5 10", algorithm, "asc")
    console.sort_numbers()
    assert output[-1] == "Sorted: -1 2.5 3 10"
    script.feed("3 -1 2.5 10", algorithm, "desc")
    console.sort_numbers()
    assert output[-1] == "Sorted: 10 3 2.5 -1"


@pytest.mark.parametrize("algorithm", ["comb", "tournament"])
def test_sort_words_ignores_case(console, script, output, algorithm):
    script.feed("pear Apple fig", algorithm, "asc")
    console.sort_words()
    assert output[-1] == "Sorted: Apple fig pear"


@pytest.mark.parametrize("algorithm", ["comb", "tournament"])
def test_sort_array(console, script, output, algorithm):
    script.feed("5 3 9 1", algorithm, "asc")
    console.sort_array()
    assert output[-1] == "Sorted array('i'): [1, 3, 5, 9]"


@pytest.mark.parametrize("key, first_line", [("score", "Anna"), ("name", "Anna"), ("age", "Petr")])
def test_sort_athletes(console, script, output, key, first_line):
    script.feed(key, "tournament", "asc")
    console.sort_athletes()
    assert output[0].strip().startswith(first_line)
    assert len(output) == 5


def test_sort_athletes_rejects_unknown_key(console, script, output):
    script.feed("height")
    console._dispatch("3")
    assert output[-1].startswith("Error: Key must be one of")


def test_sort_errors_are_reported(console, script, output):
    script.feed("1 2 3", "bubble", "asc")
    console._dispatch("1")
    assert "Unknown algorithm" in output[-1]
    script.feed("1 2 3", "comb", "sideways")
    console._dispatch("1")
    assert "Order must be one of" in output[-1]
    script.feed("1 two 3")
    console._dispatch("1")
    assert output[-1].startswith("Error:")


def test_build_and_show_graph(console, script, output):
    build_square(console, script)
    console.show_graph()
    assert output[-1] == "Graph(vertices=[a, b, c, d], edges=[a-b, b-c, c-d, a-d])"


def test_remove_vertex_and_edge(console, script, output):
    build_square(console, script)
    script.feed("a", "b")
    console.remove_edge()
    assert "edges: 3" in output[-1]
    script.feed("c")
    console.remove_vertex()
    assert "vertices: 3, edges: 1" in output[-1]


def test_graph_errors_are_reported(console, script, output):
    build_square(console, script)
    script.feed("a", "a")
    console._dispatch("6")
    assert "two different vertices" in output[-1]
    script.feed("a", "b")
    console._dispatch("6")
    assert "already connected" in output[-1]
    script.feed("zzz")
    console._dispatch("7")
    assert "No vertex with value" in output[-1]


def test_properties_with_and_without_edge_check(console, script, output):
    build_square(console, script)
    script.feed("a", "b")
    console.show_properties()
    assert "Degree of a: 2" in output[-2 - 1]
    assert "Edge a-b present: True" in output[-2]
    assert output[-1] == "Edge degree: 2"
    script.feed("a", "c")
    console.show_properties()
    assert output[-1] == "Edge a-c present: False"
    script.feed("a", "")
    console.show_properties()
    assert output[-1] == "Degree of a: 2"


@pytest.mark.parametrize(
    "answers, expected",
    [
        (("vertices", "n", "n"), "Elements: Vertex('a'), Vertex('b'), Vertex('c'), Vertex('d')"),
        (("vertices", "y", "y"), "Elements: d, c, b, a"),
        (("edges", "n", "y"), "Elements: ('a', 'b'), ('b', 'c'), ('c', 'd'), ('a', 'd')"),
        (("incident", "n", "y", "a"), "Elements: ('a', 'b'), ('a', 'd')"),
        (("adjacent", "y", "y", "a"), "Elements: d, b"),
    ],
)
def test_iterate_over_every_source(console, script, output, answers, expected):
    build_square(console, script)
    script.feed(*answers)
    console.iterate()
    assert output[-1] == expected


def test_iterate_over_empty_graph_and_bad_source(console, script, output):
    script.feed("vertices", "n", "n")
    console.iterate()
    assert output[-1] == "Elements: (none)"
    script.feed("neighbours")
    console._dispatch("11")
    assert "Source must be one of" in output[-1]


def test_erase_vertex_and_edge_by_iterator(console, script, output):
    build_square(console, script)
    script.feed("vertices", "n", "1")
    console.erase_by_iterator()
    assert "iterator now points to: Vertex('c')" in output[-1]
    script.feed("edges", "y", "0")
    console.erase_by_iterator()
    assert "Erased" in output[-1]


def test_erase_by_iterator_past_the_end_is_reported(console, script, output):
    script.feed("a")
    console.add_vertex()
    script.feed("vertices", "n", "5")
    console._dispatch("12")
    assert output[-1].startswith("Error:")


def test_erase_last_element_reports_end(console, script, output):
    script.feed("a")
    console.add_vertex()
    script.feed("vertices", "n", "0")
    console.erase_by_iterator()
    assert "points to: end" in output[-1]


def test_copy_compare_and_assign(console, script, output):
    build_square(console, script)
    console.copy_and_compare()
    assert output[-1].startswith("Copy saved: Graph(")
    script.feed("a", "b")
    console.remove_edge()
    script.feed("n")
    console.copy_and_compare()
    assert output[-2] == "Equal: False"
    assert output[-1] == "Current is smaller: True, current is larger: False"
    assert console.saved_copy is None
    assert console.graph.edge_count() == 3


def test_assign_saved_copy_restores_graph(console, script, output):
    build_square(console, script)
    console.copy_and_compare()
    script.feed("a", "b")
    console.remove_edge()
    script.feed("y")
    console.copy_and_compare()
    assert "Graph is now: Graph(vertices=[a, b, c, d], edges=[a-b, b-c, c-d, a-d])" in output[-1]
    assert console.saved_copy is None


def test_clear_graph(console, script, output):
    build_square(console, script)
    console.clear_graph()
    assert console.graph.is_empty()
    assert output[-1] == "Graph cleared"


def test_menu_loop(console, script, output):
    script.feed("42", "0")
    console.run()
    assert "Unknown command" in output
    assert output[-1] == "Goodbye!"
    assert sum(1 for line in output if line.split(".")[0].isdigit()) >= 15


def test_run_ends_when_input_is_closed(console, output):
    console.run()
    assert output[0] == "=== Lab 4: sorting and graph ==="


def test_full_session_through_the_menu(console, script, output):
    script.feed("5", "x", "5", "y", "6", "x", "y", "9", "0")
    console.run()
    assert "Graph(vertices=[x, y], edges=[x-y])" in output


def test_main_runs_with_patched_input(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda prompt="": "0")
    main()
    assert "Goodbye!" in capsys.readouterr().out
