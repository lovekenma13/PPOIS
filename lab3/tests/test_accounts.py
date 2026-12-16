from __future__ import annotations

import unittest
from datetime import date, timedelta
from decimal import Decimal

from banksystem.accounts import (
    AccountHold,
    AccountOpeningRequest,
    JointAccount,
    SavingsGoal,
    Statement,
    TransactionLimit,
)
from banksystem.enums import AccountStatus, Currency, TransactionType
from banksystem.exceptions import (
    AccountStatusError,
    DuplicateRecordError,
    InsufficientFundsError,
    InvalidDataError,
    LimitExceededError,
)
from tests import factories
from tests.factories import NOW, TODAY


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.account = factories.make_account()

    def test_deposit_and_withdraw_record_transactions(self):
        self.account.deposit(Decimal("100"), NOW)
        self.account.withdraw(Decimal("30"), NOW)
        self.assertEqual(self.account.balance, Decimal("1070"))
        self.assertEqual(len(self.account.transactions), 2)

    def test_invalid_amounts_are_rejected(self):
        with self.assertRaises(InvalidDataError):
            self.account.deposit(Decimal("0"), NOW)
        with self.assertRaises(InvalidDataError):
            self.account.withdraw(Decimal("-1"), NOW)

    def test_withdraw_rejects_overdraft(self):
        with self.assertRaises(InsufficientFundsError):
            self.account.withdraw(Decimal("5000"), NOW)

    def test_frozen_account_rejects_operations(self):
        self.account.freeze()
        self.assertIs(self.account.status, AccountStatus.FROZEN)
        with self.assertRaises(AccountStatusError):
            self.account.deposit(Decimal("1"), NOW)

    def test_close_requires_zero_balance(self):
        with self.assertRaises(AccountStatusError):
            self.account.close()
        self.account.balance = Decimal("0")
        self.account.close()
        self.assertIs(self.account.status, AccountStatus.CLOSED)

    def test_holds_reduce_available_balance(self):
        hold = AccountHold(account=self.account, amount=Decimal("400"), reason="спор", placed_on=TODAY)
        self.account.place_hold(hold)
        self.assertEqual(self.account.blocked_amount(), Decimal("400"))
        self.assertEqual(self.account.available_balance(), Decimal("600"))
        with self.assertRaises(InsufficientFundsError):
            self.account.withdraw(Decimal("700"), NOW)

    def test_place_hold_of_other_account_fails(self):
        other = factories.make_account(number="ACC00002")
        with self.assertRaises(InvalidDataError):
            self.account.place_hold(AccountHold(account=other, amount=Decimal("1"), reason="x", placed_on=TODAY))


class SavingsAccountTests(unittest.TestCase):
    def test_interest(self):
        account = factories.make_savings("1200")
        self.assertEqual(account.monthly_interest(), Decimal("3.00"))
        self.assertEqual(account.accrue_monthly_interest(NOW), Decimal("3.00"))
        self.assertEqual(account.transactions[-1].kind, TransactionType.INTEREST)

    def test_zero_balance_gets_no_interest(self):
        account = factories.make_savings("0")
        self.assertEqual(account.accrue_monthly_interest(NOW), Decimal("0.00"))
        self.assertEqual(account.transactions, [])

    def test_projected_balance(self):
        self.assertEqual(factories.make_savings("1200").projected_balance(1), Decimal("1203.00"))


class CheckingAccountTests(unittest.TestCase):
    def test_overdraft(self):
        account = factories.make_checking("500")
        self.assertEqual(account.available_balance(), Decimal("600"))
        account.withdraw(Decimal("400"), NOW)
        self.assertEqual(account.overdraft_used(), Decimal("300"))
        self.assertEqual(factories.make_checking().overdraft_used(), Decimal("0"))


