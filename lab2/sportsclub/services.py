"""Магазин, отзывы и уведомления."""
from __future__ import annotations

from dataclasses import field
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import MAX_RATING, MIN_RATING, POSITIVE_RATING_THRESHOLD, PREVIEW_LENGTH, ZERO
from sportsclub.enums import NotificationChannel
from sportsclub.exceptions import InvalidMemberDataError, OutOfStockError

if TYPE_CHECKING:
    from sportsclub.people import Member, Person


@entity
class ShopItem:
    """Товар в магазине клуба."""

    sku: str
    name: str
    price: Decimal
    stock: int

    def is_in_stock(self) -> bool:
        return self.stock > 0

    def reserve(self, quantity: int) -> None:
        if quantity <= 0 or quantity > self.stock:
            raise OutOfStockError(f"Недостаточно товара: {self.name}")
        self.stock -= quantity

    def restock(self, quantity: int) -> None:
        if quantity <= 0:
            raise InvalidMemberDataError("Количество должно быть положительным")
        self.stock += quantity


@entity
class ShopOrder:
    """Заказ члена клуба в магазине."""

    member: Member
    ordered_at: datetime
    lines: dict[ShopItem, int] = field(default_factory=dict)
    paid: bool = False

    def add_line(self, item: ShopItem, quantity: int) -> None:
        if quantity <= 0:
            raise InvalidMemberDataError("Количество должно быть положительным")
        self.lines[item] = self.lines.get(item, 0) + quantity

    def total(self) -> Decimal:
        return sum((item.price * quantity for item, quantity in self.lines.items()), ZERO)

    def checkout(self) -> None:
        for item, quantity in self.lines.items():
            if quantity > item.stock:
                raise OutOfStockError(f"Недостаточно товара: {item.name}")
        self.member.withdraw(self.total())
        for item, quantity in self.lines.items():
            item.reserve(quantity)
        self.paid = True


@entity
class Feedback:
    """Отзыв члена клуба."""

    member: Member
    rating: int
    comment: str
    submitted_at: datetime

    def validate(self) -> None:
        if not MIN_RATING <= self.rating <= MAX_RATING:
            raise InvalidMemberDataError("Оценка вне допустимого диапазона")

    def is_positive(self) -> bool:
        return self.rating >= POSITIVE_RATING_THRESHOLD

    def preview(self) -> str:
        if len(self.comment) <= PREVIEW_LENGTH:
            return self.comment
        return self.comment[:PREVIEW_LENGTH] + "..."


@entity
class Notification:
    """Уведомление человеку."""

    recipient: Person
    message: str
    channel: NotificationChannel
    sent_at: datetime | None = None

    def send(self, at: datetime) -> None:
        if self.channel is NotificationChannel.EMAIL and "@" not in self.recipient.email:
            raise InvalidMemberDataError("У получателя нет email")
        self.sent_at = at

    def is_sent(self) -> bool:
        return self.sent_at is not None

    def preview(self) -> str:
        return self.message[:PREVIEW_LENGTH]
