"""Interactive console menu: sorting demonstration and graph container demonstration."""

from __future__ import annotations

from array import array
from typing import Any, Callable

from generic_sorting import ALGORITHMS, SortingError, sort_in_place
from generic_sorting.models import Athlete
from incidence_graph import GraphError, GraphIterator, IncidenceMatrixGraph, Vertex, for_each

EXIT_COMMAND = "0"
MENU_TITLE = "=== Lab 4: sorting and graph ==="
INVALID_CHOICE_MESSAGE = "Unknown command"
YES_ANSWER = "y"
SORT_ORDERS = {"asc": False, "desc": True}
ATHLETE_KEYS: dict[str, Callable[[Athlete], Any] | None] = {
    "score": None,
    "name": lambda athlete: athlete.name,
    "age": lambda athlete: athlete.age,
}
DEMO_ATHLETES = (
    Athlete("Ivan", 24, 87),
    Athlete("Olga", 31, 95),
    Athlete("Petr", 19, 87),
    Athlete("Anna", 27, 72),
    Athlete("Boris", 35, 90),
)
ITERATOR_SOURCES = ("vertices", "edges", "incident", "adjacent")


class LabConsole:
    """Text menu that drives the sorting functions and the graph container."""

    def __init__(
        self,
        input_func: Callable[[str], str] = input,
        output_func: Callable[[str], None] = print,
    ) -> None:
        self.graph: IncidenceMatrixGraph[str] = IncidenceMatrixGraph()
        self.saved_copy: IncidenceMatrixGraph[str] | None = None
        self._input = input_func
        self._output = output_func
        self._commands = self._build_commands()

    def run(self) -> None:
        while True:
            self._print_menu()
            try:
                choice = self._input("> ").strip()
            except EOFError:
                return
            if choice == EXIT_COMMAND:
                self._output("Goodbye!")
                return
            self._dispatch(choice)

    def _build_commands(self) -> dict[str, tuple[str, Callable[[], None]]]:
        return {
            "1": ("Sort numbers (comb / tournament)", self.sort_numbers),
            "2": ("Sort words", self.sort_words),
            "3": ("Sort athletes (custom class)", self.sort_athletes),
            "4": ("Sort an array.array", self.sort_array),
            "5": ("Graph: add vertex", self.add_vertex),
            "6": ("Graph: add edge", self.add_edge),
            "7": ("Graph: remove vertex", self.remove_vertex),
            "8": ("Graph: remove edge", self.remove_edge),
            "9": ("Graph: show", self.show_graph),
            "10": ("Graph: checks and degrees", self.show_properties),
            "11": ("Graph: iterate (forward / reverse)", self.iterate),
            "12": ("Graph: erase by iterator position", self.erase_by_iterator),
            "13": ("Graph: save a copy / compare with it", self.copy_and_compare),
            "14": ("Graph: clear", self.clear_graph),
        }

    def _print_menu(self) -> None:
        self._output(MENU_TITLE)
        for key, (title, _) in self._commands.items():
            self._output(f"{key}. {title}")
        self._output(f"{EXIT_COMMAND}. Exit")

    def _dispatch(self, choice: str) -> None:
        command = self._commands.get(choice)
        if command is None:
            self._output(INVALID_CHOICE_MESSAGE)
            return
        try:
            command[1]()
        except (GraphError, SortingError, ValueError) as error:
            self._output(f"Error: {error}")

    # ----- input helpers -----

    def _ask(self, prompt: str) -> str:
        return self._input(f"{prompt}: ").strip()

    def _ask_int(self, prompt: str) -> int:
        return int(self._ask(prompt))

    def _ask_algorithm(self) -> str:
        return self._ask(f"Algorithm {sorted(ALGORITHMS)}")

    def _ask_reverse(self) -> bool:
        order = self._ask(f"Order {sorted(SORT_ORDERS)}")
        if order not in SORT_ORDERS:
            raise ValueError(f"Order must be one of {sorted(SORT_ORDERS)}")
        return SORT_ORDERS[order]

    def _ask_vertex(self, prompt: str) -> Vertex[str]:
        return self.graph.find_vertex(self._ask(prompt))

    # ----- sorting commands -----

    def sort_numbers(self) -> None:
        numbers = [float(token) for token in self._ask("Numbers separated by spaces").split()]
        sort_in_place(numbers, self._ask_algorithm(), reverse=self._ask_reverse())
        self._output("Sorted: " + " ".join(f"{number:g}" for number in numbers))

    def sort_words(self) -> None:
        words = self._ask("Words separated by spaces").split()
        sort_in_place(words, self._ask_algorithm(), key=str.lower, reverse=self._ask_reverse())
        self._output("Sorted: " + " ".join(words))

    def sort_athletes(self) -> None:
        athletes = list(DEMO_ATHLETES)
        key_name = self._ask(f"Sort by {sorted(ATHLETE_KEYS)}")
        if key_name not in ATHLETE_KEYS:
            raise ValueError(f"Key must be one of {sorted(ATHLETE_KEYS)}")
        sort_in_place(athletes, self._ask_algorithm(), key=ATHLETE_KEYS[key_name], reverse=self._ask_reverse())
        for athlete in athletes:
            self._output(f"  {athlete.describe()}")

    def sort_array(self) -> None:
        numbers = array("i", [int(token) for token in self._ask("Integers separated by spaces").split()])
        sort_in_place(numbers, self._ask_algorithm(), reverse=self._ask_reverse())
        self._output(f"Sorted array('i'): {list(numbers)}")

    # ----- graph commands -----

    def add_vertex(self) -> None:
        vertex = self.graph.add_vertex(self._ask("Vertex value"))
        self._output(f"Added {vertex!r}; vertices: {self.graph.vertex_count()}")

    def add_edge(self) -> None:
        edge = self.graph.add_edge(self._ask_vertex("First vertex"), self._ask_vertex("Second vertex"))
        self._output(f"Added {edge!r}; edges: {self.graph.edge_count()}")

    def remove_vertex(self) -> None:
        self.graph.remove_vertex(self._ask_vertex("Vertex to remove"))
        self._output(f"Removed; vertices: {self.graph.vertex_count()}, edges: {self.graph.edge_count()}")

    def remove_edge(self) -> None:
        self.graph.remove_edge(self._ask_vertex("First vertex"), self._ask_vertex("Second vertex"))
        self._output(f"Removed; edges: {self.graph.edge_count()}")

    def show_graph(self) -> None:
        self._output(str(self.graph))

    def show_properties(self) -> None:
        graph = self.graph
        self._output(f"Empty: {graph.is_empty()}, vertices: {graph.vertex_count()}, edges: {graph.edge_count()}")
        vertex = self._ask_vertex("Vertex to inspect")
        self._output(f"Degree of {vertex.value}: {graph.degree(vertex)}")
        other = self._ask("Second vertex for the edge check (empty to skip)")
        if other:
            self._report_edge(vertex, graph.find_vertex(other))

    def _report_edge(self, first: Vertex[str], second: Vertex[str]) -> None:
        present = self.graph.has_edge(first, second)
        self._output(f"Edge {first.value}-{second.value} present: {present}")
        if present:
            self._output(f"Edge degree: {self.graph.edge_degree(self.graph.find_edge(first, second))}")

    def iterate(self) -> None:
        iterator = self._ask_iterator()
        lines: list[str] = []
        for_each(iterator, lambda item: lines.append(str(item)))
        self._output("Elements: " + (", ".join(lines) if lines else "(none)"))

    def erase_by_iterator(self) -> None:
        iterator = self._ask_iterator(read_only=False)
        for _ in range(self._ask_int("Position to erase (0 = first)")):
            iterator.advance()
        if iterator.kind == "vertex":
            self.graph.erase_vertex(iterator)
        else:
            self.graph.erase_edge(iterator)
        following = "end" if iterator.at_end else iterator.current
        self._output(f"Erased; iterator now points to: {following}; graph: {self.graph}")

    def copy_and_compare(self) -> None:
        if self.saved_copy is None:
            self.saved_copy = self.graph.copy()
            self._output(f"Copy saved: {self.saved_copy}")
            return
        saved = self.saved_copy
        self._output(f"Saved copy: {saved}")
        current = self.graph
        self._output(f"Equal: {current == saved}")
        self._output(f"Current is smaller: {current < saved}, current is larger: {current > saved}")
        if self._ask(f"Assign the saved copy to the graph ({YES_ANSWER}/n)").lower() == YES_ANSWER:
            self.graph.assign_from(saved)
            self._output(f"Graph is now: {self.graph}")
        self.saved_copy = None

    def clear_graph(self) -> None:
        self.graph.clear()
        self._output("Graph cleared")

    def _ask_iterator(self, read_only: bool | None = None) -> GraphIterator[Any]:
        source = self._ask(f"Iterate over {ITERATOR_SOURCES}")
        if source not in ITERATOR_SOURCES:
            raise ValueError(f"Source must be one of {ITERATOR_SOURCES}")
        reverse = self._ask(f"Reverse ({YES_ANSWER}/n)").lower() == YES_ANSWER
        const = read_only if read_only is not None else self._ask(f"Read-only ({YES_ANSWER}/n)").lower() == YES_ANSWER
        return self._make_iterator(source, reverse, const)

    def _make_iterator(self, source: str, reverse: bool, read_only: bool) -> GraphIterator[Any]:
        options = {"reverse": reverse, "read_only": read_only}
        if source == "vertices":
            return self.graph.vertices(**options)
        if source == "edges":
            return self.graph.edges(**options)
        center = self._ask_vertex("Center vertex")
        if source == "incident":
            return self.graph.incident_edges(center, **options)
        return self.graph.adjacent_vertices(center, **options)


def main() -> None:
    LabConsole(input_func=input, output_func=print).run()
