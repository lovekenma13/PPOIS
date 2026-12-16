"""Контекст приложения и демонстрационные данные."""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from banksystem.bank import Bank
from banksystem.cards import Card, CardPin
from banksystem.deposits import DepositProduct
from banksystem.enums import Currency
from banksystem.loans import CreditScore, LoanProduct
from banksystem.people import Address, Customer, LoanOfficer, Passport, Teller
from banksystem.transactions import CurrencyConverter, ExchangeRate, FeeSchedule, Ledger

DEMO_PHONE = "+375291112233"
DEMO_PIN = "1234"
DEMO_CARD_NUMBER = "1234567812345678"
PASSPORT_VALIDITY = timedelta(days=3650)
CARD_VALIDITY = timedelta(days=1460)
GOOD_SCORE = 700
LOW_SCORE = 500
DEMO_SALARY = Decimal("1500")


@dataclass
class BankContext:
    """Все объекты, с которыми работает консольное меню."""

    bank: Bank
    teller: Teller
    officer: LoanOfficer
    loan_products: list
    deposit_products: list
    cards: dict
    pins: dict
    scores: dict
    loans: list = field(default_factory=list)
    deposits: list = field(default_factory=list)


def build_customer(customer_id: str, first_name: str, today: date) -> Customer:
    passport = Passport(
        number=f"AB{customer_id}", issued_by="МВД", issued_on=today, valid_until=today + PASSPORT_VALIDITY
    )
    return Customer(
        first_name=first_name,
        last_name="Демонстрационный",
        birth_date=date(1990, 5, 20),
        phone=DEMO_PHONE,
        email=f"{customer_id.lower()}@example.com",
        customer_id=customer_id,
        registered_on=today,
        passport=passport,
        address=Address(street="ул. Ленина, 1", city="Минск", postal_code="220000", country="Беларусь"),
    )


def _build_converter(now: datetime) -> CurrencyConverter:
    converter = CurrencyConverter()
    converter.add_rate(ExchangeRate(base=Currency.USD, quote=Currency.BYN, rate=Decimal("3.2"), updated_at=now))
    converter.add_rate(ExchangeRate(base=Currency.EUR, quote=Currency.USD, rate=Decimal("1.1"), updated_at=now))
    return converter


def _build_staff(today: date) -> tuple:
    common = {"birth_date": date(1985, 1, 1), "phone": DEMO_PHONE, "hired_on": today, "monthly_salary": DEMO_SALARY}
    teller = Teller(
        first_name="Мария", last_name="Ким", email="maria@example.com", employee_id="E1", position="Кассир", **common
    )
    officer = LoanOfficer(
        first_name="Олег",
        last_name="Петров",
        email="oleg@example.com",
        employee_id="E2",
        position="Инспектор",
        **common,
    )
    return teller, officer


def _build_products() -> tuple:
    loans = [
        LoanProduct(
            name="Потребительский",
            annual_rate=Decimal("12"),
            max_amount=Decimal("20000"),
            max_months=24,
            min_credit_score=600,
        ),
        LoanProduct(
            name="Ипотека", annual_rate=Decimal("8"), max_amount=Decimal("100000"), max_months=240, min_credit_score=650
        ),
    ]
    deposits = [
        DepositProduct(name="Накопительный", annual_rate=Decimal("5"), min_amount=Decimal("100"), term_months=12),
        DepositProduct(name="Срочный", annual_rate=Decimal("7"), min_amount=Decimal("1000"), term_months=24),
    ]
    return loans, deposits


def _seed_customers(bank: Bank, today: date, now: datetime) -> Card:
    first = build_customer("C1", "Анна", today)
    second = build_customer("C2", "Борис", today)
    for customer in (first, second):
        bank.register_customer(customer)
    account = bank.open_account("C1", Currency.USD, "ACC000001", today)
    bank.open_account("C2", Currency.BYN, "ACC000002", today)
    bank.deposit("ACC000001", Decimal("1000"), now)
    bank.deposit("ACC000002", Decimal("500"), now)
    return Card(number=DEMO_CARD_NUMBER, holder=first, account=account, expires_on=today + CARD_VALIDITY)


def _build_bank(now: datetime) -> Bank:
    return Bank(
        name="Первый банк",
        license_number="L-001",
        fees=FeeSchedule(),
        converter=_build_converter(now),
        ledger=Ledger(name="main"),
    )


def _build_scores(bank: Bank, today: date) -> dict:
    return {
        "C1": CreditScore(customer=bank.find_customer("C1"), score=GOOD_SCORE, updated_on=today),
        "C2": CreditScore(customer=bank.find_customer("C2"), score=LOW_SCORE, updated_on=today),
    }


def build_demo_context(now: datetime) -> BankContext:
    today = now.date()
    bank = _build_bank(now)
    card = _seed_customers(bank, today, now)
    teller, officer = _build_staff(today)
    loan_products, deposit_products = _build_products()
    pin = CardPin(card=card, pin_hash=CardPin.hash_pin(DEMO_PIN))
    return BankContext(
        bank=bank,
        teller=teller,
        officer=officer,
        loan_products=loan_products,
        deposit_products=deposit_products,
        cards={card.number: card},
        pins={card.number: pin},
        scores=_build_scores(bank, today),
    )
