"""Банковские карты, PIN-коды и банкоматы."""
from __future__ import annotations

import hashlib
from dataclasses import field
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import (
    CARD_MASK_VISIBLE_DIGITS,
    CARD_NUMBER_LENGTH,
    DEFAULT_CREDIT_LIMIT,
    MAX_PIN_ATTEMPTS,
    PERCENT_BASE,
    PIN_LENGTH,
    ZERO,
)
from banksystem.enums import CardStatus, TransactionType
from banksystem.exceptions import (
    AtmOutOfCashError,
    CardBlockedError,
    InsufficientFundsError,
    InvalidDataError,
    InvalidPinError,
)

if TYPE_CHECKING:
    from banksystem.accounts import Account
    from banksystem.people import Address, Customer
    from banksystem.transactions import Transaction


@entity
class Card:
    """Дебетовая карта, привязанная к счёту."""

    number: str
    holder: Customer
    account: Account
    expires_on: date
    status: CardStatus = CardStatus.ACTIVE

    def is_valid_on(self, day: date) -> bool:
        return self.status is CardStatus.ACTIVE and day <= self.expires_on

    def ensure_usable(self, day: date) -> None:
        if not self.is_valid_on(day):
            raise CardBlockedError("Карта заблокирована или просрочена")

    def block(self) -> None:
        self.status = CardStatus.BLOCKED

    def unblock(self) -> None:
        self.status = CardStatus.ACTIVE

    def masked_number(self) -> str:
        hidden = "*" * (CARD_NUMBER_LENGTH - CARD_MASK_VISIBLE_DIGITS)
        return hidden + self.number[-CARD_MASK_VISIBLE_DIGITS:]

    def pay(self, amount: Decimal, at: datetime) -> Transaction:
        self.ensure_usable(at.date())
        return self.account.withdraw(amount, at, TransactionType.WITHDRAWAL, "оплата картой")


@entity
class CreditCard(Card):
    """Кредитная карта с лимитом."""

    credit_limit: Decimal = DEFAULT_CREDIT_LIMIT
    used_credit: Decimal = ZERO

    def available_credit(self) -> Decimal:
        return self.credit_limit - self.used_credit

    def charge(self, amount: Decimal, day: date) -> None:
        self.ensure_usable(day)
        if amount <= ZERO or amount > self.available_credit():
            raise InsufficientFundsError("Недостаточно кредитного лимита")
        self.used_credit += amount

    def repay(self, amount: Decimal) -> None:
        if amount <= ZERO or amount > self.used_credit:
            raise InvalidDataError("Некорректная сумма погашения")
        self.used_credit -= amount

    def utilization_percent(self) -> Decimal:
        return self.used_credit * PERCENT_BASE / self.credit_limit


@entity
class CardPin:
    """PIN-код карты (хранится в виде хеша)."""

    card: Card
    pin_hash: str
    failed_attempts: int = 0

    @staticmethod
    def hash_pin(pin: str) -> str:
        if not pin.isdigit() or len(pin) != PIN_LENGTH:
            raise InvalidPinError("PIN должен состоять из четырёх цифр")
        return hashlib.sha256(pin.encode("utf-8")).hexdigest()

    def verify(self, entered: str) -> bool:
        if self.card.status is CardStatus.BLOCKED:
            raise CardBlockedError("Карта заблокирована")
        if self.hash_pin(entered) != self.pin_hash:
            self.failed_attempts += 1
            self._block_if_attempts_exhausted()
            raise InvalidPinError("Неверный PIN")
        self.failed_attempts = 0
        return True

    def change(self, old: str, new: str) -> None:
        self.verify(old)
        self.pin_hash = self.hash_pin(new)

    def _block_if_attempts_exhausted(self) -> None:
        if self.failed_attempts >= MAX_PIN_ATTEMPTS:
            self.card.block()


@entity
class Atm:
    """Банкомат с запасом наличных."""

    atm_id: str
    address: Address
    cash_available: Decimal
    withdrawals: list[Transaction] = field(default_factory=list)

    def can_dispense(self, amount: Decimal) -> bool:
        return ZERO < amount <= self.cash_available

    def refill(self, amount: Decimal) -> None:
        if amount <= ZERO:
            raise InvalidDataError("Сумма пополнения должна быть положительной")
        self.cash_available += amount

    def dispense(self, card: Card, pin: CardPin, entered_pin: str, amount: Decimal, at: datetime) -> Transaction:
        pin.verify(entered_pin)
        if not self.can_dispense(amount):
            raise AtmOutOfCashError("В банкомате недостаточно наличных")
        transaction = card.pay(amount, at)
        self.cash_available -= amount
        self.withdrawals.append(transaction)
        return transaction
