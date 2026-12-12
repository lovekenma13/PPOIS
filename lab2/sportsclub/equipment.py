"""Спортивный инвентарь, аренда и обслуживание."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import (
    DAYS_PER_YEAR,
    EQUIPMENT_LIFETIME_YEARS,
    EXPENSIVE_REPAIR_COST,
    OVERDUE_RENTAL_FEE_PER_DAY,
    WEAR_LIMIT_HOURS,
    ZERO,
)
from sportsclub.enums import EquipmentCondition
from sportsclub.exceptions import (
    DuplicateRecordError,
    EquipmentUnavailableError,
    InvalidScheduleError,
)

if TYPE_CHECKING:
    from sportsclub.facilities import Hall
    from sportsclub.people import Member, Staff


@entity
class Equipment:
    """Единица спортивного оборудования."""

    name: str
    serial_number: str
    condition: EquipmentCondition
    purchase_date: date
    price: Decimal
    hours_used: float = 0.0

    def is_usable(self) -> bool:
        return self.condition is not EquipmentCondition.BROKEN

    def age_years(self, today: date) -> int:
        return (today - self.purchase_date).days // DAYS_PER_YEAR

    def current_value(self, today: date) -> Decimal:
        remaining = max(0, EQUIPMENT_LIFETIME_YEARS - self.age_years(today))
        return self.price * remaining / EQUIPMENT_LIFETIME_YEARS

    def log_usage(self, hours: float) -> None:
        if hours <= 0:
            raise InvalidScheduleError("Время использования должно быть положительным")
        self.hours_used += hours
        if self.hours_used >= WEAR_LIMIT_HOURS:
            self.condition = EquipmentCondition.WORN

    def mark_broken(self) -> None:
        self.condition = EquipmentCondition.BROKEN

    def repair(self) -> None:
        self.condition = EquipmentCondition.GOOD


@entity
class EquipmentRental:
    """Аренда единицы оборудования членом клуба."""

    equipment: Equipment
    member: Member
    rented_at: datetime
    due_at: datetime
    returned_at: datetime | None = None

    def is_active(self) -> bool:
        return self.returned_at is None

    def is_overdue(self, now: datetime) -> bool:
        return self.is_active() and now > self.due_at

    def overdue_days(self, now: datetime) -> int:
        return (now - self.due_at).days if self.is_overdue(now) else 0

    def overdue_fee(self, now: datetime) -> Decimal:
        return OVERDUE_RENTAL_FEE_PER_DAY * self.overdue_days(now)

    def close(self, at: datetime) -> None:
        self.returned_at = at


@entity
class Inventory:
    """Склад инвентаря зала."""

    location: Hall
    items: list[Equipment] = field(default_factory=list)
    rentals: list[EquipmentRental] = field(default_factory=list)

    def add_item(self, item: Equipment) -> None:
        if any(existing.serial_number == item.serial_number for existing in self.items):
            raise DuplicateRecordError("Оборудование с таким номером уже есть")
        self.items.append(item)

    def find_available(self, name: str) -> Equipment:
        rented = {rental.equipment for rental in self.rentals if rental.is_active()}
        for item in self.items:
            if item.name == name and item.is_usable() and item not in rented:
                return item
        raise EquipmentUnavailableError(f"Нет свободного оборудования: {name}")

    def rent(self, name: str, member: Member, at: datetime, due_at: datetime) -> EquipmentRental:
        rental = EquipmentRental(equipment=self.find_available(name), member=member, rented_at=at, due_at=due_at)
        self.rentals.append(rental)
        return rental

    def return_item(self, rental: EquipmentRental, at: datetime) -> Decimal:
        fee = rental.overdue_fee(at)
        rental.close(at)
        return fee


@entity
class MaintenanceRecord:
    """Запись об обслуживании оборудования."""

    equipment: Equipment
    technician: Staff
    performed_on: date
    cost: Decimal
    notes: str = ""

    def apply(self) -> None:
        self.equipment.repair()

    def is_expensive(self) -> bool:
        return self.cost >= EXPENSIVE_REPAIR_COST

    def summary(self) -> str:
        return f"{self.equipment.name}: {self.cost} ({self.performed_on}), {self.technician.full_name()}"

    def total_with(self, other: MaintenanceRecord) -> Decimal:
        return self.cost + other.cost if self.equipment is other.equipment else ZERO
