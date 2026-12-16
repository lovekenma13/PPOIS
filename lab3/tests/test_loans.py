from __future__ import annotations

import unittest
from datetime import date, timedelta
from decimal import Decimal

from banksystem.enums import LoanStatus, RiskLevel
from banksystem.exceptions import InvalidDataError, LoanRejectedError
from banksystem.loans import Collateral, Installment, Loan, LoanPayment
from tests import factories
from tests.factories import NOW, TODAY


class LoanProductTests(unittest.TestCase):
    def setUp(self):
        self.product = factories.make_product()

    def test_monthly_payment_and_overpayment(self):
        payment = self.product.monthly_payment(Decimal("12000"), 12)
        self.assertAlmostEqual(float(payment), 1066.19, places=2)
        self.assertGreater(self.product.total_overpayment(Decimal("12000"), 12), Decimal("0"))

    def test_zero_rate_is_linear(self):
        self.product.annual_rate = Decimal("0")
        self.assertEqual(self.product.monthly_payment(Decimal("1200"), 12), Decimal("100.00"))

    def test_availability_depends_on_score(self):
        self.assertTrue(self.product.is_available_for(factories.make_score(700)))
        self.assertFalse(self.product.is_available_for(factories.make_score(500)))


class CreditScoreTests(unittest.TestCase):
    def test_rating_levels(self):
        self.assertIs(factories.make_score(700).rating(), RiskLevel.LOW)
        self.assertIs(factories.make_score(600).rating(), RiskLevel.MEDIUM)
        self.assertIs(factories.make_score(400).rating(), RiskLevel.HIGH)
        self.assertTrue(factories.make_score(700).is_good())

    def test_adjust_is_clamped(self):
        score = factories.make_score(840)
        self.assertEqual(score.adjust(100, TODAY), 850)
        self.assertEqual(score.adjust(-1000, TODAY), 300)


class LoanApplicationTests(unittest.TestCase):
    def test_validate_limits(self):
        factories.make_application().validate()
        with self.assertRaises(LoanRejectedError):
            factories.make_application("999999").validate()
        with self.assertRaises(LoanRejectedError):
            factories.make_application(months=99).validate()

    def test_approve_and_reject(self):
        officer = factories.make_officer()
        application = factories.make_application()
        application.approve(officer)
        self.assertIs(application.status, LoanStatus.APPROVED)
        application.reject(officer, "причина")
        self.assertEqual(application.reason, "причина")
        self.assertGreater(application.monthly_payment(), Decimal("0"))


class InstallmentTests(unittest.TestCase):
    def setUp(self):
        self.installment = Installment(number=1, due_date=TODAY, amount=Decimal("1000"))

    def test_overdue_and_penalty(self):
        later = TODAY + timedelta(days=10)
        self.assertEqual(self.installment.overdue_days(TODAY), 0)
        self.assertTrue(self.installment.is_overdue(later))
        self.assertEqual(self.installment.penalty(later), Decimal("10.00"))

    def test_paid_installment_has_no_overdue(self):
        self.installment.mark_paid()
        self.assertEqual(self.installment.overdue_days(TODAY + timedelta(days=5)), 0)


class LoanPaymentTests(unittest.TestCase):
    def test_totals(self):
        payment = LoanPayment(installment_number=1, amount=Decimal("100"), paid_on=TODAY, penalty=Decimal("5"))
        self.assertEqual(payment.total(), Decimal("105"))
        self.assertTrue(payment.was_late())
        self.assertFalse(LoanPayment(installment_number=2, amount=Decimal("1"), paid_on=TODAY).was_late())


class LoanTests(unittest.TestCase):
    def setUp(self):
        application = factories.make_application("1200", 3)
        application.approve(factories.make_officer())
        self.loan = Loan.issue(application, TODAY)
        self.account = factories.make_account(balance="5000")

    def test_issue_builds_schedule(self):
        self.assertEqual(len(self.loan.installments), 3)
        self.assertEqual(self.loan.installments[0].due_date, TODAY + timedelta(days=30))
        self.assertFalse(self.loan.is_paid())

    def test_issue_requires_approval(self):
        with self.assertRaises(LoanRejectedError):
            Loan.issue(factories.make_application(), TODAY)

    def test_pay_all_installments(self):
        for _ in range(3):
            self.loan.pay_next(self.account, NOW)
        self.assertTrue(self.loan.is_paid())
        self.assertEqual(self.loan.progress_percent(), Decimal("100"))
        self.assertEqual(len(self.loan.payments), 3)
        with self.assertRaises(InvalidDataError):
            self.loan.pay_next(self.account, NOW)

    def test_late_payment_adds_penalty(self):
        late = NOW + timedelta(days=60)
        payment = self.loan.pay_next(self.account, late)
        self.assertTrue(payment.was_late())
        self.assertLess(self.account.balance, Decimal("5000") - self.loan.installments[0].amount)

    def test_next_installment(self):
        self.assertEqual(self.loan.next_installment().number, 1)


class CollateralTests(unittest.TestCase):
    def setUp(self):
        self.collateral = Collateral(description="Квартира", value=Decimal("10000"), owner=factories.make_customer())

    def test_loan_to_value(self):
        self.assertEqual(self.collateral.loan_to_value_percent(Decimal("5000")), Decimal("50"))
        self.assertTrue(self.collateral.covers(Decimal("8000")))
        self.assertFalse(self.collateral.covers(Decimal("9000")))

    def test_invalid_value(self):
        self.collateral.value = Decimal("0")
        with self.assertRaises(InvalidDataError):
            self.collateral.covers(Decimal("1"))


class SanityTests(unittest.TestCase):
    def test_date_type(self):
        self.assertIsInstance(TODAY, date)
