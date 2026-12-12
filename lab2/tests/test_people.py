import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal

from sportsclub.exceptions import (
    InsufficientFundsError,
    InvalidMemberDataError,
    InvalidScheduleError,
    MedicalClearanceError,
    MembershipExpiredError,
    TrainerUnavailableError,
)
from sportsclub.membership import Discount
from sportsclub.people import Certification
from tests import factories
from tests.factories import TODAY


class PersonTests(unittest.TestCase):
    def setUp(self):
        self.person = factories.make_member()

    def test_full_name_joins_first_and_last_name(self):
        self.assertEqual(self.person.full_name(), "Иван Петров1")

    def test_age_before_and_after_birthday(self):
        self.assertEqual(self.person.age_on(date(2026, 5, 19)), 30)
        self.assertEqual(self.person.age_on(date(2026, 5, 20)), 31)

    def test_is_adult_depends_on_age(self):
        self.assertTrue(self.person.is_adult(TODAY))
        self.assertFalse(factories.make_member(birth_year=2015).is_adult(TODAY))

    def test_update_contact_changes_data(self):
        self.person.update_contact("+375441234567", "new@example.com")
        self.assertEqual(self.person.email, "new@example.com")

    def test_update_contact_rejects_invalid_data(self):
        with self.assertRaises(InvalidMemberDataError):
            self.person.update_contact("123", "broken")


class EmergencyContactTests(unittest.TestCase):
    def test_describe_contains_name_and_relation(self):
        self.assertIn("сестра", factories.make_contact().describe())

    def test_is_reachable_requires_long_phone(self):
        contact = factories.make_contact()
        self.assertTrue(contact.is_reachable())
        contact.phone = " 12 "
        self.assertFalse(contact.is_reachable())


class CertificationTests(unittest.TestCase):
    def setUp(self):
        self.certification = Certification(
            title="Фитнес-инструктор", issuer="Федерация", issued_on=date(2025, 1, 1), valid_until=date(2026, 6, 1)
        )

    def test_is_valid_on_checks_period(self):
        self.assertTrue(self.certification.is_valid_on(TODAY))
        self.assertFalse(self.certification.is_valid_on(date(2026, 7, 1)))

    def test_days_until_expiry(self):
        self.assertEqual(self.certification.days_until_expiry(date(2026, 5, 31)), 1)

    def test_renew_extends_validity(self):
        self.certification.renew(date(2027, 1, 1))
        self.assertEqual(self.certification.valid_until, date(2027, 1, 1))

    def test_renew_rejects_earlier_date(self):
        with self.assertRaises(InvalidScheduleError):
            self.certification.renew(date(2026, 1, 1))


class StaffTests(unittest.TestCase):
    def setUp(self):
        self.staff = factories.make_receptionist()

    def test_years_of_service_and_seniority(self):
        self.assertEqual(self.staff.years_of_service(date(2026, 6, 1)), 2)
        self.assertFalse(self.staff.is_senior(TODAY))
        self.assertTrue(factories.make_manager().is_senior(TODAY))

    def test_raise_salary_increases_by_percent(self):
        self.assertEqual(self.staff.raise_salary(10), Decimal("1320"))

    def test_raise_salary_rejects_non_positive_percent(self):
        with self.assertRaises(InvalidMemberDataError):
            self.staff.raise_salary(0)


class TrainerTests(unittest.TestCase):
    def setUp(self):
        self.trainer = factories.make_trainer()
        self.member = factories.make_member()

    def test_certifications_validity(self):
        self.assertFalse(self.trainer.has_valid_certification(TODAY))
        self.trainer.add_certification(
            Certification(title="Тренер", issuer="ФП", issued_on=date(2025, 1, 1), valid_until=date(2027, 1, 1))
        )
        self.assertTrue(self.trainer.has_valid_certification(TODAY))

    def test_session_price_is_proportional_to_minutes(self):
        self.assertEqual(self.trainer.session_price(30), Decimal("30"))

    def test_session_price_rejects_zero_minutes(self):
        with self.assertRaises(InvalidScheduleError):
            self.trainer.session_price(0)

    def test_can_teach_matches_specialization(self):
        self.assertTrue(self.trainer.can_teach(factories.make_sport()))
        self.assertFalse(self.trainer.can_teach(factories.make_sport("Бокс")))

    def test_accept_and_release_client(self):
        self.trainer.accept_client(self.member)
        self.assertIn(self.member, self.trainer.clients)
        self.trainer.release_client(self.member)
        self.assertEqual(self.trainer.clients, [])

    def test_accept_client_rejects_duplicate_and_overflow(self):
        self.trainer.max_clients = 1
        self.trainer.accept_client(self.member)
        with self.assertRaises(TrainerUnavailableError):
            self.trainer.accept_client(self.member)
        with self.assertRaises(TrainerUnavailableError):
            self.trainer.accept_client(factories.make_member(2))

    def test_release_unknown_client_fails(self):
        with self.assertRaises(TrainerUnavailableError):
            self.trainer.release_client(self.member)


