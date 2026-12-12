"""Помещения клуба: залы, бассейн, раздевалки, бронирование."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import (
    DEFAULT_POOL_LANES,
    DEFAULT_WATER_TEMPERATURE,
    MAX_BOOKING_MINUTES,
    MIN_BOOKING_MINUTES,
    SAFE_WATER_MAX,
    SAFE_WATER_MIN,
    SECONDS_PER_MINUTE,
)
from sportsclub.enums import HallType
from sportsclub.exceptions import (
    HallOverbookedError,
    InvalidScheduleError,
    LockerUnavailableError,
)

if TYPE_CHECKING:
    from sportsclub.equipment import Equipment
    from sportsclub.people import Member, Staff


@entity
class Address:
    """Почтовый адрес."""

    street: str
    city: str
    postal_code: str
    country: str

    def full_address(self) -> str:
        return f"{self.street}, {self.city}, {self.postal_code}, {self.country}"

    def is_same_city(self, other: Address) -> bool:
        return self.city.lower() == other.city.lower() and self.country == other.country

    def is_complete(self) -> bool:
        return all((self.street, self.city, self.postal_code, self.country))


@entity
class Hall:
    """Зал клуба."""

    name: str
    hall_type: HallType
    capacity: int
    area_sq_m: float
    equipment: list[Equipment] = field(default_factory=list)

    def fits(self, people: int) -> bool:
        return 0 < people <= self.capacity

    def area_per_person(self, people: int) -> float:
        if people <= 0:
            raise InvalidScheduleError("Число людей должно быть положительным")
        return self.area_sq_m / people

    def install_equipment(self, item: Equipment) -> None:
        self.equipment.append(item)

    def usable_equipment(self) -> list[Equipment]:
        return [item for item in self.equipment if item.is_usable()]


@entity
class Pool(Hall):
    """Бассейн с дорожками и спасателем."""

    lanes: int = DEFAULT_POOL_LANES
    water_temperature: float = DEFAULT_WATER_TEMPERATURE
    lifeguard: Staff | None = None

    def swimmers_per_lane(self) -> int:
        return self.capacity // self.lanes

    def assign_lifeguard(self, staff: Staff) -> None:
        self.lifeguard = staff

    def is_safe(self) -> bool:
        temperature_ok = SAFE_WATER_MIN <= self.water_temperature <= SAFE_WATER_MAX
        return self.lifeguard is not None and temperature_ok


@entity
class Locker:
    """Шкафчик в раздевалке."""

    number: int
    room_name: str
    occupant: Member | None = None

    def is_free(self) -> bool:
        return self.occupant is None

    def assign(self, member: Member) -> None:
        if not self.is_free():
            raise LockerUnavailableError("Шкафчик занят")
        self.occupant = member

    def release(self) -> None:
        self.occupant = None


@entity
class LockerRoom:
    """Раздевалка со шкафчиками."""

    name: str
    floor: int
    lockers: list[Locker] = field(default_factory=list)

    def free_lockers(self) -> list[Locker]:
        return [locker for locker in self.lockers if locker.is_free()]

    def find_locker_of(self, member: Member) -> Locker | None:
        return next((locker for locker in self.lockers if locker.occupant is member), None)

    def issue(self, member: Member) -> Locker:
        free = self.free_lockers()
        if not free:
            raise LockerUnavailableError("Свободных шкафчиков нет")
        free[0].assign(member)
        return free[0]

    def release_member(self, member: Member) -> bool:
        locker = self.find_locker_of(member)
        if locker is None:
            return False
        locker.release()
        return True


@entity
class Reservation:
    """Бронь зала на интервал времени."""

    hall: Hall
    member: Member
    start: datetime
    end: datetime
    attendees: int

    def duration_minutes(self) -> int:
        return int((self.end - self.start).total_seconds()) // SECONDS_PER_MINUTE

    def overlaps(self, other: Reservation) -> bool:
        return self.hall is other.hall and self.start < other.end and other.start < self.end

    def validate(self) -> None:
        if not MIN_BOOKING_MINUTES <= self.duration_minutes() <= MAX_BOOKING_MINUTES:
            raise InvalidScheduleError("Недопустимая длительность брони")
        if not self.hall.fits(self.attendees):
            raise HallOverbookedError("Превышена вместимость зала")


@entity
class HallCalendar:
    """Календарь броней одного зала."""

    hall: Hall
    reservations: list[Reservation] = field(default_factory=list)

    def add(self, reservation: Reservation) -> None:
        if reservation.hall is not self.hall:
            raise InvalidScheduleError("Бронь относится к другому залу")
        reservation.validate()
        if any(reservation.overlaps(existing) for existing in self.reservations):
            raise HallOverbookedError("Зал занят в это время")
        self.reservations.append(reservation)

    def cancel(self, reservation: Reservation) -> None:
        if reservation not in self.reservations:
            raise InvalidScheduleError("Бронь не найдена")
        self.reservations.remove(reservation)

    def reservations_on(self, day: date) -> list[Reservation]:
        return [item for item in self.reservations if item.start.date() == day]

    def booked_minutes(self, day: date) -> int:
        return sum(item.duration_minutes() for item in self.reservations_on(day))
