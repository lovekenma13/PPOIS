import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal

from sportsclub.enums import LoyaltyTier
from sportsclub.exceptions import (
    InsufficientFundsError,
    InvalidMemberDataError,
    InvalidScheduleError,
    MembershipExpiredError,
    PaymentDeclinedError,
)
from sportsclub.membership import Discount, FreezeRequest, LoyaltyAccount, Visit
from tests import factories
from tests.factories import NOW, TODAY


class MembershipPlanTests(unittest.TestCase):
    def test_is_unlimited_without_visit_limit(self):
        self.assertTrue(factories.make_plan().is_unlimited())
        self.assertFalse(factories.make_plan(visits_limit=8).is_unlimited())

    def test_total_price_multiplies_months(self):
        self.assertEqual(factories.make_plan().total_price(3), Decimal("300"))

    def test_total_price_rejects_zero_months(self):
        with self.assertRaises(InvalidMemberDataError):
            factories.make_plan().total_price(0)

    def test_discounted_price_applies_discount(self):
        discount = Discount(code="WIN", percent=10, valid_until=TODAY, max_uses=1)
        self.assertEqual(factories.make_plan().discounted_price(discount, 2, TODAY), Decimal("180"))


class MembershipTests(unittest.TestCase):
    def setUp(self):
        self.member = factories.make_member()
        self.membership = factories.make_membership(self.member, visits_limit=1)

    def test_from_plan_sets_dates_and_visits(self):
        self.assertEqual(self.membership.end_date, TODAY + timedelta(days=30))
        self.assertEqual(self.membership.remaining_visits, 1)

    def test_is_active_on_respects_period_and_freeze(self):
        self.assertTrue(self.membership.is_active_on(TODAY))
        self.assertFalse(self.membership.is_active_on(TODAY + timedelta(days=31)))
        self.membership.freeze()
        self.assertFalse(self.membership.is_active_on(TODAY))
        self.membership.unfreeze()
        self.assertTrue(self.membership.is_active_on(TODAY))

    def test_days_left_is_never_negative(self):
        self.assertEqual(self.membership.days_left(TODAY), 30)
        self.assertEqual(self.membership.days_left(TODAY + timedelta(days=99)), 0)

    def test_consume_visit_until_limit(self):
        self.membership.consume_visit()
        with self.assertRaises(MembershipExpiredError):
            self.membership.consume_visit()

    def test_consume_visit_for_unlimited_plan_changes_nothing(self):
        unlimited = factories.make_membership(self.member)
        unlimited.consume_visit()
        self.assertIsNone(unlimited.remaining_visits)

    def test_extend_adds_days(self):
        self.membership.extend(5)
        self.assertEqual(self.membership.end_date, TODAY + timedelta(days=35))

    def test_extend_rejects_non_positive_days(self):
        with self.assertRaises(InvalidScheduleError):
            self.membership.extend(0)


class DiscountTests(unittest.TestCase):
    def setUp(self):
        self.discount = Discount(code="NY", percent=25, valid_until=TODAY, max_uses=1)

    def test_apply_reduces_price_and_counts_use(self):
        self.assertEqual(self.discount.apply_to(Decimal("200"), TODAY), Decimal("150"))
        self.assertEqual(self.discount.remaining_uses(), 0)

    def test_apply_fails_when_exhausted_or_expired(self):
        self.discount.apply_to(Decimal("10"), TODAY)
        with self.assertRaises(PaymentDeclinedError):
            self.discount.apply_to(Decimal("10"), TODAY)
        fresh = Discount(code="OLD", percent=5, valid_until=TODAY, max_uses=3)
        self.assertFalse(fresh.is_valid_on(TODAY + timedelta(days=1)))


class LoyaltyAccountTests(unittest.TestCase):
    def setUp(self):
        self.account = LoyaltyAccount(owner=factories.make_member())

    def test_earn_updates_tier(self):
        self.account.earn(600)
        self.assertIs(self.account.tier, LoyaltyTier.SILVER)
        self.account.earn(1500)
        self.assertIs(self.account.tier, LoyaltyTier.GOLD)

    def test_earn_rejects_non_positive_points(self):
        with self.assertRaises(InvalidMemberDataError):
            self.account.earn(0)

    def test_earn_for_payment_gives_point_per_ten_units(self):
        self.assertEqual(self.account.earn_for_payment(Decimal("95")), 9)
        self.assertEqual(self.account.earn_for_payment(Decimal("5")), 0)
        self.assertEqual(self.account.points, 9)

    def test_spend_reduces_points_and_checks_balance(self):
        self.account.earn(800)
        self.account.spend(200)
        self.assertIs(self.account.tier, LoyaltyTier.SILVER)
        self.account.spend(500)
        self.assertIs(self.account.refresh_tier(), LoyaltyTier.BRONZE)
        with self.assertRaises(InsufficientFundsError):
            self.account.spend(1000)


class FreezeRequestTests(unittest.TestCase):
    def setUp(self):
        self.membership = factories.make_membership(factories.make_member())
        self.request = FreezeRequest(membership=self.membership, start_date=TODAY, days=14, reason="отпуск")

    def test_end_date_adds_days(self):
        self.assertEqual(self.request.end_date(), TODAY + timedelta(days=14))

    def test_validate_rejects_short_and_long_freeze(self):
        self.request.days = 3
        with self.assertRaises(InvalidScheduleError):
            self.request.validate()
        self.request.days = 100
        with self.assertRaises(InvalidScheduleError):
            self.request.validate()

    def test_overlaps_detects_intersection(self):
        other = FreezeRequest(membership=self.membership, start_date=TODAY + timedelta(days=10), days=10, reason="x")
        later = FreezeRequest(membership=self.membership, start_date=TODAY + timedelta(days=20), days=10, reason="y")
        self.assertTrue(self.request.overlaps(other))
        self.assertFalse(self.request.overlaps(later))

    def test_approve_extends_membership(self):
        manager = factories.make_manager()
        self.request.approve(manager)
        self.assertTrue(self.request.approved)
        self.assertIs(self.request.approved_by, manager)
        self.assertEqual(self.membership.end_date, TODAY + timedelta(days=44))


class VisitTests(unittest.TestCase):
    def setUp(self):
        self.visit = Visit(member=factories.make_member(), entered_at=NOW)

    def test_close_and_duration(self):
        self.assertTrue(self.visit.is_open())
        self.visit.close(NOW + timedelta(minutes=90))
        self.assertFalse(self.visit.is_open())
        self.assertEqual(self.visit.duration_minutes(), 90)

    def test_close_rejects_earlier_time(self):
        with self.assertRaises(InvalidScheduleError):
            self.visit.close(datetime(2026, 1, 15, 8, 0))

    def test_duration_requires_closed_visit(self):
        with self.assertRaises(InvalidScheduleError):
            self.visit.duration_minutes()

    def test_assign_hall(self):
        hall = factories.make_hall()
        self.visit.assign_hall(hall)
        self.assertIs(self.visit.hall, hall)


class DateSanityTests(unittest.TestCase):
    def test_today_constant_is_date(self):
        self.assertIsInstance(TODAY, date)