class JointAccountTests(unittest.TestCase):
    def test_co_owners(self):
        owner = factories.make_customer()
        account = JointAccount(number="JNT00001", owner=owner, currency=Currency.USD, opened_on=TODAY)
        partner = factories.make_customer("C2")
        self.assertTrue(account.is_owner(owner))
        self.assertFalse(account.is_owner(partner))
        account.add_co_owner(partner)
        self.assertTrue(account.is_owner(partner))
        with self.assertRaises(DuplicateRecordError):
            account.add_co_owner(partner)


class TransactionLimitTests(unittest.TestCase):
    def setUp(self):
        self.limit = TransactionLimit(
            account=factories.make_account(), per_operation_limit=Decimal("300"), daily_limit=Decimal("500")
        )

    def test_register_and_reset(self):
        self.limit.register(Decimal("200"))
        self.assertEqual(self.limit.spent_today, Decimal("200"))
        self.limit.reset_day()
        self.assertEqual(self.limit.spent_today, Decimal("0"))

    def test_limits_are_enforced(self):
        with self.assertRaises(LimitExceededError):
            self.limit.check(Decimal("400"))
        self.limit.register(Decimal("300"))
        with self.assertRaises(LimitExceededError):
            self.limit.register(Decimal("300"))


class StatementTests(unittest.TestCase):
    def test_totals_within_period(self):
        account = factories.make_account()
        account.deposit(Decimal("100"), NOW)
        account.withdraw(Decimal("40"), NOW)
        account.deposit(Decimal("999"), NOW + timedelta(days=40))
        statement = Statement(account=account, period_start=TODAY, period_end=TODAY + timedelta(days=1))
        self.assertEqual(len(statement.entries()), 2)
        self.assertEqual(statement.total_credits(), Decimal("100"))
        self.assertEqual(statement.total_debits(), Decimal("40"))
        self.assertEqual(statement.net_change(), Decimal("60"))


class AccountHoldTests(unittest.TestCase):
    def test_release(self):
        hold = AccountHold(account=factories.make_account(), amount=Decimal("5"), reason="x", placed_on=TODAY)
        self.assertTrue(hold.is_active())
        hold.release()
        self.assertFalse(hold.is_active())
        with self.assertRaises(InvalidDataError):
            hold.release()


class SavingsGoalTests(unittest.TestCase):
    def setUp(self):
        self.goal = SavingsGoal(
            account=factories.make_account(balance="250"),
            name="Отпуск",
            target_amount=Decimal("1000"),
            deadline=date(2026, 3, 1),
        )

    def test_progress(self):
        self.assertEqual(self.goal.remaining(), Decimal("750"))
        self.assertEqual(self.goal.progress_percent(), Decimal("25"))
        self.assertFalse(self.goal.is_reached())

    def test_reached_goal(self):
        self.goal.account.balance = Decimal("2000")
        self.assertTrue(self.goal.is_reached())
        self.assertEqual(self.goal.remaining(), Decimal("0"))
        self.assertEqual(self.goal.progress_percent(), Decimal("100"))

    def test_days_left(self):
        self.assertEqual(self.goal.days_left(TODAY), 45)
        self.assertEqual(self.goal.days_left(date(2027, 1, 1)), 0)


class AccountOpeningRequestTests(unittest.TestCase):
    def setUp(self):
        self.customer = factories.make_customer()
        self.request = AccountOpeningRequest(customer=self.customer, currency=Currency.EUR, requested_on=TODAY)

    def test_approve_creates_account(self):
        officer = factories.make_officer()
        account = self.request.approve(officer, "EUR00001")
        self.assertIs(self.customer.find_account("EUR00001"), account)
        self.assertIs(self.request.approved_by, officer)
        self.assertIn("EUR", self.request.describe())

    def test_invalid_approvals(self):
        with self.assertRaises(InvalidDataError):
            self.request.approve(factories.make_officer(), "short")
        self.request.approve(factories.make_officer(), "EUR00001")
        with self.assertRaises(DuplicateRecordError):
            self.request.approve(factories.make_officer(), "EUR00002")
