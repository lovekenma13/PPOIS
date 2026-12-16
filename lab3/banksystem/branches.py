"""Отделения банка, хранилища, ячейки и электронная очередь."""
from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import (
    BRANCH_CLOSES_AT,
    BRANCH_OPENS_AT,
    MINUTES_PER_HOUR,
    PERCENT_BASE,
    SECONDS_PER_MINUTE,
    ZERO,
)
from banksystem.exceptions import InsufficientFundsError, InvalidDataError

if TYPE_CHECKING:
    from banksystem.people import Address, BranchManager, Customer


@entity
class Branch:
    """Отделение банка."""

    code: str
    name: str
    address: Address
    opens_at: time = BRANCH_OPENS_AT
    closes_at: time = BRANCH_CLOSES_AT
    manager: BranchManager | None = None

    def is_open_at(self, moment: time) -> bool:
        return self.opens_at <= moment < self.closes_at

    def working_hours(self) -> float:
        opened = self.opens_at.hour * MINUTES_PER_HOUR + self.opens_at.minute
        closed = self.closes_at.hour * MINUTES_PER_HOUR + self.closes_at.minute
        return (closed - opened) / MINUTES_PER_HOUR

    def assign_manager(self, manager: BranchManager) -> None:
        self.manager = manager


@entity
class Vault:
    """Хранилище наличных отделения."""

    branch: Branch
    cash: Decimal
    capacity: Decimal

    def deposit_cash(self, amount: Decimal) -> None:
        if amount <= ZERO or self.cash + amount > self.capacity:
            raise InvalidDataError("Сумма не помещается в хранилище")
        self.cash += amount

    def withdraw_cash(self, amount: Decimal) -> None:
        if amount <= ZERO or amount > self.cash:
            raise InsufficientFundsError("В хранилище недостаточно наличных")
        self.cash -= amount

    def fill_percent(self) -> Decimal:
        return self.cash * PERCENT_BASE / self.capacity


@entity
class SafeDepositBox:
    """Банковская ячейка."""

    number: int
    branch: Branch
    annual_fee: Decimal
    renter: Customer | None = None

    def is_available(self) -> bool:
        return self.renter is None

    def rent(self, customer: Customer) -> None:
        if not self.is_available():
            raise InvalidDataError("Ячейка уже арендована")
        self.renter = customer

    def release(self) -> None:
        self.renter = None


@entity
class QueueTicket:
    """Талон электронной очереди."""

    number: int
    customer: Customer
    issued_at: datetime
    served_at: datetime | None = None

    def is_served(self) -> bool:
        return self.served_at is not None

    def serve(self, at: datetime) -> None:
        if at < self.issued_at:
            raise InvalidDataError("Обслуживание раньше выдачи талона")
        self.served_at = at

    def waiting_minutes(self, now: datetime) -> int:
        end = self.served_at or now
        return int((end - self.issued_at).total_seconds()) // SECONDS_PER_MINUTE
