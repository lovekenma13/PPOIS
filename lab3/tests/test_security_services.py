from __future__ import annotations

import unittest
from datetime import date, timedelta
from decimal import Decimal

from banksystem.enums import NotificationChannel, RiskLevel
from banksystem.exceptions import (
    AccessDeniedError,
    AuthenticationError,
    FraudSuspectedError,
    InvalidDataError,
)
from banksystem.security import AccessPolicy, AuditEntry, FraudDetector, TwoFactorCode
from banksystem.services import BonusPromotion, Complaint, Notification, StandingOrder
from tests import factories
from tests.factories import NOW, TODAY


class AuditEntryTests(unittest.TestCase):
    def test_describe_and_involves(self):
        entry = AuditEntry(actor="teller", action="deposit", timestamp=NOW, details="100")
        self.assertIn("teller: deposit", entry.describe())
        self.assertTrue(entry.involves("teller"))
        self.assertFalse(entry.involves("manager"))


class FraudDetectorTests(unittest.TestCase):
    def setUp(self):
        self.detector = FraudDetector(max_per_hour=2)
        self.account = factories.make_account(balance="1000000")

    def transaction(self, amount: str):
        return self.account.deposit(Decimal(amount), NOW)

    def test_normal_transaction_is_safe(self):
        self.assertIsNone(self.detector.inspect(self.transaction("10"), []))
        self.detector.ensure_safe(self.transaction("10"), [])

    def test_large_transaction_is_critical(self):
        alert = self.detector.inspect(self.transaction("50000"), [])
        self.assertIs(alert.risk, RiskLevel.HIGH)
        self.assertTrue(alert.is_critical())
        with self.assertRaises(FraudSuspectedError):
            self.detector.ensure_safe(self.transaction("50000"), [])

    def test_blacklisted_account(self):
        self.detector.add_to_blacklist(self.account.number)
        self.assertTrue(self.detector.is_blacklisted(self.account.number))
        self.assertEqual(self.detector.inspect(self.transaction("1"), []).reason, "Счёт в чёрном списке")

    def test_frequent_operations_raise_medium_alert(self):
        recent = [self.transaction("1"), self.transaction("1")]
        alert = self.detector.inspect(self.transaction("1"), recent)
        self.assertIs(alert.risk, RiskLevel.MEDIUM)
        self.assertFalse(alert.is_critical())
        self.detector.ensure_safe(self.transaction("1"), recent)

    def test_old_operations_are_ignored(self):
        old = self.account.deposit(Decimal("1"), NOW - timedelta(hours=5))
        self.assertIsNone(self.detector.inspect(self.transaction("1"), [old, old, old]))

    def test_resolved_alert_is_not_critical(self):
        alert = self.detector.inspect(self.transaction("50000"), [])
        alert.resolve()
        self.assertFalse(alert.is_critical())


class TwoFactorCodeTests(unittest.TestCase):
    def setUp(self):
        self.code = TwoFactorCode.issue(factories.make_customer(), "123456", NOW)

    def test_valid_code_is_consumed_once(self):
        self.assertTrue(self.code.is_valid("123456", NOW))
        self.code.consume("123456", NOW)
        with self.assertRaises(AuthenticationError):
            self.code.consume("123456", NOW)

    def test_wrong_or_expired_code(self):
        with self.assertRaises(AuthenticationError):
            self.code.consume("000000", NOW)
        with self.assertRaises(AuthenticationError):
            self.code.consume("123456", NOW + timedelta(minutes=10))


class AccessPolicyTests(unittest.TestCase):
    def test_grant_revoke_and_enforce(self):
        policy = AccessPolicy(role="teller")
        with self.assertRaises(AccessDeniedError):
            policy.ensure_allowed("transfer")
        policy.grant("transfer")
        policy.ensure_allowed("transfer")
        self.assertTrue(policy.allows("transfer"))
        policy.revoke("transfer")
        self.assertFalse(policy.allows("transfer"))


class NotificationTests(unittest.TestCase):
    def test_send_and_preview(self):
        notification = Notification(
            recipient=factories.make_customer(), message="а" * 100, channel=NotificationChannel.EMAIL
        )
        self.assertFalse(notification.is_sent())
        notification.send(NOW)
        self.assertTrue(notification.is_sent())
        self.assertEqual(len(notification.preview()), 40)

    def test_email_requires_address(self):
        customer = factories.make_customer()
        customer.email = "нет"
        notification = Notification(recipient=customer, message="x", channel=NotificationChannel.EMAIL)
        with self.assertRaises(InvalidDataError):
            notification.send(NOW)


class ComplaintTests(unittest.TestCase):
    def test_lifecycle(self):
        complaint = Complaint(customer=factories.make_customer(), subject="Комиссия", opened_on=TODAY)
        self.assertTrue(complaint.is_open())
        self.assertEqual(complaint.age_days(TODAY + timedelta(days=3)), 3)
        complaint.resolve(TODAY + timedelta(days=2))
        self.assertFalse(complaint.is_open())
        self.assertEqual(complaint.age_days(TODAY + timedelta(days=30)), 2)

    def test_resolve_before_opening_fails(self):
        complaint = Complaint(customer=factories.make_customer(), subject="x", opened_on=TODAY)
        with self.assertRaises(InvalidDataError):
            complaint.resolve(TODAY - timedelta(days=1))


class StandingOrderTests(unittest.TestCase):
    def setUp(self):
        source = factories.make_account(number="SRC00001")
        target = factories.make_account(number="DST00001")
        self.order = StandingOrder(source=source, target=target, amount=Decimal("50"), day_of_month=15)

    def test_due_date_and_pause(self):
        self.assertTrue(self.order.is_due(date(2026, 2, 15)))
        self.assertFalse(self.order.is_due(date(2026, 2, 16)))
        self.order.pause()
        self.assertFalse(self.order.is_due(date(2026, 2, 15)))
        self.order.resume()
        self.assertTrue(self.order.is_due(date(2026, 2, 15)))

    def test_build_transfer(self):
        transfer = self.order.build_transfer(NOW)
        self.assertEqual(transfer.amount, Decimal("50"))
        with self.assertRaises(InvalidDataError):
            self.order.build_transfer(NOW + timedelta(days=1))


class BonusPromotionTests(unittest.TestCase):
    def setUp(self):
        self.promotion = BonusPromotion(
            name="Зима", bonus_percent=Decimal("5"), valid_until=date(2026, 2, 1), min_deposit=Decimal("100")
        )

    def test_bonus(self):
        self.assertTrue(self.promotion.is_active(TODAY))
        self.assertEqual(self.promotion.bonus_for(Decimal("200"), TODAY), Decimal("10.00"))

    def test_no_bonus_when_not_applicable(self):
        self.assertEqual(self.promotion.bonus_for(Decimal("50"), TODAY), Decimal("0"))
        self.assertFalse(self.promotion.applies_to(Decimal("200"), date(2026, 3, 1)))
