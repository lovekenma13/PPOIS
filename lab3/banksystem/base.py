"""Общий декоратор для классов предметной области."""
from dataclasses import dataclass
from functools import partial

entity = partial(dataclass, eq=False, repr=False)