class ReceptionistTests(unittest.TestCase):
    def setUp(self):
        self.receptionist = factories.make_receptionist()

    def test_speaks_ignores_case(self):
        self.assertTrue(self.receptionist.speaks("english"))
        self.assertFalse(self.receptionist.speaks("deutsch"))

    def test_check_in_consumes_visit(self):
        member = factories.make_ready_member(visits_limit=2)
        visit = self.receptionist.check_in(member, datetime(2026, 1, 15, 9, 0))
        self.assertTrue(visit.is_open())
        self.assertEqual(member.membership.remaining_visits, 1)

    def test_check_in_requires_membership(self):
        with self.assertRaises(MembershipExpiredError):
            self.receptionist.check_in(factories.make_member(), factories.NOW)

    def test_issue_locker_uses_room(self):
        member = factories.make_member()
        locker = self.receptionist.issue_locker(member, factories.make_locker_room())
        self.assertIs(locker.occupant, member)


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.manager = factories.make_manager()
        self.employee = factories.make_receptionist()

    def test_assign_and_dismiss(self):
        self.manager.assign(self.employee)
        self.assertEqual(self.manager.team_payroll(), Decimal("1200"))
        self.manager.dismiss(self.employee)
        self.assertEqual(self.manager.team_payroll(), Decimal("0"))

    def test_assign_duplicate_fails(self):
        self.manager.assign(self.employee)
        with self.assertRaises(InvalidMemberDataError):
            self.manager.assign(self.employee)

    def test_dismiss_unknown_fails(self):
        with self.assertRaises(InvalidMemberDataError):
            self.manager.dismiss(self.employee)

    def test_approve_discount_respects_limit(self):
        small = Discount(code="A", percent=10, valid_until=TODAY, max_uses=1)
        large = Discount(code="B", percent=50, valid_until=TODAY, max_uses=1)
        self.assertTrue(self.manager.approve_discount(small))
        self.assertFalse(self.manager.approve_discount(large))


class MemberTests(unittest.TestCase):
    def setUp(self):
        self.member = factories.make_member()

    def test_deposit_and_withdraw(self):
        self.member.deposit(Decimal("50"))
        self.member.withdraw(Decimal("250"))
        self.assertEqual(self.member.wallet_balance, Decimal("800"))

    def test_deposit_rejects_non_positive_amount(self):
        with self.assertRaises(InvalidMemberDataError):
            self.member.deposit(Decimal("0"))

    def test_withdraw_rejects_overdraft(self):
        with self.assertRaises(InsufficientFundsError):
            self.member.withdraw(Decimal("5000"))

    def test_membership_activity(self):
        self.assertFalse(self.member.has_active_membership(TODAY))
        ready = factories.make_ready_member()
        self.assertTrue(ready.has_active_membership(TODAY))

    def test_ensure_can_visit_requires_membership(self):
        with self.assertRaises(MembershipExpiredError):
            self.member.ensure_can_visit(TODAY)

    def test_ensure_can_visit_requires_medical_certificate(self):
        self.member.attach_membership(factories.make_membership(self.member))
        with self.assertRaises(MedicalClearanceError):
            self.member.ensure_can_visit(TODAY)

    def test_ensure_can_visit_passes_with_all_documents(self):
        factories.make_ready_member().ensure_can_visit(TODAY)

    def test_membership_ends_within(self):
        self.assertFalse(self.member.membership_ends_within(TODAY, 40))
        ready = factories.make_ready_member()
        self.assertTrue(ready.membership_ends_within(TODAY, 40))
        self.assertFalse(ready.membership_ends_within(TODAY + timedelta(days=60), 5))
