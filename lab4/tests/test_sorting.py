import random
from array import array
from collections import deque

import pytest

from generic_sorting import (
    ALGORITHMS,
    UnknownAlgorithmError,
    UnsupportedCollectionError,
    comb_sort,
    sort_in_place,
    tournament_sort,
)
from generic_sorting.comb_sort import next_gap
from generic_sorting.models import Athlete
from generic_sorting.tournament_sort import WinnerTree

RANDOM_SEED = 2026
RANDOM_SIZES = [0, 1, 2, 3, 7, 16, 33, 100, 257]
VALUE_RANGE = 25
ALGORITHM_FUNCTIONS = [comb_sort, tournament_sort]


@pytest.fixture
def generator() -> random.Random:
    return random.Random(RANDOM_SEED)


@pytest.mark.parametrize("sorter", ALGORITHM_FUNCTIONS)
@pytest.mark.parametrize("reverse", [False, True])
def test_matches_builtin_sorted_on_random_lists(sorter, reverse, generator):
    for size in RANDOM_SIZES:
        data = [generator.randint(-VALUE_RANGE, VALUE_RANGE) for _ in range(size)]
        result = list(data)
        sorter(result, reverse=reverse)
        assert result == sorted(data, reverse=reverse)


@pytest.mark.parametrize("sorter", ALGORITHM_FUNCTIONS)
def test_sorts_already_sorted_reversed_and_equal_inputs(sorter):
    for data in ([1, 2, 3, 4], [4, 3, 2, 1], [5, 5, 5], []):
        result = list(data)
        sorter(result)
        assert result == sorted(data)


@pytest.mark.parametrize("sorter", ALGORITHM_FUNCTIONS)
def test_sorts_floats_and_strings(sorter):
    floats = [2.5, -1.0, 3.25, 0.0]
    words = ["pear", "apple", "fig"]
    sorter(floats)
    sorter(words)
    assert floats == [-1.0, 0.0, 2.5, 3.25]
    assert words == ["apple", "fig", "pear"]


@pytest.mark.parametrize("sorter", ALGORITHM_FUNCTIONS)
def test_sorts_array_and_deque(sorter):
    numbers = array("i", [5, 3, 9, 1, 7])
    queue = deque([4, 2, 8, 6])
    sorter(numbers)
    sorter(queue, reverse=True)
    assert list(numbers) == [1, 3, 5, 7, 9]
    assert list(queue) == [8, 6, 4, 2]


@pytest.mark.parametrize("sorter", ALGORITHM_FUNCTIONS)
def test_key_function(sorter):
    words = ["ccc", "a", "bb", "dddd"]
    sorter(words, key=len, reverse=True)
    assert words == ["dddd", "ccc", "bb", "a"]


@pytest.mark.parametrize("sorter", ALGORITHM_FUNCTIONS)
def test_sorts_custom_objects_by_natural_order_and_by_key(sorter):
    athletes = [Athlete("Ivan", 24, 87), Athlete("Olga", 31, 95), Athlete("Petr", 19, 87), Athlete("Anna", 27, 72)]
    sorter(athletes)
    assert [athlete.name for athlete in athletes] == ["Anna", "Ivan", "Petr", "Olga"]
    sorter(athletes, key=lambda athlete: athlete.age)
    assert [athlete.age for athlete in athletes] == [19, 24, 27, 31]


def test_athlete_describe():
    assert Athlete("Anna", 27, 72).describe() == "Anna (age 27, score 72)"


@pytest.mark.parametrize("reverse", [False, True])
def test_tournament_sort_is_stable(reverse, generator):
    pairs = [(generator.randint(0, 3), index) for index in range(120)]
    result = list(pairs)
    tournament_sort(result, key=lambda pair: pair[0], reverse=reverse)
    assert result == sorted(pairs, key=lambda pair: pair[0], reverse=reverse)


@pytest.mark.parametrize("sorter", ALGORITHM_FUNCTIONS)
@pytest.mark.parametrize("immutable", [(3, 1, 2), "cba", {3, 1, 2}, 42])
def test_rejects_collections_that_cannot_be_sorted_in_place(sorter, immutable):
    with pytest.raises(UnsupportedCollectionError):
        sorter(immutable)


def test_unsupported_collection_error_is_a_type_error():
    assert issubclass(UnsupportedCollectionError, TypeError)


def test_next_gap_never_drops_below_one():
    assert next_gap(13) == 10
    assert next_gap(1) == 1
    assert next_gap(0) == 1


def test_winner_tree_returns_indices_in_order():
    tree = WinnerTree([30, 10, 20], lambda first, second: first < second)
    order = []
    while not tree.is_empty():
        order.append(tree.remove_winner())
    assert order == [1, 2, 0]


def test_sort_in_place_dispatches_by_name():
    for name in ALGORITHMS:
        data = [3, 1, 2]
        sort_in_place(data, name)
        assert data == [1, 2, 3]


def test_sort_in_place_rejects_unknown_algorithm():
    with pytest.raises(UnknownAlgorithmError):
        sort_in_place([1, 2], "bubble")
