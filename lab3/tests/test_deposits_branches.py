from __future__ import annotations

import unittest
from datetime import datetime, time, timedelta
from decimal import Decimal

from banksystem.branches import Branch, QueueTicket, SafeDepositBox, Vault
from banksystem.deposits import Deposit, DepositProduct, InterestPolicy
from banksystem.exceptions import DepositTermError, InsufficientFundsError, InvalidDataError
from tests import factories
from tests.factories import NOW, TODAY


class DepositProductTests(unittest.TestCase):
    def setUp(self):
        self.product = DepositProduct(
            name="Накопительный", annual_rate=Decimal("6"), min_amount=Decimal("100"), term_months=12
        )

    def test_allowed_amount(self):
        self.assertTrue(self.product.is_amount_allowed(Decimal("100")))
        self.assertFalse(self.product.is_amount_allowed(Decimal("99")))

    def test_projected_interest(self):
        self.assertEqual(self.product.projected_interest(Decimal("1000")), Decimal("60.00"))


class InterestPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = InterestPolicy(minimum_balance=Decimal("50"))

    def test_penalty_and_minimum(self):
        self.assertEqual(self.policy.penalty(Decimal("1000")), Decimal("20.00"))
        self.assertTrue(self.policy.meets_minimum(Decimal("50")))
        self.assertFalse(self.policy.meets_minimum(Decimal("10")))

    def test_compound_interest_grows_faster_than_simple(self):
        compounded = self.policy.compound(Decimal("1000"), Decimal("12"), 1)
        self.assertEqual(compounded, Decimal("1126.83"))


class DepositTests(unittest.TestCase):
    def setUp(self):
        product = DepositProduct(name="Год", annual_rate=Decimal("6"), min_amount=Decimal("100"), term_months=12)
        owner = factories.make_customer()
        self.deposit = Deposit(owner=owner, product=product, amount=Decimal("1000"), opened_on=TODAY)

    def test_maturity(self):
        self.assertEqual(self.deposit.matures_on(), TODAY + timedelta(days=360))
        self.assertFalse(self.deposit.is_mature(TODAY))
        self.assertEqual(self.deposit.interest_at_maturity(), Decimal("60.00"))

    def test_payout_after_maturity(self):
        self.assertEqual(self.deposit.payout(TODAY + timedelta(days=361)), Decimal("1060.00"))
        with self.assertRaises(DepositTermError):
            self.deposit.payout(TODAY + timedelta(days=400))

    def test_payout_before_maturity_fails(self):
        with self.assertRaises(DepositTermError):
            self.deposit.payout(TODAY)

    def test_early_closure_charges_penalty(self):
        self.assertEqual(self.deposit.close_early(InterestPolicy()), Decimal("980.00"))
        with self.assertRaises(InvalidDataError):
            self.deposit.close_early(InterestPolicy())


class BranchTests(unittest.TestCase):
    def setUp(self):
        self.branch = Branch(code="B1", name="Центральное", address=factories.make_address())

    def test_opening_hours(self):
        self.assertTrue(self.branch.is_open_at(time(12, 0)))
        self.assertFalse(self.branch.is_open_at(time(20, 0)))
        self.assertEqual(self.branch.working_hours(), 9.0)

    def test_assign_manager(self):
        manager = factories.make_manager()
        self.branch.assign_manager(manager)
        self.assertIs(self.branch.manager, manager)


class VaultTests(unittest.TestCase):
    def setUp(self):
        branch = Branch(code="B1", name="Центральное", address=factories.make_address())
        self.vault = Vault(branch=branch, cash=Decimal("500"), capacity=Decimal("1000"))

    def test_cash_movements(self):
        self.vault.deposit_cash(Decimal("200"))
        self.vault.withdraw_cash(Decimal("100"))
        self.assertEqual(self.vault.fill_percent(), Decimal("60"))

    def test_invalid_movements(self):
        with self.assertRaises(InvalidDataError):
            self.vault.deposit_cash(Decimal("600"))
        with self.assertRaises(InsufficientFundsError):
            self.vault.withdraw_cash(Decimal("600"))


class SafeDepositBoxTests(unittest.TestCase):
    def test_rent_and_release(self):
        branch = Branch(code="B1", name="Центральное", address=factories.make_address())
        box = SafeDepositBox(number=7, branch=branch, annual_fee=Decimal("50"))
        customer = factories.make_customer()
        self.assertTrue(box.is_available())
        box.rent(customer)
        with self.assertRaises(InvalidDataError):
            box.rent(customer)
        box.release()
        self.assertTrue(box.is_available())


class QueueTicketTests(unittest.TestCase):
    def setUp(self):
        self.ticket = QueueTicket(number=1, customer=factories.make_customer(), issued_at=NOW)

    def test_waiting_and_serving(self):
        self.assertEqual(self.ticket.waiting_minutes(NOW + timedelta(minutes=12)), 12)
        self.ticket.serve(NOW + timedelta(minutes=5))
        self.assertTrue(self.ticket.is_served())
        self.assertEqual(self.ticket.waiting_minutes(NOW + timedelta(hours=1)), 5)

    def test_serve_before_issue_fails(self):
        with self.assertRaises(InvalidDataError):
            self.ticket.serve(datetime(2026, 1, 15, 8, 0))
