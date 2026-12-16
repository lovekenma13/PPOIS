from __future__ import annotations

import unittest
from datetime import date, datetime
from decimal import Decimal

from banksystem.enums import Currency, CustomerSegment, LoanStatus
from banksystem.exceptions import InsufficientFundsError, InvalidDataError, LimitExceededError
from banksystem.people import Address
from tests import factories
from tests.factories import NOW, TODAY


class PersonTests(unittest.TestCase):
    def setUp(self):
        self.person = factories.make_customer()

    def test_full_name(self):
        self.assertEqual(self.person.full_name(), "ИвановаC1 Анна")

    def test_age_before_and_after_birthday(self):
        self.assertEqual(self.person.age_on(date(2026, 5, 19)), 35)
        self.assertEqual(self.person.age_on(date(2026, 5, 20)), 36)

    def test_is_adult(self):
        self.assertTrue(self.person.is_adult(TODAY))
        self.assertFalse(factories.make_customer(birth_year=2015).is_adult(TODAY))

    def test_update_contact(self):
        self.person.update_contact("+375441234567", "new@example.com")
        self.assertEqual(self.person.email, "new@example.com")
        with self.assertRaises(InvalidDataError):
            self.person.update_contact("1", "bad")


class AddressAndPassportTests(unittest.TestCase):
    def test_address_helpers(self):
        address = factories.make_address()
        self.assertIn("Минск", address.full_address())
        other = Address(street="x", city="минск", postal_code="1", country="Беларусь")
        self.assertTrue(address.is_same_city(other))

    def test_passport_validity(self):
        passport = factories.make_passport(date(2026, 2, 1))
        self.assertTrue(passport.is_valid_on(TODAY))
        self.assertFalse(passport.is_valid_on(date(2027, 1, 1)))
        self.assertEqual(passport.days_left(TODAY), 17)
        self.assertEqual(passport.days_left(date(2030, 1, 1)), 0)


class CustomerTests(unittest.TestCase):
    def setUp(self):
        self.customer = factories.make_customer()
        self.converter = factories.make_converter()

    def test_add_and_find_account(self):
        account = factories.make_account(self.customer)
        self.assertIs(self.customer.find_account("ACC00001"), account)
        self.assertIsNone(self.customer.find_account("NOPE"))

    def test_add_account_of_other_owner_fails(self):
        foreign = factories.make_account(factories.make_customer("C2"))
        with self.assertRaises(InvalidDataError):
            self.customer.add_account(foreign)

    def test_passport_check(self):
        self.assertTrue(self.customer.has_valid_passport(TODAY))

    def test_total_balance_converts_currencies(self):
        factories.make_account(self.customer, "ACC00001", Currency.USD, "100")
        factories.make_account(self.customer, "ACC00002", Currency.BYN, "300")
        self.assertEqual(self.customer.total_balance(Currency.USD, self.converter), Decimal("200.00"))

    def test_refresh_segment(self):
        account = factories.make_account(self.customer, balance="500")
        self.assertIs(self.customer.refresh_segment(Currency.USD, self.converter), CustomerSegment.STANDARD)
        account.balance = Decimal("20000")
        self.assertIs(self.customer.refresh_segment(Currency.USD, self.converter), CustomerSegment.PREMIUM)
        account.balance = Decimal("200000")
        self.assertIs(self.customer.refresh_segment(Currency.USD, self.converter), CustomerSegment.VIP)


class EmployeeTests(unittest.TestCase):
    def test_service_and_raise(self):
        manager = factories.make_manager()
        self.assertTrue(manager.is_senior(TODAY))
        self.assertFalse(factories.make_teller().is_senior(TODAY))
        self.assertEqual(manager.give_raise(10), Decimal("3300"))
        with self.assertRaises(InvalidDataError):
            manager.give_raise(0)

    def test_years_of_service(self):
        self.assertEqual(factories.make_teller().years_of_service(date(2026, 6, 2)), 2)


class TellerTests(unittest.TestCase):
    def setUp(self):
        self.teller = factories.make_teller()
        self.account = factories.make_account()

    def test_deposit_and_withdrawal(self):
        self.teller.process_deposit(self.account, Decimal("100"), NOW)
        self.teller.process_withdrawal(self.account, Decimal("50"), NOW)
        self.assertEqual(self.account.balance, Decimal("1050"))

    def test_cash_limit(self):
        with self.assertRaises(LimitExceededError):
            self.teller.process_deposit(self.account, Decimal("999999"), NOW)

    def test_withdrawal_requires_funds(self):
        with self.assertRaises(InsufficientFundsError):
            self.teller.process_withdrawal(self.account, Decimal("5000"), NOW)


class LoanOfficerTests(unittest.TestCase):
    def test_assign_and_can_approve(self):
        officer = factories.make_officer(limit="10000")
        application = factories.make_application("12000")
        officer.assign(application)
        self.assertEqual(officer.assigned, [application])
        self.assertFalse(officer.can_approve(application))

    def test_review_approves(self):
        officer = factories.make_officer()
        status = officer.review(factories.make_application(), factories.make_score(700))
        self.assertIs(status, LoanStatus.APPROVED)

    def test_review_rejects_low_score(self):
        application = factories.make_application()
        status = factories.make_officer().review(application, factories.make_score(400))
        self.assertIs(status, LoanStatus.REJECTED)
        self.assertIn("рейтинг", application.reason)

    def test_review_rejects_amount_above_limit(self):
        application = factories.make_application("12000")
        status = factories.make_officer(limit="1000").review(application, factories.make_score(700))
        self.assertIs(status, LoanStatus.REJECTED)


class BranchManagerTests(unittest.TestCase):
    def setUp(self):
        self.manager = factories.make_manager()
        self.employee = factories.make_teller()

    def test_assign_dismiss_and_payroll(self):
        self.manager.assign_employee(self.employee)
        self.assertEqual(self.manager.team_payroll(), Decimal("1000"))
        self.manager.dismiss_employee(self.employee)
        self.assertEqual(self.manager.team_payroll(), Decimal("0"))

    def test_invalid_assignments(self):
        with self.assertRaises(InvalidDataError):
            self.manager.dismiss_employee(self.employee)
        self.manager.assign_employee(self.employee)
        with self.assertRaises(InvalidDataError):
            self.manager.assign_employee(self.employee)


class BeneficiaryTests(unittest.TestCase):
    def test_validity_and_description(self):
        from banksystem.people import Beneficiary

        beneficiary = Beneficiary(name="Иван", account_number="ACC1", relation="друг")
        self.assertTrue(beneficiary.is_valid())
        self.assertIn("друг", beneficiary.describe())
        self.assertFalse(Beneficiary(name=" ", account_number="", relation="x").is_valid())


class DatetimeSanity(unittest.TestCase):
    def test_now_is_datetime(self):
        self.assertIsInstance(NOW, datetime)
