"""Вклады и правила начисления процентов."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import (
    CENT,
    DAYS_PER_MONTH,
    DEFAULT_COMPOUNDING_PER_YEAR,
    EARLY_CLOSURE_PENALTY_PERCENT,
    MONTHS_PER_YEAR,
    PERCENT_BASE,
    ZERO,
)
from banksystem.exceptions import DepositTermError, InvalidDataError

if TYPE_CHECKING:
    from banksystem.people import Customer


@entity
class DepositProduct:
    """Вклад как продукт банка."""

    name: str
    annual_rate: Decimal
    min_amount: Decimal
    term_months: int

    def is_amount_allowed(self, amount: Decimal) -> bool:
        return amount >= self.min_amount

    def projected_interest(self, amount: Decimal) -> Decimal:
        years = Decimal(self.term_months) / MONTHS_PER_YEAR
        return (amount * self.annual_rate / PERCENT_BASE * years).quantize(CENT)


@entity
class InterestPolicy:
    """Правила начисления процентов и штрафов по вкладам."""

    early_closure_penalty_percent: Decimal = EARLY_CLOSURE_PENALTY_PERCENT
    minimum_balance: Decimal = ZERO
    compounding_per_year: int = DEFAULT_COMPOUNDING_PER_YEAR

    def penalty(self, amount: Decimal) -> Decimal:
        return (amount * self.early_closure_penalty_percent / PERCENT_BASE).quantize(CENT)

    def meets_minimum(self, balance: Decimal) -> bool:
        return balance >= self.minimum_balance

    def compound(self, amount: Decimal, annual_rate: Decimal, years: int) -> Decimal:
        periods = self.compounding_per_year
        growth = (1 + annual_rate / PERCENT_BASE / periods) ** (periods * years)
        return (amount * growth).quantize(CENT)


@entity
class Deposit:
    """Вклад клиента."""

    owner: Customer
    product: DepositProduct
    amount: Decimal
    opened_on: date
    closed: bool = False

    def matures_on(self) -> date:
        return self.opened_on + timedelta(days=self.product.term_months * DAYS_PER_MONTH)

    def is_mature(self, today: date) -> bool:
        return today >= self.matures_on()

    def interest_at_maturity(self) -> Decimal:
        return self.product.projected_interest(self.amount)

    def payout(self, today: date) -> Decimal:
        if self.closed or not self.is_mature(today):
            raise DepositTermError("Срок вклада ещё не истёк")
        self.closed = True
        return self.amount + self.interest_at_maturity()

    def close_early(self, policy: InterestPolicy) -> Decimal:
        if self.closed:
            raise InvalidDataError("Вклад уже закрыт")
        self.closed = True
        return self.amount - policy.penalty(self.amount)
