"""Виды спорта, программы, тренировки и расписание."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import (
    DAYS_PER_WEEK,
    DEFAULT_WEEKLY_SESSIONS,
    LATE_GRACE_MINUTES,
    PERCENT_BASE,
    SECONDS_PER_MINUTE,
    SECONDS_PER_REPETITION,
    TEAMS_IN_MATCH,
)
from sportsclub.enums import TrainingLevel
from sportsclub.exceptions import (
    AgeRestrictionError,
    DuplicateRecordError,
    HallOverbookedError,
    InvalidScheduleError,
    SessionFullError,
    TrainerUnavailableError,
)

if TYPE_CHECKING:
    from sportsclub.facilities import Hall
    from sportsclub.people import Member, Trainer


@entity
class Sport:
    """Вид спорта."""

    name: str
    team_size: int
    indoor: bool

    def is_team_sport(self) -> bool:
        return self.team_size > 1

    def is_individual(self) -> bool:
        return not self.is_team_sport()

    def minimum_players_for_match(self) -> int:
        return self.team_size * TEAMS_IN_MATCH


@entity
class Exercise:
    """Упражнение: подходы, повторения, отдых."""

    name: str
    sport: Sport
    repetitions: int
    sets: int
    rest_seconds: int

    def total_repetitions(self) -> int:
        return self.repetitions * self.sets

    def estimated_minutes(self) -> float:
        set_seconds = self.repetitions * SECONDS_PER_REPETITION + self.rest_seconds
        return self.sets * set_seconds / SECONDS_PER_MINUTE

    def scale(self, percent: int) -> Exercise:
        if percent <= 0:
            raise InvalidScheduleError("Процент нагрузки должен быть положительным")
        return Exercise(
            name=self.name,
            sport=self.sport,
            repetitions=max(1, self.repetitions * percent // PERCENT_BASE),
            sets=self.sets,
            rest_seconds=self.rest_seconds,
        )


@entity
class TrainingProgram:
    """Программа тренировок."""

    name: str
    sport: Sport
    level: TrainingLevel
    duration_weeks: int
    exercises: list[Exercise] = field(default_factory=list)

    def add_exercise(self, exercise: Exercise) -> None:
        if exercise.sport.name != self.sport.name:
            raise InvalidScheduleError("Упражнение относится к другому виду спорта")
        self.exercises.append(exercise)

    def total_minutes(self) -> float:
        return sum(exercise.estimated_minutes() for exercise in self.exercises)

    def is_suitable_for(self, level: TrainingLevel) -> bool:
        return level.value >= self.level.value

    def weekly_load_minutes(self, sessions_per_week: int) -> float:
        return self.total_minutes() * sessions_per_week


@entity
class TrainingSession:
    """Групповая тренировка в зале."""

    program: TrainingProgram
    trainer: Trainer
    hall: Hall
    start: datetime
    duration_minutes: int
    capacity: int
    participants: list[Member] = field(default_factory=list)

    def end_time(self) -> datetime:
        return self.start + timedelta(minutes=self.duration_minutes)

    def free_places(self) -> int:
        return self.capacity - len(self.participants)

    def is_full(self) -> bool:
        return self.free_places() <= 0

    def overlaps(self, other: TrainingSession) -> bool:
        return self.start < other.end_time() and other.start < self.end_time()

    def enroll(self, member: Member, today: date) -> None:
        if self.program.level is TrainingLevel.ADVANCED and not member.is_adult(today):
            raise AgeRestrictionError("Продвинутый уровень только для взрослых")
        if member in self.participants:
            raise DuplicateRecordError("Участник уже записан")
        if self.is_full():
            raise SessionFullError("Свободных мест нет")
        self.participants.append(member)

    def unenroll(self, member: Member) -> None:
        if member not in self.participants:
            raise InvalidScheduleError("Участник не записан")
        self.participants.remove(member)


@entity
class Schedule:
    """Расписание тренировок клуба."""

    club_name: str
    sessions: list[TrainingSession] = field(default_factory=list)

    def add(self, session: TrainingSession) -> None:
        if session.capacity > session.hall.capacity:
            raise HallOverbookedError("Вместимость тренировки больше вместимости зала")
        for existing in self.sessions:
            self._ensure_no_conflict(existing, session)
        self.sessions.append(session)

    def cancel(self, session: TrainingSession) -> None:
        if session not in self.sessions:
            raise InvalidScheduleError("Тренировки нет в расписании")
        self.sessions.remove(session)

    def sessions_for_trainer(self, trainer: Trainer) -> list[TrainingSession]:
        return [item for item in self.sessions if item.trainer is trainer]

    def sessions_on(self, day: date) -> list[TrainingSession]:
        return [item for item in self.sessions if item.start.date() == day]

    def next_session(self, now: datetime) -> TrainingSession | None:
        upcoming = [item for item in self.sessions if item.start >= now]
        return min(upcoming, key=lambda item: item.start, default=None)

    @staticmethod
    def _ensure_no_conflict(existing: TrainingSession, candidate: TrainingSession) -> None:
        if not existing.overlaps(candidate):
            return
        if existing.trainer is candidate.trainer:
            raise TrainerUnavailableError("Тренер занят в это время")
        if existing.hall is candidate.hall:
            raise HallOverbookedError("Зал занят в это время")


@entity
class Attendance:
    """Отметка о посещении тренировки."""

    member: Member
    session: TrainingSession
    attended: bool = False
    marked_at: datetime | None = None

    def mark_present(self, at: datetime) -> None:
        if self.member not in self.session.participants:
            raise InvalidScheduleError("Участник не записан на тренировку")
        self.attended = True
        self.marked_at = at

    def mark_absent(self) -> None:
        self.attended = False
        self.marked_at = None

    def was_late(self) -> bool:
        if self.marked_at is None:
            return False
        return self.marked_at > self.session.start + timedelta(minutes=LATE_GRACE_MINUTES)


@entity
class PersonalPlan:
    """Персональный план занятий с тренером."""

    member: Member
    trainer: Trainer
    program: TrainingProgram
    goal: str
    start_date: date
    weekly_sessions: int = DEFAULT_WEEKLY_SESSIONS

    def end_date(self) -> date:
        return self.start_date + timedelta(days=self.program.duration_weeks * DAYS_PER_WEEK)

    def is_active_on(self, day: date) -> bool:
        return self.start_date <= day <= self.end_date()

    def total_sessions(self) -> int:
        return self.program.duration_weeks * self.weekly_sessions

    def progress_percent(self, completed: int) -> float:
        return min(PERCENT_BASE, completed * PERCENT_BASE / self.total_sessions())
