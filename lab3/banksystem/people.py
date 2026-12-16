"""Люди банка: клиенты и сотрудники."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import (
    ADULT_AGE,
    DAYS_PER_YEAR,
    DEFAULT_APPROVAL_LIMIT,
    DEFAULT_CASH_LIMIT,
    MIN_PHONE_LENGTH,
    PERCENT_BASE,
    PREMIUM_BALANCE,
    SENIOR_YEARS,
    VIP_BALANCE,
    ZERO,
)
from banksystem.enums import Currency, CustomerSegment, LoanStatus
from banksystem.exceptions import InvalidDataError, LimitExceededError

if TYPE_CHECKING:
    from banksystem.accounts import Account
    from banksystem.loans import CreditScore, LoanApplication
    from banksystem.transactions import CurrencyConverter, Transaction


@entity
class Person:
    """Человек: общие данные клиентов и сотрудников."""

    first_name: str
    last_name: str
    birth_date: date
    phone: str
    email: str

    def full_name(self) -> str:
        return f"{self.last_name} {self.first_name}"

    def age_on(self, today: date) -> int:
        birthday_passed = (today.month, today.day) >= (self.birth_date.month, self.birth_date.day)
        return today.year - self.birth_date.year - (0 if birthday_passed else 1)

    def is_adult(self, today: date) -> bool:
        return self.age_on(today) >= ADULT_AGE

    def update_contact(self, phone: str, email: str) -> None:
        if "@" not in email or len(phone) < MIN_PHONE_LENGTH:
            raise InvalidDataError("Некорректные контактные данные")
        self.phone = phone
        self.email = email


@entity
class Address:
    """Почтовый адрес."""

    street: str
    city: str
    postal_code: str
    country: str

    def full_address(self) -> str:
        return f"{self.street}, {self.city}, {self.postal_code}, {self.country}"

    def is_same_city(self, other: Address) -> bool:
        return self.city.lower() == other.city.lower() and self.country == other.country


@entity
class Passport:
    """Паспорт клиента."""

    number: str
    issued_by: str
    issued_on: date
    valid_until: date

    def is_valid_on(self, day: date) -> bool:
        return self.issued_on <= day <= self.valid_until

    def days_left(self, day: date) -> int:
        return max(0, (self.valid_until - day).days)


@entity
class Customer(Person):
    """Клиент банка со счетами и сегментом обслуживания."""

    customer_id: str
    registered_on: date
    passport: Passport
    address: Address
    segment: CustomerSegment = CustomerSegment.STANDARD
    accounts: list[Account] = field(default_factory=list)

    def add_account(self, account: Account) -> None:
        if account.owner is not self:
            raise InvalidDataError("Счёт принадлежит другому клиенту")
        self.accounts.append(account)

    def find_account(self, number: str) -> Account | None:
        return next((account for account in self.accounts if account.number == number), None)

    def has_valid_passport(self, today: date) -> bool:
        return self.passport.is_valid_on(today)

    def total_balance(self, currency: Currency, converter: CurrencyConverter) -> Decimal:
        converted = (converter.convert(item.balance, item.currency, currency) for item in self.accounts)
        return sum(converted, ZERO)

    def refresh_segment(self, currency: Currency, converter: CurrencyConverter) -> CustomerSegment:
        total = self.total_balance(currency, converter)
        if total >= VIP_BALANCE:
            self.segment = CustomerSegment.VIP
        elif total >= PREMIUM_BALANCE:
            self.segment = CustomerSegment.PREMIUM
        else:
            self.segment = CustomerSegment.STANDARD
        return self.segment


@entity
class Employee(Person):
    """Сотрудник банка."""

    employee_id: str
    position: str
    monthly_salary: Decimal
    hired_on: date

    def years_of_service(self, today: date) -> int:
        return (today - self.hired_on).days // DAYS_PER_YEAR

    def is_senior(self, today: date) -> bool:
        return self.years_of_service(today) >= SENIOR_YEARS

    def give_raise(self, percent: int) -> Decimal:
        if percent <= 0:
            raise InvalidDataError("Процент повышения должен быть положительным")
        self.monthly_salary += self.monthly_salary * percent / PERCENT_BASE
        return self.monthly_salary


@entity
class Teller(Employee):
    """Кассир: принимает и выдаёт наличные."""

    window_number: int = 1
    cash_limit: Decimal = DEFAULT_CASH_LIMIT

    def ensure_within_limit(self, amount: Decimal) -> None:
        if amount > self.cash_limit:
            raise LimitExceededError("Сумма превышает лимит кассира")

    def process_deposit(self, account: Account, amount: Decimal, at: datetime) -> Transaction:
        self.ensure_within_limit(amount)
        return account.deposit(amount, at)

    def process_withdrawal(self, account: Account, amount: Decimal, at: datetime) -> Transaction:
        self.ensure_within_limit(amount)
        return account.withdraw(amount, at)


@entity
class LoanOfficer(Employee):
    """Кредитный инспектор: рассматривает заявки."""

    approval_limit: Decimal = DEFAULT_APPROVAL_LIMIT
    assigned: list[LoanApplication] = field(default_factory=list)

    def assign(self, application: LoanApplication) -> None:
        self.assigned.append(application)

    def can_approve(self, application: LoanApplication) -> bool:
        return application.amount <= self.approval_limit

    def review(self, application: LoanApplication, score: CreditScore) -> LoanStatus:
        application.validate()
        if not application.product.is_available_for(score):
            application.reject(self, "Низкий кредитный рейтинг")
        elif not self.can_approve(application):
            application.reject(self, "Сумма выше лимита инспектора")
        else:
            application.approve(self)
        return application.status


@entity
class BranchManager(Employee):
    """Управляющий отделением."""

    subordinates: list[Employee] = field(default_factory=list)

    def assign_employee(self, employee: Employee) -> None:
        if employee in self.subordinates:
            raise InvalidDataError("Сотрудник уже в подчинении")
        self.subordinates.append(employee)

    def dismiss_employee(self, employee: Employee) -> None:
        if employee not in self.subordinates:
            raise InvalidDataError("Сотрудник не в подчинении")
        self.subordinates.remove(employee)

    def team_payroll(self) -> Decimal:
        return sum((employee.monthly_salary for employee in self.subordinates), ZERO)


@entity
class Beneficiary:
    """Получатель платежа."""

    name: str
    account_number: str
    relation: str

    def is_valid(self) -> bool:
        return bool(self.name.strip()) and bool(self.account_number.strip())

    def describe(self) -> str:
        return f"{self.name} ({self.relation}): {self.account_number}"
