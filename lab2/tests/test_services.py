import unittest
from datetime import datetime
from decimal import Decimal

from sportsclub.enums import NotificationChannel
from sportsclub.exceptions import InsufficientFundsError, InvalidMemberDataError, OutOfStockError
from sportsclub.services import Feedback, Notification, ShopItem, ShopOrder
from tests import factories
from tests.factories import NOW


def make_item(stock: int = 5) -> ShopItem:
    return ShopItem(sku="W-1", name="Бутылка", price=Decimal("10"), stock=stock)


class ShopItemTests(unittest.TestCase):
    def test_reserve_and_restock(self):
        item = make_item(2)
        item.reserve(2)
        self.assertFalse(item.is_in_stock())
        item.restock(3)
        self.assertTrue(item.is_in_stock())

    def test_reserve_rejects_overdraw(self):
        with self.assertRaises(OutOfStockError):
            make_item(1).reserve(2)

    def test_restock_rejects_non_positive_quantity(self):
        with self.assertRaises(InvalidMemberDataError):
            make_item().restock(0)


class ShopOrderTests(unittest.TestCase):
    def setUp(self):
        self.member = factories.make_member()
        self.order = ShopOrder(member=self.member, ordered_at=NOW)
        self.item = make_item()

    def test_add_line_accumulates_total(self):
        self.order.add_line(self.item, 2)
        self.order.add_line(self.item, 1)
        self.assertEqual(self.order.total(), Decimal("30"))

    def test_add_line_rejects_zero_quantity(self):
        with self.assertRaises(InvalidMemberDataError):
            self.order.add_line(self.item, 0)

    def test_checkout_charges_member_and_updates_stock(self):
        self.order.add_line(self.item, 2)
        self.order.checkout()
        self.assertTrue(self.order.paid)
        self.assertEqual(self.member.wallet_balance, Decimal("980"))
        self.assertEqual(self.item.stock, 3)

    def test_checkout_fails_without_stock(self):
        self.order.add_line(self.item, 9)
        with self.assertRaises(OutOfStockError):
            self.order.checkout()
        self.assertEqual(self.member.wallet_balance, Decimal("1000"))

    def test_checkout_fails_without_funds(self):
        poor = factories.make_member(2, balance="1")
        order = ShopOrder(member=poor, ordered_at=NOW)
        order.add_line(self.item, 1)
        with self.assertRaises(InsufficientFundsError):
            order.checkout()
        self.assertEqual(self.item.stock, 5)


class FeedbackTests(unittest.TestCase):
    def make_feedback(self, rating: int, comment: str = "Отлично") -> Feedback:
        return Feedback(member=factories.make_member(), rating=rating, comment=comment, submitted_at=NOW)

    def test_validate_checks_rating_range(self):
        self.make_feedback(5).validate()
        with self.assertRaises(InvalidMemberDataError):
            self.make_feedback(6).validate()

    def test_is_positive(self):
        self.assertTrue(self.make_feedback(4).is_positive())
        self.assertFalse(self.make_feedback(2).is_positive())

    def test_preview_shortens_long_comment(self):
        self.assertEqual(self.make_feedback(5).preview(), "Отлично")
        self.assertTrue(self.make_feedback(5, "я" * 100).preview().endswith("..."))


class NotificationTests(unittest.TestCase):
    def setUp(self):
        self.person = factories.make_member()

    def test_send_marks_notification(self):
        notification = Notification(recipient=self.person, message="Привет", channel=NotificationChannel.EMAIL)
        self.assertFalse(notification.is_sent())
        notification.send(NOW)
        self.assertTrue(notification.is_sent())

    def test_email_requires_address(self):
        self.person.email = "нет"
        notification = Notification(recipient=self.person, message="Привет", channel=NotificationChannel.EMAIL)
        with self.assertRaises(InvalidMemberDataError):
            notification.send(NOW)

    def test_preview_is_truncated(self):
        notification = Notification(recipient=self.person, message="а" * 100, channel=NotificationChannel.SMS)
        self.assertEqual(len(notification.preview()), 40)


class DatetimeSanityTests(unittest.TestCase):
    def test_now_is_datetime(self):
        self.assertIsInstance(NOW, datetime)
