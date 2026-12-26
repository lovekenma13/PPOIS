"""Custom class used to demonstrate sorting of user-defined objects."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Athlete:
    """Athlete of a sports club; natural order is by score, then by name."""

    name: str
    age: int
    score: int

    def __lt__(self, other: Athlete) -> bool:
        return (self.score, self.name) < (other.score, other.name)

    def describe(self) -> str:
        return f"{self.name} (age {self.age}, score {self.score})"
