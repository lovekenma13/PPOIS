"""Соревнования, команды, матчи, награды и рейтинг."""
from __future__ import annotations

from dataclasses import field
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import AWARD_POINTS, DRAW_POINTS, MEDAL_NAMES, PARTICIPATION_MEDAL, PODIUM_SIZE, WIN_POINTS
from sportsclub.exceptions import CompetitionEntryError, InvalidMemberDataError, PaymentDeclinedError

if TYPE_CHECKING:
    from sportsclub.finance import Payment
    from sportsclub.people import Member, Trainer
    from sportsclub.training import Sport


@entity
class Competition:
    """Соревнование клуба."""

    name: str
    sport: Sport
    held_on: date
    entry_fee: Decimal
    max_entries: int
    entries: list[CompetitionEntry] = field(default_factory=list)

    def open_places(self) -> int:
        return self.max_entries - len(self.entries)

    def is_registration_open(self, today: date) -> bool:
        return today < self.held_on and self.open_places() > 0

    def register(self, entry: CompetitionEntry) -> None:
        if not self.is_registration_open(entry.registered_on):
            raise CompetitionEntryError("Регистрация закрыта")
        if any(existing.member is entry.member for existing in self.entries):
            raise CompetitionEntryError("Участник уже зарегистрирован")
        self.entries.append(entry)


@entity
class CompetitionEntry:
    """Заявка участника на соревнование."""

    competition: Competition
    member: Member
    registered_on: date
    paid: bool = False

    def confirm(self, payment: Payment) -> None:
        if payment.member is not self.member or payment.amount < self.competition.entry_fee:
            raise PaymentDeclinedError("Оплата заявки не принята")
        self.paid = True

    def is_confirmed(self) -> bool:
        return self.paid and self in self.competition.entries

    def withdraw(self) -> None:
        if self not in self.competition.entries:
            raise CompetitionEntryError("Заявка не найдена")
        self.competition.entries.remove(self)
        self.paid = False


@entity
class Team:
    """Команда клуба."""

    name: str
    sport: Sport
    captain: Member
    coach: Trainer
    players: list[Member] = field(default_factory=list)

    def add_player(self, member: Member) -> None:
        if member in self.players or len(self.players) >= self.sport.team_size:
            raise CompetitionEntryError("Игрока нельзя добавить в команду")
        self.players.append(member)

    def remove_player(self, member: Member) -> None:
        if member not in self.players:
            raise CompetitionEntryError("Игрока нет в команде")
        self.players.remove(member)

    def is_complete(self) -> bool:
        return len(self.players) == self.sport.team_size

    def roster_size(self) -> int:
        return len(self.players)


@entity
class Match:
    """Матч между двумя командами."""

    competition: Competition
    home: Team
    away: Team
    home_score: int = 0
    away_score: int = 0
    played: bool = False

    def record_result(self, home_score: int, away_score: int) -> None:
        if home_score < 0 or away_score < 0:
            raise InvalidMemberDataError("Счёт не может быть отрицательным")
        self.home_score = home_score
        self.away_score = away_score
        self.played = True

    def is_draw(self) -> bool:
        return self.played and self.home_score == self.away_score

    def winner(self) -> Team | None:
        if not self.played or self.is_draw():
            return None
        return self.home if self.home_score > self.away_score else self.away

    def total_goals(self) -> int:
        return self.home_score + self.away_score

    def points_for(self, team: Team) -> int:
        if self.is_draw():
            return DRAW_POINTS
        return WIN_POINTS if self.winner() is team else 0


@entity
class Award:
    """Награда участнику соревнования."""

    member: Member
    competition: Competition
    place: int
    awarded_on: date

    def medal_name(self) -> str:
        return MEDAL_NAMES.get(self.place, PARTICIPATION_MEDAL)

    def is_podium(self) -> bool:
        return self.place <= PODIUM_SIZE

    def bonus_points(self) -> int:
        return AWARD_POINTS.get(self.place, 0)


@entity
class Ranking:
    """Рейтинг участников по виду спорта."""

    sport: Sport
    scores: dict[Member, int] = field(default_factory=dict)

    def add_score(self, member: Member, points: int) -> None:
        if points < 0:
            raise InvalidMemberDataError("Очки не могут быть отрицательными")
        self.scores[member] = self.scores.get(member, 0) + points

    def top(self, count: int) -> list[Member]:
        ordered = sorted(self.scores, key=lambda member: self.scores[member], reverse=True)
        return ordered[:count]

    def position_of(self, member: Member) -> int:
        if member not in self.scores:
            raise InvalidMemberDataError("Участника нет в рейтинге")
        return self.top(len(self.scores)).index(member) + 1
