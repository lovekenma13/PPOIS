from __future__ import annotations

import unittest
from datetime import datetime, timedelta
from decimal import Decimal

from sportsclub.club import AttendanceReport, SportsClub
from sportsclub.exceptions import (
    DuplicateRecordError,
    InsufficientFundsError,
    InvalidMemberDataError,
    PlanNotFoundError,
)
from sportsclub.membership import Visit
from tests import factories
from tests.factories import NOW, TODAY


class SportsClubTests(unittest.TestCase):
    def setUp(self):
        self.club = SportsClub(name="Атлет", address=factories.make_address())
        self.member = factories.make_member()
        self.club.register_member(self.member)
        self.club.add_plan(factories.make_plan())

    def test_register_and_find_member(self):
        self.assertIs(self.club.find_member(1), self.member)

    def test_register_duplicate_member_fails(self):
        with self.assertRaises(DuplicateRecordError):
            self.club.register_member(factories.make_member(1))

    def test_find_unknown_member_fails(self):
        with self.assertRaises(InvalidMemberDataError):
            self.club.find_member(99)

    def test_hire_and_halls(self):
        self.club.hire(factories.make_trainer())
        hall = factories.make_hall()
        self.club.add_hall(hall)
        self.assertEqual(len(self.club.staff), 1)
        self.assertIs(self.club.find_hall(hall.name), hall)
        with self.assertRaises(InvalidMemberDataError):
            self.club.find_hall("нет такого")

    def test_sell_membership_charges_wallet_and_attaches_membership(self):
        membership = self.club.sell_membership(1, "Стандарт", TODAY, months=2)
        self.assertEqual(self.member.wallet_balance, Decimal("800"))
        self.assertIs(self.member.membership, membership)
        self.assertEqual(self.club.active_members(TODAY), [self.member])

    def test_sell_membership_unknown_plan_fails(self):
        with self.assertRaises(PlanNotFoundError):
            self.club.sell_membership(1, "VIP", TODAY)

    def test_sell_membership_requires_funds(self):
        self.club.register_member(factories.make_member(2, balance="1"))
        with self.assertRaises(InsufficientFundsError):
            self.club.sell_membership(2, "Стандарт", TODAY)

    def test_active_members_excludes_members_without_membership(self):
        self.assertEqual(self.club.active_members(TODAY), [])


class AttendanceReportTests(unittest.TestCase):
    def setUp(self):
        self.club = SportsClub(name="Атлет", address=factories.make_address())
        self.report = AttendanceReport(club=self.club, period_start=TODAY, period_end=TODAY + timedelta(days=1))
        self.first = factories.make_member(1)
        self.second = factories.make_member(2)

    def visit(self, member, hour: int, minutes: int | None) -> Visit:
        entered = datetime(2026, 1, 15, hour, 0)
        visit = Visit(member=member, entered_at=entered)
        if minutes is not None:
            visit.close(entered + timedelta(minutes=minutes))
        return visit

    def test_empty_report(self):
        self.assertEqual(self.report.total_visits(), 0)
        self.assertEqual(self.report.average_duration_minutes(), 0.0)
        self.assertIsNone(self.report.busiest_hour())

    def test_statistics(self):
        for item in (self.visit(self.first, 9, 60), self.visit(self.second, 9, 30), self.visit(self.first, 18, None)):
            self.report.add_visit(item)
        self.assertEqual(self.report.total_visits(), 3)
        self.assertEqual(self.report.unique_visitors(), 2)
        self.assertEqual(self.report.average_duration_minutes(), 45.0)
        self.assertEqual(self.report.busiest_hour(), 9)

    def test_visit_outside_period_is_rejected(self):
        outside = Visit(member=self.first, entered_at=NOW + timedelta(days=10))
        with self.assertRaises(InvalidMemberDataError):
            self.report.add_visit(outside)
