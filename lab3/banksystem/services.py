"""Сервисы для клиентов: уведомления, жалобы, регулярные платежи, акции."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import CENT, PERCENT_BASE, PREVIEW_LENGTH
from banksystem.enums import NotificationChannel
from banksystem.exceptions import InvalidDataError
from banksystem.transactions import Transfer

if TYPE_CHECKING:
    from banksystem.accounts import Account
    from banksystem.people import Customer, Person


@entity
class Notification:
    """Уведомление человеку."""

    recipient: Person
    message: str
    channel: NotificationChannel
    sent_at: datetime | None = None

    def send(self, at: datetime) -> None:
        if self.channel is NotificationChannel.EMAIL and "@" not in self.recipient.email:
            raise InvalidDataError("У получателя нет email")
        self.sent_at = at

    def is_sent(self) -> bool:
        return self.sent_at is not None

    def preview(self) -> str:
        return self.message[:PREVIEW_LENGTH]


@entity
class Complaint:
    """Жалоба клиента."""

    customer: Customer
    subject: str
    opened_on: date
    resolved_on: date | None = None

    def is_open(self) -> bool:
        return self.resolved_on is None

    def resolve(self, day: date) -> None:
        if day < self.opened_on:
            raise InvalidDataError("Закрытие раньше открытия")
        self.resolved_on = day

    def age_days(self, today: date) -> int:
        return ((self.resolved_on or today) - self.opened_on).days


@entity
class StandingOrder:
    """Регулярный платёж между счетами."""

    source: Account
    target: Account
    amount: Decimal
    day_of_month: int
    active: bool = True

    def is_due(self, day: date) -> bool:
        return self.active and day.day == self.day_of_month

    def pause(self) -> None:
        self.active = False

    def resume(self) -> None:
        self.active = True

    def build_transfer(self, at: datetime) -> Transfer:
        if not self.is_due(at.date()):
            raise InvalidDataError("Сегодня платёж не требуется")
        return Transfer(source=self.source, target=self.target, amount=self.amount, created_at=at)


@entity
class BonusPromotion:
    """Акция с бонусом за пополнение."""

    name: str
    bonus_percent: Decimal
    valid_until: date
    min_deposit: Decimal

    def is_active(self, day: date) -> bool:
        return day <= self.valid_until

    def applies_to(self, amount: Decimal, day: date) -> bool:
        return self.is_active(day) and amount >= self.min_deposit

    def bonus_for(self, amount: Decimal, day: date) -> Decimal:
        if not self.applies_to(amount, day):
            return Decimal(0)
        return (amount * self.bonus_percent / PERCENT_BASE).quantize(CENT)
