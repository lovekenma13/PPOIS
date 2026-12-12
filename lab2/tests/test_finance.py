import unittest
from datetime import datetime, timedelta
from decimal import Decimal

from sportsclub.enums import PaymentMethod, PaymentStatus
from sportsclub.exceptions import InsufficientFundsError, InvalidMemberDataError, PaymentDeclinedError
from sportsclub.finance import Budget, Invoice, InvoiceItem, Payment, PayrollRecord, Refund
from tests import factories
from tests.factories import NOW, TODAY


def make_payment(member, amount: str = "100", method: PaymentMethod = PaymentMethod.WALLET) -> Payment:
    return Payment(member=member, amount=Decimal(amount), method=method)


class PaymentTests(unittest.TestCase):
    def setUp(self):
        self.member = factories.make_member()

    def test_wallet_payment_withdraws_money(self):
        payment = make_payment(self.member)
        payment.process(NOW)
        self.assertIs(payment.status, PaymentStatus.COMPLETED)
        self.assertEqual(self.member.wallet_balance, Decimal("900"))

    def test_card_payment_does_not_touch_wallet(self):
        make_payment(self.member, method=PaymentMethod.CARD).process(NOW)
        self.assertEqual(self.member.wallet_balance, Decimal("1000"))

    def test_wallet_payment_requires_funds(self):
        with self.assertRaises(InsufficientFundsError):
            make_payment(self.member, "5000").process(NOW)

    def test_process_twice_is_rejected(self):
        payment = make_payment(self.member)
        payment.process(NOW)
        with self.assertRaises(PaymentDeclinedError):
            payment.process(NOW)

    def test_decline_refund_flags(self):
        payment = make_payment(self.member)
        payment.decline()
        self.assertFalse(payment.is_refundable())
        done = make_payment(self.member)
        done.process(NOW)
        self.assertTrue(done.is_refundable())
        done.mark_refunded()
        self.assertIs(done.status, PaymentStatus.REFUNDED)


class InvoiceTests(unittest.TestCase):
    def setUp(self):
        self.invoice = Invoice(member=factories.make_member(), issued_on=TODAY, due_on=TODAY + timedelta(days=5))
        self.invoice.add_item(InvoiceItem(description="Абонемент", quantity=2, unit_price=Decimal("100")))

    def test_item_and_invoice_totals(self):
        self.assertEqual(self.invoice.items[0].total(), Decimal("200"))
        self.assertEqual(self.invoice.total(), Decimal("200"))

    def test_add_item_rejects_zero_quantity(self):
        with self.assertRaises(InvalidMemberDataError):
            self.invoice.add_item(InvoiceItem(description="x", quantity=0, unit_price=Decimal("1")))

    def test_overdue_and_late_fee(self):
        late_day = TODAY + timedelta(days=6)
        self.assertFalse(self.invoice.is_overdue(TODAY))
        self.assertEqual(self.invoice.late_fee(TODAY), Decimal("0"))
        self.assertTrue(self.invoice.is_overdue(late_day))
        self.assertEqual(self.invoice.late_fee(late_day), Decimal("10"))

    def test_pay_requires_enough_money(self):
        member = self.invoice.member
        with self.assertRaises(PaymentDeclinedError):
            self.invoice.pay(make_payment(member, "150"), TODAY)
        self.invoice.pay(make_payment(member, "200"), TODAY)
        self.assertTrue(self.invoice.paid)


class RefundTests(unittest.TestCase):
    def setUp(self):
        self.member = factories.make_member()
        self.payment = make_payment(self.member)
        self.payment.process(NOW)
        self.manager = factories.make_manager()

    def test_approved_refund_returns_money(self):
        refund = Refund(payment=self.payment, amount=Decimal("100"), reason="отмена")
        refund.approve(self.manager)
        refund.apply()
        self.assertEqual(self.member.wallet_balance, Decimal("1000"))
        self.assertIs(self.payment.status, PaymentStatus.REFUNDED)

    def test_refund_above_payment_is_rejected(self):
        refund = Refund(payment=self.payment, amount=Decimal("500"), reason="ошибка")
        with self.assertRaises(PaymentDeclinedError):
            refund.approve(self.manager)

    def test_refund_of_unpaid_payment_is_rejected(self):
        refund = Refund(payment=make_payment(self.member), amount=Decimal("10"), reason="ошибка")
        with self.assertRaises(PaymentDeclinedError):
            refund.validate()

    def test_apply_requires_approval(self):
        refund = Refund(payment=self.payment, amount=Decimal("10"), reason="ошибка")
        with self.assertRaises(PaymentDeclinedError):
            refund.apply()


class PayrollRecordTests(unittest.TestCase):
    def test_gross_tax_and_net(self):
        record = PayrollRecord(
            staff=factories.make_receptionist(), period_start=TODAY, bonus=Decimal("100"), penalty=Decimal("50")
        )
        self.assertEqual(record.gross(), Decimal("1250"))
        self.assertEqual(record.tax(), Decimal("162.5"))
        self.assertEqual(record.net(), Decimal("1087.5"))


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.budget = Budget(name="Январь")

    def test_income_and_expenses_change_balance(self):
        self.budget.register_income(Decimal("500"))
        self.budget.register_expense(Decimal("200"))
        self.assertEqual(self.budget.balance(), Decimal("300"))
        self.assertFalse(self.budget.is_deficit())

    def test_deficit_when_expenses_exceed_income(self):
        self.budget.register_expense(Decimal("10"))
        self.assertTrue(self.budget.is_deficit())

    def test_non_positive_amounts_are_rejected(self):
        with self.assertRaises(InvalidMemberDataError):
            self.budget.register_income(Decimal("0"))
        with self.assertRaises(InvalidMemberDataError):
            self.budget.register_expense(Decimal("-1"))


class DatetimeSanityTests(unittest.TestCase):
    def test_now_is_datetime(self):
        self.assertIsInstance(NOW, datetime)
