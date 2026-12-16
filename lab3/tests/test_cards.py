from __future__ import annotations

import unittest
from datetime import date, timedelta
from decimal import Decimal

from banksystem.cards import Atm, CardPin, CreditCard
from banksystem.enums import CardStatus
from banksystem.exceptions import (
    AtmOutOfCashError,
    CardBlockedError,
    InsufficientFundsError,
    InvalidDataError,
    InvalidPinError,
)
from tests import factories
from tests.factories import NOW, PIN, TODAY


class CardTests(unittest.TestCase):
    def setUp(self):
        self.card = factories.make_card()

    def test_validity_and_masking(self):
        self.assertTrue(self.card.is_valid_on(TODAY))
        self.assertFalse(self.card.is_valid_on(date(2031, 1, 1)))
        self.assertEqual(self.card.masked_number(), "************5678")

    def test_block_and_unblock(self):
        self.card.block()
        self.assertIs(self.card.status, CardStatus.BLOCKED)
        with self.assertRaises(CardBlockedError):
            self.card.ensure_usable(TODAY)
        self.card.unblock()
        self.card.ensure_usable(TODAY)

    def test_pay_withdraws_from_account(self):
        self.card.pay(Decimal("50"), NOW)
        self.assertEqual(self.card.account.balance, Decimal("950"))

    def test_pay_with_blocked_card_fails(self):
        self.card.block()
        with self.assertRaises(CardBlockedError):
            self.card.pay(Decimal("1"), NOW)


class CreditCardTests(unittest.TestCase):
    def setUp(self):
        account = factories.make_account()
        self.card = CreditCard(
            number="1111222233334444",
            holder=account.owner,
            account=account,
            expires_on=date(2030, 1, 1),
            credit_limit=Decimal("1000"),
        )

    def test_charge_and_repay(self):
        self.card.charge(Decimal("400"), TODAY)
        self.assertEqual(self.card.available_credit(), Decimal("600"))
        self.assertEqual(self.card.utilization_percent(), Decimal("40"))
        self.card.repay(Decimal("100"))
        self.assertEqual(self.card.used_credit, Decimal("300"))

    def test_charge_above_limit_fails(self):
        with self.assertRaises(InsufficientFundsError):
            self.card.charge(Decimal("1500"), TODAY)

    def test_invalid_repayment_fails(self):
        with self.assertRaises(InvalidDataError):
            self.card.repay(Decimal("10"))


class CardPinTests(unittest.TestCase):
    def setUp(self):
        self.pin = factories.make_pin()

    def test_correct_pin(self):
        self.assertTrue(self.pin.verify(PIN))

    def test_wrong_pin_counts_attempts_and_blocks_card(self):
        for _ in range(2):
            with self.assertRaises(InvalidPinError):
                self.pin.verify("0000")
        self.assertIs(self.pin.card.status, CardStatus.ACTIVE)
        with self.assertRaises(InvalidPinError):
            self.pin.verify("0000")
        self.assertIs(self.pin.card.status, CardStatus.BLOCKED)
        with self.assertRaises(CardBlockedError):
            self.pin.verify(PIN)

    def test_success_resets_attempts(self):
        with self.assertRaises(InvalidPinError):
            self.pin.verify("0000")
        self.pin.verify(PIN)
        self.assertEqual(self.pin.failed_attempts, 0)

    def test_hash_requires_four_digits(self):
        with self.assertRaises(InvalidPinError):
            CardPin.hash_pin("12")
        with self.assertRaises(InvalidPinError):
            CardPin.hash_pin("abcd")

    def test_change_pin(self):
        self.pin.change(PIN, "4321")
        self.assertTrue(self.pin.verify("4321"))


class AtmTests(unittest.TestCase):
    def setUp(self):
        self.atm = Atm(atm_id="ATM1", address=factories.make_address(), cash_available=Decimal("500"))
        self.card = factories.make_card()
        self.pin = factories.make_pin(self.card)

    def test_dispense_updates_cash_and_account(self):
        self.atm.dispense(self.card, self.pin, PIN, Decimal("200"), NOW)
        self.assertEqual(self.atm.cash_available, Decimal("300"))
        self.assertEqual(self.card.account.balance, Decimal("800"))
        self.assertEqual(len(self.atm.withdrawals), 1)

    def test_not_enough_cash(self):
        self.assertFalse(self.atm.can_dispense(Decimal("900")))
        with self.assertRaises(AtmOutOfCashError):
            self.atm.dispense(self.card, self.pin, PIN, Decimal("900"), NOW)

    def test_wrong_pin_blocks_dispensing(self):
        with self.assertRaises(InvalidPinError):
            self.atm.dispense(self.card, self.pin, "0000", Decimal("10"), NOW)

    def test_refill(self):
        self.atm.refill(Decimal("100"))
        self.assertEqual(self.atm.cash_available, Decimal("600"))
        with self.assertRaises(InvalidDataError):
            self.atm.refill(Decimal("0"))


class SanityTests(unittest.TestCase):
    def test_dates(self):
        self.assertLess(TODAY, TODAY + timedelta(days=1))
