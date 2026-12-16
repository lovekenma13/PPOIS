from __future__ import annotations

import unittest
from decimal import Decimal

from banksystem.bank import DailyReport
from banksystem.branches import Branch
from banksystem.enums import Currency
from banksystem.exceptions import AccountNotFoundError, DuplicateRecordError, InsufficientFundsError
from tests import factories
from tests.factories import NOW, TODAY


class BankTests(unittest.TestCase):
    def setUp(self):
        self.bank = factories.make_bank()
        self.customer = factories.make_customer()
        self.bank.register_customer(self.customer)
        self.bank.open_account("C1", Currency.USD, "ACC00001", TODAY)
        self.bank.open_account("C1", Currency.BYN, "ACC00002", TODAY)

    def test_register_and_find_customer(self):
        self.assertIs(self.bank.find_customer("C1"), self.customer)
        with self.assertRaises(DuplicateRecordError):
            self.bank.register_customer(factories.make_customer("C1"))
        with self.assertRaises(AccountNotFoundError):
            self.bank.find_customer("NOPE")

    def test_open_account_links_owner(self):
        self.assertEqual(len(self.customer.accounts), 2)
        with self.assertRaises(DuplicateRecordError):
            self.bank.open_account("C1", Currency.USD, "ACC00001", TODAY)

    def test_find_account(self):
        self.assertEqual(self.bank.find_account("ACC00001").currency, Currency.USD)
        with self.assertRaises(AccountNotFoundError):
            self.bank.find_account("NOPE")

    def test_deposit_and_withdraw_are_recorded(self):
        self.bank.deposit("ACC00001", Decimal("500"), NOW)
        self.bank.withdraw("ACC00001", Decimal("100"), NOW)
        self.assertEqual(self.bank.find_account("ACC00001").balance, Decimal("400"))
        self.assertEqual(len(self.bank.ledger.entries), 2)

    def test_withdraw_requires_funds(self):
        with self.assertRaises(InsufficientFundsError):
            self.bank.withdraw("ACC00001", Decimal("1"), NOW)

    def test_transfer_between_currencies(self):
        self.bank.deposit("ACC00001", Decimal("1000"), NOW)
        transfer = self.bank.transfer("ACC00001", "ACC00002", Decimal("100"), NOW)
        self.assertEqual(transfer.fee, Decimal("0"))
        self.assertEqual(self.bank.find_account("ACC00002").balance, Decimal("300.00"))
        self.assertEqual(len(self.bank.ledger.entries), 3)

    def test_total_assets(self):
        self.bank.deposit("ACC00001", Decimal("100"), NOW)
        self.bank.deposit("ACC00002", Decimal("300"), NOW)
        self.assertEqual(self.bank.total_assets(Currency.USD), Decimal("200.00"))

    def test_branches_and_audit(self):
        self.bank.add_branch(Branch(code="B1", name="Центр", address=factories.make_address()))
        entry = self.bank.log("teller", "deposit", NOW, "100")
        self.assertEqual(len(self.bank.branches), 1)
        self.assertEqual(self.bank.audit_log, [entry])


class DailyReportTests(unittest.TestCase):
    def setUp(self):
        self.bank = factories.make_bank()
        self.bank.register_customer(factories.make_customer())
        self.bank.open_account("C1", Currency.USD, "ACC00001", TODAY)
        self.report = DailyReport(bank=self.bank, day=TODAY)

    def test_empty_report(self):
        self.assertEqual(self.report.transactions_count(), 0)
        self.assertIsNone(self.report.largest_transaction())

    def test_report_statistics(self):
        self.bank.deposit("ACC00001", Decimal("100"), NOW)
        self.bank.deposit("ACC00001", Decimal("300"), NOW)
        self.assertEqual(self.report.transactions_count(), 2)
        self.assertEqual(self.report.total_volume(), Decimal("400"))
        self.assertEqual(self.report.largest_transaction().amount, Decimal("300"))
