from __future__ import annotations

import unittest
from datetime import timedelta
from decimal import Decimal

from banksystem.enums import Currency, TransactionStatus, TransactionType
from banksystem.exceptions import ExchangeRateNotFoundError, InsufficientFundsError, InvalidDataError
from banksystem.transactions import CurrencyConverter, ExchangeRate, FeeSchedule, Ledger, Transfer
from tests import factories
from tests.factories import NOW


class TransactionTests(unittest.TestCase):
    def test_credit_and_signed_amount(self):
        account = factories.make_account()
        credit = account.deposit(Decimal("10"), NOW)
        debit = account.withdraw(Decimal("4"), NOW)
        self.assertTrue(credit.is_credit())
        self.assertEqual(credit.signed_amount(), Decimal("10"))
        self.assertEqual(debit.signed_amount(), Decimal("-4"))

    def test_mark_reversed(self):
        transaction = factories.make_account().deposit(Decimal("10"), NOW)
        transaction.mark_reversed()
        self.assertIs(transaction.status, TransactionStatus.REVERSED)


class FeeScheduleTests(unittest.TestCase):
    def setUp(self):
        self.fees = FeeSchedule()

    def test_small_transfers_are_free(self):
        self.assertTrue(self.fees.is_free_transfer(Decimal("100")))
        self.assertEqual(self.fees.transfer_fee(Decimal("50")), Decimal("0"))

    def test_fee_for_large_transfer(self):
        self.assertEqual(self.fees.transfer_fee(Decimal("1000")), Decimal("5.00"))

    def test_yearly_cost(self):
        self.assertEqual(self.fees.yearly_service_cost(), Decimal("24"))


class ExchangeRateTests(unittest.TestCase):
    def setUp(self):
        self.rate = ExchangeRate(base=Currency.USD, quote=Currency.BYN, rate=Decimal("3"), updated_at=NOW)

    def test_convert_and_inverse(self):
        self.assertEqual(self.rate.convert(Decimal("10")), Decimal("30.00"))
        self.assertEqual(self.rate.inverse().convert(Decimal("30")), Decimal("10.00"))

    def test_staleness(self):
        self.assertFalse(self.rate.is_stale(NOW + timedelta(hours=1)))
        self.assertTrue(self.rate.is_stale(NOW + timedelta(days=2)))


class CurrencyConverterTests(unittest.TestCase):
    def setUp(self):
        self.converter = factories.make_converter()

    def test_conversions(self):
        self.assertEqual(self.converter.convert(Decimal("5"), Currency.USD, Currency.USD), Decimal("5"))
        self.assertEqual(self.converter.convert(Decimal("5"), Currency.USD, Currency.BYN), Decimal("15.00"))
        self.assertEqual(self.converter.convert(Decimal("6"), Currency.USD, Currency.EUR), Decimal("3.00"))

    def test_missing_rate(self):
        self.assertFalse(self.converter.has_rate(Currency.EUR, Currency.BYN))
        with self.assertRaises(ExchangeRateNotFoundError):
            self.converter.convert(Decimal("1"), Currency.EUR, Currency.BYN)

    def test_invalid_rate_is_rejected(self):
        bad = ExchangeRate(base=Currency.USD, quote=Currency.EUR, rate=Decimal("0"), updated_at=NOW)
        with self.assertRaises(InvalidDataError):
            CurrencyConverter().add_rate(bad)


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.source = factories.make_account(number="SRC00001", balance="2000")
        self.target = factories.make_account(number="DST00001", currency=Currency.BYN, balance="0")
        self.fees = FeeSchedule()
        self.converter = factories.make_converter()

    def make_transfer(self, amount: str) -> Transfer:
        return Transfer(source=self.source, target=self.target, amount=Decimal(amount), created_at=NOW)

    def test_execute_converts_and_charges_fee(self):
        transfer = self.make_transfer("1000")
        transfer.execute(self.fees, self.converter)
        self.assertEqual(transfer.fee, Decimal("5.00"))
        self.assertEqual(transfer.total_debit(), Decimal("1005.00"))
        self.assertEqual(self.source.balance, Decimal("995.00"))
        self.assertEqual(self.target.balance, Decimal("3000.00"))
        self.assertIs(transfer.status, TransactionStatus.COMPLETED)
        self.assertEqual(self.source.transactions[-1].kind, TransactionType.TRANSFER_OUT)

    def test_failed_transfer_is_marked(self):
        transfer = self.make_transfer("5000")
        with self.assertRaises(InsufficientFundsError):
            transfer.execute(self.fees, self.converter)
        self.assertIs(transfer.status, TransactionStatus.FAILED)

    def test_cannot_execute_twice_or_to_same_account(self):
        transfer = self.make_transfer("10")
        transfer.execute(self.fees, self.converter)
        with self.assertRaises(InvalidDataError):
            transfer.execute(self.fees, self.converter)
        same = Transfer(source=self.source, target=self.source, amount=Decimal("1"), created_at=NOW)
        with self.assertRaises(InvalidDataError):
            same.execute(self.fees, self.converter)


class LedgerTests(unittest.TestCase):
    def test_queries(self):
        account = factories.make_account()
        other = factories.make_account(number="ACC00002")
        ledger = Ledger(name="main")
        ledger.record(account.deposit(Decimal("10"), NOW))
        ledger.record(other.deposit(Decimal("5"), NOW + timedelta(days=1)))
        self.assertEqual(len(ledger.entries_for(account)), 1)
        self.assertEqual(len(ledger.entries_on(NOW.date())), 1)
        self.assertEqual(ledger.total_volume(), Decimal("15"))
