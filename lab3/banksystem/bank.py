"""Банк как агрегат предметной области и ежедневный отчёт."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.accounts import Account
from banksystem.base import entity
from banksystem.constants import ZERO
from banksystem.enums import Currency
from banksystem.exceptions import AccountNotFoundError, DuplicateRecordError
from banksystem.security import AuditEntry
from banksystem.transactions import CurrencyConverter, FeeSchedule, Ledger, Transaction, Transfer

if TYPE_CHECKING:
    from banksystem.branches import Branch
    from banksystem.people import Customer


@entity
class Bank:
    """Банк: клиенты, счета, отделения и журнал операций."""

    name: str
    license_number: str
    fees: FeeSchedule
    converter: CurrencyConverter
    ledger: Ledger
    customers: dict[str, Customer] = field(default_factory=dict)
    accounts: dict[str, Account] = field(default_factory=dict)
    branches: list[Branch] = field(default_factory=list)
    audit_log: list[AuditEntry] = field(default_factory=list)

    def register_customer(self, customer: Customer) -> None:
        if customer.customer_id in self.customers:
            raise DuplicateRecordError("Клиент с таким номером уже есть")
        self.customers[customer.customer_id] = customer

    def find_customer(self, customer_id: str) -> Customer:
        if customer_id not in self.customers:
            raise AccountNotFoundError("Клиент не найден")
        return self.customers[customer_id]

    def find_account(self, number: str) -> Account:
        if number not in self.accounts:
            raise AccountNotFoundError(f"Счёт {number} не найден")
        return self.accounts[number]

    def add_branch(self, branch: Branch) -> None:
        self.branches.append(branch)

    def open_account(self, customer_id: str, currency: Currency, number: str, today: date) -> Account:
        if number in self.accounts:
            raise DuplicateRecordError("Счёт с таким номером уже есть")
        customer = self.find_customer(customer_id)
        account = Account(number=number, owner=customer, currency=currency, opened_on=today)
        customer.add_account(account)
        self.accounts[number] = account
        return account

    def deposit(self, number: str, amount: Decimal, at: datetime) -> Transaction:
        transaction = self.find_account(number).deposit(amount, at)
        self.ledger.record(transaction)
        return transaction

    def withdraw(self, number: str, amount: Decimal, at: datetime) -> Transaction:
        transaction = self.find_account(number).withdraw(amount, at)
        self.ledger.record(transaction)
        return transaction

    def transfer(self, source_number: str, target_number: str, amount: Decimal, at: datetime) -> Transfer:
        source = self.find_account(source_number)
        target = self.find_account(target_number)
        transfer = Transfer(source=source, target=target, amount=amount, created_at=at)
        transfer.execute(self.fees, self.converter)
        self.ledger.record(source.transactions[-1])
        self.ledger.record(target.transactions[-1])
        return transfer

    def total_assets(self, currency: Currency) -> Decimal:
        converted = (self.converter.convert(item.balance, item.currency, currency) for item in self.accounts.values())
        return sum(converted, ZERO)

    def log(self, actor: str, action: str, at: datetime, details: str = "") -> AuditEntry:
        entry = AuditEntry(actor=actor, action=action, timestamp=at, details=details)
        self.audit_log.append(entry)
        return entry


@entity
class DailyReport:
    """Ежедневный отчёт банка."""

    bank: Bank
    day: date

    def entries(self) -> list[Transaction]:
        return self.bank.ledger.entries_on(self.day)

    def transactions_count(self) -> int:
        return len(self.entries())

    def total_volume(self) -> Decimal:
        return sum((entry.amount for entry in self.entries()), ZERO)

    def largest_transaction(self) -> Transaction | None:
        return max(self.entries(), key=lambda entry: entry.amount, default=None)
