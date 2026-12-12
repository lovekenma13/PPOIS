"""Финансы клуба: платежи, счета, возвраты, зарплаты, бюджет."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import INCOME_TAX_PERCENT, LATE_FEE_PERCENT, PERCENT_BASE, ZERO
from sportsclub.enums import PaymentMethod, PaymentStatus
from sportsclub.exceptions import InvalidMemberDataError, PaymentDeclinedError

if TYPE_CHECKING:
    from sportsclub.people import Manager, Member, Staff


@entity
class Payment:
    """Платёж члена клуба."""

    member: Member
    amount: Decimal
    method: PaymentMethod
    status: PaymentStatus = PaymentStatus.PENDING
    paid_at: datetime | None = None

    def process(self, at: datetime) -> None:
        if self.status is not PaymentStatus.PENDING:
            raise PaymentDeclinedError("Платёж уже обработан")
        if self.method is PaymentMethod.WALLET:
            self.member.withdraw(self.amount)
        self.status = PaymentStatus.COMPLETED
        self.paid_at = at

    def decline(self) -> None:
        self.status = PaymentStatus.DECLINED

    def is_refundable(self) -> bool:
        return self.status is PaymentStatus.COMPLETED

    def mark_refunded(self) -> None:
        self.status = PaymentStatus.REFUNDED


@entity
class InvoiceItem:
    """Строка счёта."""

    description: str
    quantity: int
    unit_price: Decimal

    def total(self) -> Decimal:
        return self.unit_price * self.quantity


@entity
class Invoice:
    """Счёт на оплату услуг."""

    member: Member
    issued_on: date
    due_on: date
    items: list[InvoiceItem] = field(default_factory=list)
    paid: bool = False

    def add_item(self, item: InvoiceItem) -> None:
        if item.quantity <= 0:
            raise InvalidMemberDataError("Количество должно быть положительным")
        self.items.append(item)

    def total(self) -> Decimal:
        return sum((item.total() for item in self.items), ZERO)

    def is_overdue(self, today: date) -> bool:
        return not self.paid and today > self.due_on

    def late_fee(self, today: date) -> Decimal:
        return self.total() * LATE_FEE_PERCENT / PERCENT_BASE if self.is_overdue(today) else ZERO

    def pay(self, payment: Payment, today: date) -> None:
        if payment.amount < self.total() + self.late_fee(today):
            raise PaymentDeclinedError("Сумма платежа меньше суммы счёта")
        self.paid = True


@entity
class Refund:
    """Возврат средств по платежу."""

    payment: Payment
    amount: Decimal
    reason: str
    approved_by: Manager | None = None

    def validate(self) -> None:
        if not self.payment.is_refundable() or self.amount > self.payment.amount:
            raise PaymentDeclinedError("Возврат невозможен")

    def approve(self, manager: Manager) -> None:
        self.validate()
        self.approved_by = manager

    def apply(self) -> None:
        if self.approved_by is None:
            raise PaymentDeclinedError("Возврат не согласован менеджером")
        self.payment.member.deposit(self.amount)
        self.payment.mark_refunded()


@entity
class PayrollRecord:
    """Расчётная ведомость сотрудника."""

    staff: Staff
    period_start: date
    bonus: Decimal = ZERO
    penalty: Decimal = ZERO

    def gross(self) -> Decimal:
        return self.staff.monthly_salary + self.bonus - self.penalty

    def tax(self) -> Decimal:
        return self.gross() * INCOME_TAX_PERCENT / PERCENT_BASE

    def net(self) -> Decimal:
        return self.gross() - self.tax()


@entity
class Budget:
    """Бюджет клуба за период."""

    name: str
    income: Decimal = ZERO
    expenses: Decimal = ZERO
    reserve: Decimal = ZERO

    def register_income(self, amount: Decimal) -> None:
        if amount <= ZERO:
            raise InvalidMemberDataError("Доход должен быть положительным")
        self.income += amount

    def register_expense(self, amount: Decimal) -> None:
        if amount <= ZERO:
            raise InvalidMemberDataError("Расход должен быть положительным")
        self.expenses += amount

    def balance(self) -> Decimal:
        return self.income - self.expenses + self.reserve

    def is_deficit(self) -> bool:
        return self.balance() < ZERO
