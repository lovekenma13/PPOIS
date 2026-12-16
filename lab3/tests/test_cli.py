from __future__ import annotations

import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

from banksystem.enums import Currency
from banksystem_cli import console
from banksystem_cli.console import BankConsole
from banksystem_cli.context import DEMO_CARD_NUMBER, DEMO_PIN, build_demo_context
from tests.factories import NOW


class ConsoleTestCase(unittest.TestCase):
    def setUp(self):
        self.context = build_demo_context(NOW)
        self.output: list[str] = []

    def run_console(self, *answers: str) -> str:
        inputs = iter(answers)
        app = BankConsole(self.context, read=lambda prompt: next(inputs), write=self.output.append, clock=lambda: NOW)
        app.run()
        return "\n".join(self.output)

    def balance(self, number: str) -> Decimal:
        return self.context.bank.find_account(number).balance


class MenuTests(ConsoleTestCase):
    def test_exit(self):
        self.assertIn("До свидания!", self.run_console("0"))

    def test_unknown_command(self):
        self.assertIn("Неизвестная команда", self.run_console("77", "0"))

    def test_invalid_number_input(self):
        self.assertIn("Некорректный ввод", self.run_console("4", "ACC000001", "abc", "0"))

    def test_domain_error_is_reported(self):
        self.assertIn("Ошибка:", self.run_console("4", "NOPE", "0"))

    def test_main_uses_real_input(self):
        with patch("builtins.input", side_effect=["0"]), patch("builtins.print"):
            console.main()


class CustomerCommandsTests(ConsoleTestCase):
    def test_list_customers(self):
        text = self.run_console("1", "0")
        self.assertIn("ACC000001: 1000 USD", text)
        self.assertIn("ACC000002: 500 BYN", text)

    def register(self, birth_date: str, email: str = "olga@example.com") -> str:
        person = ("Ольга", "Новикова", birth_date, "+375291234567", email, "AB7654321")
        return self.run_console("2", *person, "ул. Мира, 5", "Минск", "220001", "0")

    def test_register_customer(self):
        self.assertIn("Клиент зарегистрирован: C3", self.register("2000-01-01"))
        self.assertEqual(len(self.context.bank.customers), 3)

    def test_register_minor_is_rejected(self):
        self.assertIn("совершеннолетним", self.register("2015-01-01"))

    def test_register_with_bad_email_is_rejected(self):
        self.assertIn("Ошибка:", self.register("2000-01-01", "нет"))

    def test_open_account_with_currency_number(self):
        text = self.run_console("3", "C1", "2", "0")
        self.assertIn("Открыт счёт ACC000003 (EUR)", text)
        self.assertIn("1. USD, 2. EUR, 3. BYN", text)

    def test_open_account_with_invalid_currency(self):
        self.assertIn("Некорректный ввод", self.run_console("3", "C1", "XXX", "0"))


class MoneyCommandsTests(ConsoleTestCase):
    def test_cash_deposit_and_withdrawal(self):
        self.run_console("4", "ACC000001", "200", "5", "ACC000001", "50", "0")
        self.assertEqual(self.balance("ACC000001"), Decimal("1150"))
        self.assertEqual(len(self.context.bank.ledger.entries), 4)

    def test_cash_limit_is_enforced(self):
        self.assertIn("лимит", self.run_console("4", "ACC000001", "999999", "0"))

    def test_transfer_with_conversion(self):
        text = self.run_console("6", "ACC000001", "ACC000002", "100", "0")
        self.assertIn("комиссия 0", text)
        self.assertEqual(self.balance("ACC000002"), Decimal("820.00"))

    def test_transfer_without_funds(self):
        self.assertIn("Недостаточно", self.run_console("6", "ACC000002", "ACC000001", "99999", "0"))

    def test_statement_and_report(self):
        text = self.run_console("10", "ACC000001", "12", "0")
        self.assertIn("deposit: 1000", text)
        self.assertIn("Крупнейшая операция", text)

    def test_empty_report(self):
        self.context.bank.ledger.entries.clear()
        self.assertIn("Операций: 0", self.run_console("12", "0"))

    def test_conversion(self):
        text = self.run_console("11", "10", "1", "3", "0")
        self.assertIn("10 USD = 32.00 BYN", text)


class LoanAndDepositTests(ConsoleTestCase):
    def test_loan_is_approved_and_credited(self):
        text = self.run_console("7", "C1", "1", "1200", "12", "ACC000001", "0")
        self.assertIn("Кредит выдан", text)
        self.assertEqual(self.balance("ACC000001"), Decimal("2200"))
        self.assertEqual(len(self.context.loans), 1)

    def test_loan_is_rejected_for_low_score(self):
        text = self.run_console("7", "C2", "Потребительский", "1000", "12", "0")
        self.assertIn("Кредит отклонён", text)
        self.assertEqual(self.context.loans, [])

    def test_loan_for_customer_without_score_uses_default(self):
        self.context.scores.pop("C1")
        self.assertIn("Кредит выдан", self.run_console("7", "C1", "1", "1200", "12", "ACC000001", "0"))

    def test_loan_above_product_limit(self):
        self.assertIn("пределов", self.run_console("7", "C1", "1", "999999", "12", "0"))

    def test_open_deposit(self):
        text = self.run_console("8", "C1", "1", "500", "ACC000001", "0")
        self.assertIn("Вклад открыт до", text)
        self.assertEqual(self.balance("ACC000001"), Decimal("500"))
        self.assertEqual(len(self.context.deposits), 1)

    def test_deposit_below_minimum(self):
        self.assertIn("Минимальная сумма", self.run_console("8", "C1", "2", "500", "0"))

    def test_unknown_deposit_product(self):
        self.assertIn("Вклад не найден", self.run_console("8", "C1", "Нет такого", "0"))


class CardCommandsTests(ConsoleTestCase):
    def test_card_payment(self):
        text = self.run_console("9", DEMO_CARD_NUMBER, DEMO_PIN, "100", "0")
        self.assertIn("остаток 900", text)

    def test_unknown_card(self):
        self.assertIn("Карта не найдена", self.run_console("9", "0000", "0"))

    def test_wrong_pin(self):
        self.assertIn("Неверный PIN", self.run_console("9", DEMO_CARD_NUMBER, "0000", "0"))


class ContextTests(unittest.TestCase):
    def test_demo_context(self):
        context = build_demo_context(datetime(2026, 1, 15, 10, 0))
        self.assertEqual(len(context.bank.customers), 2)
        self.assertEqual(context.bank.find_account("ACC000001").currency, Currency.USD)
        self.assertIn(DEMO_CARD_NUMBER, context.cards)
