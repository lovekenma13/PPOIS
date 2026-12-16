"""Счета, лимиты, выписки, блокировки и цели накоплений."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import (
    CENT,
    DEFAULT_DAILY_LIMIT,
    DEFAULT_PER_OPERATION_LIMIT,
    DEFAULT_SAVINGS_RATE,
    MIN_ACCOUNT_NUMBER_LENGTH,
    MONTHS_PER_YEAR,
    PERCENT_BASE,
    ZERO,
)
from banksystem.enums import AccountStatus, Currency, TransactionType
from banksystem.exceptions import (
    AccountStatusError,
    DuplicateRecordError,
    InsufficientFundsError,
    InvalidDataError,
    LimitExceededError,
)
from banksystem.transactions import Transaction

if TYPE_CHECKING:
    from banksystem.people import Customer, Employee


@entity
class Account:
    """Банковский счёт клиента."""

    number: str
    owner: Customer
    currency: Currency
    opened_on: date
    balance: Decimal = ZERO
    status: AccountStatus = AccountStatus.ACTIVE
    transactions: list[Transaction] = field(default_factory=list)
    holds: list[AccountHold] = field(default_factory=list)

    def ensure_active(self) -> None:
        if self.status is not AccountStatus.ACTIVE:
            raise AccountStatusError(f"Счёт {self.number} неактивен")

    def blocked_amount(self) -> Decimal:
        return sum((hold.amount for hold in self.holds if not hold.released), ZERO)

    def available_balance(self) -> Decimal:
        return self.balance - self.blocked_amount()

    def place_hold(self, hold: AccountHold) -> None:
        if hold.account is not self:
            raise InvalidDataError("Блокировка относится к другому счёту")
        self.holds.append(hold)

    def deposit(
        self, amount: Decimal, at: datetime, kind: TransactionType = TransactionType.DEPOSIT, description: str = ""
    ) -> Transaction:
        self.ensure_active()
        if amount <= ZERO:
            raise InvalidDataError("Сумма должна быть положительной")
        self.balance += amount
        return self._record(kind, amount, at, description)

    def withdraw(
        self, amount: Decimal, at: datetime, kind: TransactionType = TransactionType.WITHDRAWAL, description: str = ""
    ) -> Transaction:
        self.ensure_active()
        if amount <= ZERO:
            raise InvalidDataError("Сумма должна быть положительной")
        if amount > self.available_balance():
            raise InsufficientFundsError(f"Недостаточно средств на счёте {self.number}")
        self.balance -= amount
        return self._record(kind, amount, at, description)

    def freeze(self) -> None:
        self.status = AccountStatus.FROZEN

    def close(self) -> None:
        if self.balance != ZERO:
            raise AccountStatusError("Нельзя закрыть счёт с ненулевым остатком")
        self.status = AccountStatus.CLOSED

    def _record(self, kind: TransactionType, amount: Decimal, at: datetime, description: str) -> Transaction:
        transaction = Transaction(account=self, kind=kind, amount=amount, created_at=at, description=description)
        self.transactions.append(transaction)
        return transaction


@entity
class SavingsAccount(Account):
    """Накопительный счёт с процентами."""

    interest_rate: Decimal = DEFAULT_SAVINGS_RATE

    def monthly_interest(self) -> Decimal:
        return (self.balance * self.interest_rate / PERCENT_BASE / MONTHS_PER_YEAR).quantize(CENT)

    def accrue_monthly_interest(self, at: datetime) -> Decimal:
        interest = self.monthly_interest()
        if interest > ZERO:
            self.deposit(interest, at, TransactionType.INTEREST, "проценты")
        return interest

    def projected_balance(self, months: int) -> Decimal:
        monthly_rate = self.interest_rate / PERCENT_BASE / MONTHS_PER_YEAR
        return (self.balance * (1 + monthly_rate) ** months).quantize(CENT)


@entity
class CheckingAccount(Account):
    """Расчётный счёт с овердрафтом."""

    overdraft_limit: Decimal = ZERO

    def available_balance(self) -> Decimal:
        return super().available_balance() + self.overdraft_limit

    def overdraft_used(self) -> Decimal:
        return max(ZERO, -self.balance)


@entity
class JointAccount(Account):
    """Совместный счёт нескольких клиентов."""

    co_owners: list[Customer] = field(default_factory=list)

    def add_co_owner(self, customer: Customer) -> None:
        if self.is_owner(customer):
            raise DuplicateRecordError("Клиент уже владеет счётом")
        self.co_owners.append(customer)

    def is_owner(self, customer: Customer) -> bool:
        return customer is self.owner or customer in self.co_owners


@entity
class TransactionLimit:
    """Лимиты операций по счёту."""

    account: Account
    per_operation_limit: Decimal = DEFAULT_PER_OPERATION_LIMIT
    daily_limit: Decimal = DEFAULT_DAILY_LIMIT
    spent_today: Decimal = ZERO

    def check(self, amount: Decimal) -> None:
        if amount > self.per_operation_limit:
            raise LimitExceededError("Превышен лимит одной операции")
        if self.spent_today + amount > self.daily_limit:
            raise LimitExceededError("Превышен дневной лимит")

    def register(self, amount: Decimal) -> None:
        self.check(amount)
        self.spent_today += amount

    def reset_day(self) -> None:
        self.spent_today = ZERO


@entity
class Statement:
    """Выписка по счёту за период."""

    account: Account
    period_start: date
    period_end: date

    def entries(self) -> list[Transaction]:
        return [
            item for item in self.account.transactions if self.period_start <= item.created_at.date() <= self.period_end
        ]

    def total_credits(self) -> Decimal:
        return sum((item.amount for item in self.entries() if item.is_credit()), ZERO)

    def total_debits(self) -> Decimal:
        return sum((item.amount for item in self.entries() if not item.is_credit()), ZERO)

    def net_change(self) -> Decimal:
        return self.total_credits() - self.total_debits()


@entity
class AccountHold:
    """Блокировка части средств на счёте."""

    account: Account
    amount: Decimal
    reason: str
    placed_on: date
    released: bool = False

    def release(self) -> None:
        if self.released:
            raise InvalidDataError("Блокировка уже снята")
        self.released = True

    def is_active(self) -> bool:
        return not self.released


@entity
class SavingsGoal:
    """Цель накоплений на счёте."""

    account: Account
    name: str
    target_amount: Decimal
    deadline: date

    def remaining(self) -> Decimal:
        return max(ZERO, self.target_amount - self.account.balance)

    def is_reached(self) -> bool:
        return self.account.balance >= self.target_amount

    def progress_percent(self) -> Decimal:
        return min(Decimal(PERCENT_BASE), self.account.balance * PERCENT_BASE / self.target_amount)

    def days_left(self, today: date) -> int:
        return max(0, (self.deadline - today).days)


@entity
class AccountOpeningRequest:
    """Заявка на открытие нового счёта."""

    customer: Customer
    currency: Currency
    requested_on: date
    approved: bool = False
    approved_by: Employee | None = None

    def approve(self, employee: Employee, number: str) -> Account:
        if self.approved:
            raise DuplicateRecordError("Заявка уже одобрена")
        if len(number) < MIN_ACCOUNT_NUMBER_LENGTH:
            raise InvalidDataError("Слишком короткий номер счёта")
        account = Account(number=number, owner=self.customer, currency=self.currency, opened_on=self.requested_on)
        self.customer.add_account(account)
        self.approved = True
        self.approved_by = employee
        return account

    def describe(self) -> str:
        return f"{self.customer.full_name()}: счёт в {self.currency.value} от {self.requested_on}"
