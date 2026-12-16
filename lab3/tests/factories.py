"""Фабрики тестовых объектов."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from banksystem.accounts import Account, CheckingAccount, SavingsAccount
from banksystem.bank import Bank
from banksystem.cards import Card, CardPin
from banksystem.enums import Currency
from banksystem.loans import CreditScore, LoanApplication, LoanProduct
from banksystem.people import Address, BranchManager, Customer, LoanOfficer, Passport, Teller
from banksystem.transactions import CurrencyConverter, ExchangeRate, FeeSchedule, Ledger

TODAY = date(2026, 1, 15)
NOW = datetime(2026, 1, 15, 10, 0)
PHONE = "+375291112233"
PIN = "1234"


def make_address() -> Address:
    return Address(street="ул. Ленина, 1", city="Минск", postal_code="220000", country="Беларусь")


def make_passport(valid_until: date = date(2035, 1, 1)) -> Passport:
    return Passport(number="AB1234567", issued_by="МВД", issued_on=date(2020, 1, 1), valid_until=valid_until)


def make_customer(customer_id: str = "C1", birth_year: int = 1990) -> Customer:
    return Customer(
        first_name="Анна",
        last_name=f"Иванова{customer_id}",
        birth_date=date(birth_year, 5, 20),
        phone=PHONE,
        email="anna@example.com",
        customer_id=customer_id,
        registered_on=date(2025, 1, 1),
        passport=make_passport(),
        address=make_address(),
    )


def make_account(
    customer: Customer | None = None, number: str = "ACC00001", currency: Currency = Currency.USD, balance: str = "1000"
) -> Account:
    owner = customer or make_customer()
    account = Account(number=number, owner=owner, currency=currency, opened_on=TODAY, balance=Decimal(balance))
    owner.add_account(account)
    return account


def make_savings(balance: str = "1200") -> SavingsAccount:
    owner = make_customer()
    account = SavingsAccount(
        number="SAV00001", owner=owner, currency=Currency.USD, opened_on=TODAY, balance=Decimal(balance)
    )
    owner.add_account(account)
    return account


def make_checking(overdraft: str = "500") -> CheckingAccount:
    owner = make_customer()
    return CheckingAccount(
        number="CHK00001",
        owner=owner,
        currency=Currency.USD,
        opened_on=TODAY,
        balance=Decimal("100"),
        overdraft_limit=Decimal(overdraft),
    )


def make_converter() -> CurrencyConverter:
    converter = CurrencyConverter()
    converter.add_rate(ExchangeRate(base=Currency.USD, quote=Currency.BYN, rate=Decimal("3"), updated_at=NOW))
    converter.add_rate(ExchangeRate(base=Currency.EUR, quote=Currency.USD, rate=Decimal("2"), updated_at=NOW))
    return converter


def make_teller() -> Teller:
    return Teller(
        first_name="Мария",
        last_name="Ким",
        birth_date=date(1999, 9, 9),
        phone=PHONE,
        email="maria@example.com",
        employee_id="E1",
        position="Кассир",
        monthly_salary=Decimal("1000"),
        hired_on=date(2024, 6, 1),
    )


def make_officer(limit: str = "50000") -> LoanOfficer:
    return LoanOfficer(
        first_name="Олег",
        last_name="Петров",
        birth_date=date(1985, 3, 3),
        phone=PHONE,
        email="oleg@example.com",
        employee_id="E2",
        position="Инспектор",
        monthly_salary=Decimal("2000"),
        hired_on=date(2015, 1, 1),
        approval_limit=Decimal(limit),
    )


def make_manager() -> BranchManager:
    return BranchManager(
        first_name="Павел",
        last_name="Орлов",
        birth_date=date(1980, 1, 1),
        phone=PHONE,
        email="pavel@example.com",
        employee_id="E3",
        position="Управляющий",
        monthly_salary=Decimal("3000"),
        hired_on=date(2010, 1, 1),
    )


def make_card(account: Account | None = None) -> Card:
    target = account or make_account()
    return Card(number="1234567812345678", holder=target.owner, account=target, expires_on=date(2030, 1, 1))


def make_pin(card: Card | None = None) -> CardPin:
    target = card or make_card()
    return CardPin(card=target, pin_hash=CardPin.hash_pin(PIN))


def make_product() -> LoanProduct:
    return LoanProduct(
        name="Потребительский",
        annual_rate=Decimal("12"),
        max_amount=Decimal("20000"),
        max_months=24,
        min_credit_score=600,
    )


def make_application(amount: str = "12000", months: int = 12) -> LoanApplication:
    return LoanApplication(
        customer=make_customer(), product=make_product(), amount=Decimal(amount), months=months, submitted_on=TODAY
    )


def make_score(score: int = 700, customer: Customer | None = None) -> CreditScore:
    return CreditScore(customer=customer or make_customer(), score=score, updated_on=TODAY)


def make_bank() -> Bank:
    return Bank(
        name="Первый банк",
        license_number="L-1",
        fees=FeeSchedule(),
        converter=make_converter(),
        ledger=Ledger(name="main"),
    )
