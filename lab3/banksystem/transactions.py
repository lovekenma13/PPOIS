"""Операции, переводы, комиссии, книга учёта и курсы валют."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import (
    CENT,
    FREE_TRANSFER_LIMIT,
    MONTHLY_FEE,
    MONTHS_PER_YEAR,
    PERCENT_BASE,
    SECONDS_PER_HOUR,
    STALE_RATE_HOURS,
    TRANSFER_FEE_PERCENT,
    WITHDRAWAL_FEE,
    ZERO,
)
from banksystem.enums import Currency, TransactionStatus, TransactionType
from banksystem.exceptions import BankError, ExchangeRateNotFoundError, InvalidDataError

if TYPE_CHECKING:
    from banksystem.accounts import Account

CREDIT_TYPES = (TransactionType.DEPOSIT, TransactionType.TRANSFER_IN, TransactionType.INTEREST)


@entity
class Transaction:
    """Операция по счёту."""

    account: Account
    kind: TransactionType
    amount: Decimal
    created_at: datetime
    status: TransactionStatus = TransactionStatus.COMPLETED
    description: str = ""

    def is_credit(self) -> bool:
        return self.kind in CREDIT_TYPES

    def signed_amount(self) -> Decimal:
        return self.amount if self.is_credit() else -self.amount

    def mark_reversed(self) -> None:
        self.status = TransactionStatus.REVERSED


@entity
class FeeSchedule:
    """Тарифы на комиссии."""

    transfer_fee_percent: Decimal = TRANSFER_FEE_PERCENT
    withdrawal_fee: Decimal = WITHDRAWAL_FEE
    monthly_fee: Decimal = MONTHLY_FEE
    free_transfer_limit: Decimal = FREE_TRANSFER_LIMIT

    def is_free_transfer(self, amount: Decimal) -> bool:
        return amount <= self.free_transfer_limit

    def transfer_fee(self, amount: Decimal) -> Decimal:
        if self.is_free_transfer(amount):
            return ZERO
        return (amount * self.transfer_fee_percent / PERCENT_BASE).quantize(CENT)

    def yearly_service_cost(self) -> Decimal:
        return self.monthly_fee * MONTHS_PER_YEAR


@entity
class ExchangeRate:
    """Курс обмена одной валюты на другую."""

    base: Currency
    quote: Currency
    rate: Decimal
    updated_at: datetime

    def convert(self, amount: Decimal) -> Decimal:
        return (amount * self.rate).quantize(CENT)

    def inverse(self) -> ExchangeRate:
        return ExchangeRate(base=self.quote, quote=self.base, rate=1 / self.rate, updated_at=self.updated_at)

    def is_stale(self, now: datetime) -> bool:
        return (now - self.updated_at).total_seconds() > STALE_RATE_HOURS * SECONDS_PER_HOUR


@entity
class CurrencyConverter:
    """Конвертер валют по сохранённым курсам."""

    rates: dict[tuple[Currency, Currency], ExchangeRate] = field(default_factory=dict)

    def add_rate(self, rate: ExchangeRate) -> None:
        if rate.rate <= ZERO:
            raise InvalidDataError("Курс должен быть положительным")
        self.rates[(rate.base, rate.quote)] = rate

    def has_rate(self, base: Currency, quote: Currency) -> bool:
        return (base, quote) in self.rates or (quote, base) in self.rates

    def convert(self, amount: Decimal, base: Currency, quote: Currency) -> Decimal:
        if base is quote:
            return amount
        if (base, quote) in self.rates:
            return self.rates[(base, quote)].convert(amount)
        if (quote, base) in self.rates:
            return self.rates[(quote, base)].inverse().convert(amount)
        raise ExchangeRateNotFoundError(f"Нет курса {base.value}/{quote.value}")


@entity
class Transfer:
    """Перевод между двумя счетами."""

    source: Account
    target: Account
    amount: Decimal
    created_at: datetime
    fee: Decimal = ZERO
    status: TransactionStatus = TransactionStatus.PENDING

    def total_debit(self) -> Decimal:
        return self.amount + self.fee

    def execute(self, schedule: FeeSchedule, converter: CurrencyConverter) -> None:
        if self.status is not TransactionStatus.PENDING or self.source is self.target:
            raise InvalidDataError("Перевод нельзя выполнить")
        self.fee = schedule.transfer_fee(self.amount)
        credited = converter.convert(self.amount, self.source.currency, self.target.currency)
        try:
            self.source.withdraw(self.total_debit(), self.created_at, TransactionType.TRANSFER_OUT, "перевод")
        except BankError:
            self.status = TransactionStatus.FAILED
            raise
        self.target.deposit(credited, self.created_at, TransactionType.TRANSFER_IN, "перевод")
        self.status = TransactionStatus.COMPLETED


@entity
class Ledger:
    """Книга учёта всех операций банка."""

    name: str
    entries: list[Transaction] = field(default_factory=list)

    def record(self, transaction: Transaction) -> None:
        self.entries.append(transaction)

    def entries_for(self, account: Account) -> list[Transaction]:
        return [entry for entry in self.entries if entry.account is account]

    def entries_on(self, day: date) -> list[Transaction]:
        return [entry for entry in self.entries if entry.created_at.date() == day]

    def total_volume(self) -> Decimal:
        return sum((entry.amount for entry in self.entries), ZERO)
