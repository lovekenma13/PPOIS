from __future__ import annotations

import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

from sportsclub_cli import console
from sportsclub_cli.console import ClubConsole
from sportsclub_cli.context import build_demo_context
from tests.factories import NOW

BOOKING_START = "2026-01-15 12:00"


class ConsoleTestCase(unittest.TestCase):
    def setUp(self):
        self.context = build_demo_context(NOW)
        self.output: list[str] = []

    def run_console(self, *answers: str) -> str:
        inputs = iter(answers)
        app = ClubConsole(self.context, read=lambda prompt: next(inputs), write=self.output.append, clock=lambda: NOW)
        app.run()
        return "\n".join(self.output)


class MenuTests(ConsoleTestCase):
    def test_exit_command_stops_loop(self):
        self.assertIn("До свидания!", self.run_console("0"))

    def test_unknown_command_is_reported(self):
        self.assertIn("Неизвестная команда", self.run_console("77", "0"))

    def test_invalid_number_is_reported(self):
        self.assertIn("Некорректный ввод", self.run_console("3", "abc", "0"))

    def test_invalid_amount_is_reported(self):
        self.assertIn("Некорректный ввод", self.run_console("3", "1", "abc", "0"))

    def test_domain_errors_are_reported(self):
        self.assertIn("Ошибка:", self.run_console("3", "99", "0"))

    def test_main_runs_menu_with_real_input(self):
        with patch("builtins.input", side_effect=["0"]), patch("builtins.print"):
            console.main()


class MemberCommandsTests(ConsoleTestCase):
    def test_list_members_shows_membership_state(self):
        text = self.run_console("1", "0")
        self.assertIn("абонемент активен", text)
        self.assertIn("без абонемента", text)

    def test_register_member_adds_new_member(self):
        text = self.run_console(
            "2", "Ольга", "Новикова", "2000-01-01", "+375291234567", "olga@example.com", "Мама", "+375291234568", "0"
        )
        self.assertIn("Зарегистрирован член клуба №3", text)
        self.assertEqual(len(self.context.club.members), 3)

    def test_register_member_rejects_bad_email(self):
        text = self.run_console("2", "Ольга", "Новикова", "2000-01-01", "+375291234567", "нет", "Мама", "+37529", "0")
        self.assertIn("Ошибка:", text)
        self.assertEqual(len(self.context.club.members), 2)

    def test_deposit_increases_balance(self):
        self.run_console("3", "2", "50", "0")
        self.assertEqual(self.context.club.find_member(2).wallet_balance, Decimal("350"))

    def test_buy_membership_activates_member(self):
        text = self.run_console("4", "2", "Стандарт", "1", "0")
        self.assertIn("Абонемент действует до", text)
        self.assertTrue(self.context.club.find_member(2).has_active_membership(NOW.date()))

    def test_buy_membership_by_plan_number(self):
        text = self.run_console("4", "2", "2", "1", "0")
        self.assertIn("1. Стандарт", text)
        self.assertEqual(self.context.club.find_member(2).membership.plan.name, "Бассейн 8")

    def test_buy_membership_with_unknown_plan_number_is_reported(self):
        self.assertIn("Тариф не найден: 9", self.run_console("4", "2", "9", "1", "0"))

    def test_submit_certificate_enables_check_in(self):
        text = self.run_console("5", "2", "Доктор Иванов", "0")
        self.assertIn("Справка действует до", text)
        self.assertIsNotNone(self.context.club.find_member(2).medical_certificate)


class ServiceCommandsTests(ConsoleTestCase):
    def test_check_in_and_report(self):
        text = self.run_console("6", "1", "12", "0")
        self.assertIn("отмечен", text)
        self.assertIn("Посещений: 1", text)
        self.assertEqual(len(self.context.visits), 1)

    def test_check_in_without_membership_fails(self):
        self.assertIn("Ошибка:", self.run_console("6", "2", "0"))

    def test_book_hall_creates_reservation(self):
        text = self.run_console("7", "Тренажёрный зал", BOOKING_START, "60", "1", "5", "0")
        self.assertIn("Зал забронирован", text)
        self.assertEqual(len(self.context.calendars["Тренажёрный зал"].reservations), 1)

    def test_book_hall_shows_hall_names_and_accepts_number(self):
        text = self.run_console("7", "2", BOOKING_START, "60", "1", "5", "0")
        self.assertIn("1. Тренажёрный зал", text)
        self.assertIn("2. Бассейн", text)
        self.assertEqual(len(self.context.calendars["Бассейн"].reservations), 1)

    def test_book_hall_with_unknown_hall_is_reported(self):
        self.assertIn("Зал не найден", self.run_console("7", "9", "0"))

    def test_book_hall_rejects_overlap(self):
        self.run_console("7", "Тренажёрный зал", BOOKING_START, "60", "1", "5", "0")
        text = self.run_console("7", "Тренажёрный зал", BOOKING_START, "60", "1", "5", "0")
        self.assertIn("Зал занят", text)

    def test_enroll_in_session_adds_participant(self):
        text = self.run_console("8", "1", "1", "0")
        self.assertIn("Вы записаны", text)
        self.assertEqual(len(self.context.schedule.sessions[0].participants), 1)

    def test_rent_equipment_gives_item(self):
        text = self.run_console("9", "Гантели", "1", "0")
        self.assertIn("Выдано: Гантели", text)

    def test_rent_equipment_shows_names_and_accepts_number(self):
        text = self.run_console("9", "2", "1", "0")
        self.assertIn("1. Гантели", text)
        self.assertIn("Выдано: Коврик", text)

    def test_rent_unknown_equipment_fails(self):
        self.assertIn("Ошибка:", self.run_console("9", "Штанга", "1", "0"))

    def test_buy_from_shop_charges_member(self):
        text = self.run_console("10", "W-1", "1", "2", "0")
        self.assertIn("оплачена", text)
        self.assertEqual(self.context.shop["W-1"].stock, 3)

    def test_buy_unknown_item_is_reported(self):
        self.assertIn("Товар не найден", self.run_console("10", "X-1", "0"))

    def test_join_competition_confirms_entry(self):
        text = self.run_console("11", "1", "0")
        self.assertIn("подтверждена", text)
        self.assertEqual(self.context.competition.open_places(), 7)

    def test_join_competition_twice_fails(self):
        self.run_console("11", "1", "0")
        self.assertIn("Ошибка:", self.run_console("11", "1", "0"))


class ContextTests(unittest.TestCase):
    def test_demo_context_contains_ready_to_use_data(self):
        context = build_demo_context(datetime(2026, 1, 15, 10, 0))
        self.assertEqual(len(context.club.members), 2)
        self.assertEqual(len(context.schedule.sessions), 1)
        self.assertEqual(len(context.inventory.items), 2)
        self.assertTrue(context.club.find_member(1).has_active_membership(NOW.date()))
