"""Кредиты: продукты, заявки, графики платежей, рейтинг, залог."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import (
    CENT,
    DAYS_PER_MONTH,
    FAIR_CREDIT_SCORE,
    GOOD_CREDIT_SCORE,
    LATE_PENALTY_PERCENT_PER_DAY,
    MAX_CREDIT_SCORE,
    MAX_LOAN_TO_VALUE_PERCENT,
    MIN_CREDIT_SCORE,
    MONTHS_PER_YEAR,
    PERCENT_BASE,
    ZERO,
)
from banksystem.enums import LoanStatus, RiskLevel
from banksystem.exceptions import InvalidDataError, LoanRejectedError

if TYPE_CHECKING:
    from banksystem.accounts import Account
    from banksystem.people import Customer, LoanOfficer


@entity
class LoanProduct:
    """Кредитный продукт банка."""

    name: str
    annual_rate: Decimal
    max_amount: Decimal
    max_months: int
    min_credit_score: int

    def monthly_payment(self, amount: Decimal, months: int) -> Decimal:
        monthly_rate = self.annual_rate / PERCENT_BASE / MONTHS_PER_YEAR
        if monthly_rate == ZERO:
            return (amount / months).quantize(CENT)
        factor = (1 + monthly_rate) ** months
        return (amount * monthly_rate * factor / (factor - 1)).quantize(CENT)

    def total_overpayment(self, amount: Decimal, months: int) -> Decimal:
        return self.monthly_payment(amount, months) * months - amount

    def is_available_for(self, score: CreditScore) -> bool:
        return score.score >= self.min_credit_score


@entity
class CreditScore:
    """Кредитный рейтинг клиента."""

    customer: Customer
    score: int
    updated_on: date

    def rating(self) -> RiskLevel:
        if self.score >= GOOD_CREDIT_SCORE:
            return RiskLevel.LOW
        if self.score >= FAIR_CREDIT_SCORE:
            return RiskLevel.MEDIUM
        return RiskLevel.HIGH

    def adjust(self, delta: int, day: date) -> int:
        self.score = max(MIN_CREDIT_SCORE, min(MAX_CREDIT_SCORE, self.score + delta))
        self.updated_on = day
        return self.score

    def is_good(self) -> bool:
        return self.rating() is RiskLevel.LOW


@entity
class LoanApplication:
    """Заявка на кредит."""

    customer: Customer
    product: LoanProduct
    amount: Decimal
    months: int
    submitted_on: date
    status: LoanStatus = LoanStatus.PENDING
    reviewed_by: LoanOfficer | None = None
    reason: str = ""

    def validate(self) -> None:
        if self.amount <= ZERO or self.amount > self.product.max_amount:
            raise LoanRejectedError("Сумма вне пределов продукта")
        if self.months <= 0 or self.months > self.product.max_months:
            raise LoanRejectedError("Срок вне пределов продукта")

    def monthly_payment(self) -> Decimal:
        return self.product.monthly_payment(self.amount, self.months)

    def approve(self, officer: LoanOfficer) -> None:
        self.status = LoanStatus.APPROVED
        self.reviewed_by = officer

    def reject(self, officer: LoanOfficer, reason: str) -> None:
        self.status = LoanStatus.REJECTED
        self.reviewed_by = officer
        self.reason = reason


@entity
class Installment:
    """Платёж графика погашения."""

    number: int
    due_date: date
    amount: Decimal
    paid: bool = False

    def overdue_days(self, today: date) -> int:
        return max(0, (today - self.due_date).days) if not self.paid else 0

    def is_overdue(self, today: date) -> bool:
        return self.overdue_days(today) > 0

    def penalty(self, today: date) -> Decimal:
        days = self.overdue_days(today)
        return (self.amount * LATE_PENALTY_PERCENT_PER_DAY * days / PERCENT_BASE).quantize(CENT)

    def mark_paid(self) -> None:
        self.paid = True


@entity
class LoanPayment:
    """Совершённый платёж по кредиту."""

    installment_number: int
    amount: Decimal
    paid_on: date
    penalty: Decimal = ZERO

    def total(self) -> Decimal:
        return self.amount + self.penalty

    def was_late(self) -> bool:
        return self.penalty > ZERO


@entity
class Loan:
    """Выданный кредит с графиком платежей."""

    application: LoanApplication
    issued_on: date
    outstanding: Decimal
    installments: list[Installment] = field(default_factory=list)
    payments: list[LoanPayment] = field(default_factory=list)

    @staticmethod
    def issue(application: LoanApplication, issued_on: date) -> Loan:
        if application.status is not LoanStatus.APPROVED:
            raise LoanRejectedError("Заявка не одобрена")
        payment = application.monthly_payment()
        schedule = [
            Installment(number=index, due_date=issued_on + timedelta(days=DAYS_PER_MONTH * index), amount=payment)
            for index in range(1, application.months + 1)
        ]
        total = payment * application.months
        return Loan(application=application, issued_on=issued_on, outstanding=total, installments=schedule)

    def next_installment(self) -> Installment | None:
        return next((item for item in self.installments if not item.paid), None)

    def pay_next(self, account: Account, at: datetime) -> LoanPayment:
        installment = self.next_installment()
        if installment is None:
            raise InvalidDataError("Кредит уже погашен")
        penalty = installment.penalty(at.date())
        account.withdraw(installment.amount + penalty, at)
        installment.mark_paid()
        self.outstanding -= installment.amount
        payment = LoanPayment(
            installment_number=installment.number, amount=installment.amount, paid_on=at.date(), penalty=penalty
        )
        self.payments.append(payment)
        return payment

    def is_paid(self) -> bool:
        return all(item.paid for item in self.installments)

    def progress_percent(self) -> Decimal:
        paid = sum(1 for item in self.installments if item.paid)
        return Decimal(paid * PERCENT_BASE) / len(self.installments)


@entity
class Collateral:
    """Залог по кредиту."""

    description: str
    value: Decimal
    owner: Customer

    def loan_to_value_percent(self, amount: Decimal) -> Decimal:
        if self.value <= ZERO:
            raise InvalidDataError("Стоимость залога должна быть положительной")
        return amount * PERCENT_BASE / self.value

    def covers(self, amount: Decimal) -> bool:
        return self.loan_to_value_percent(amount) <= MAX_LOAN_TO_VALUE_PERCENT
