import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal

from sportsclub.enums import EquipmentCondition
from sportsclub.equipment import Inventory, MaintenanceRecord
from sportsclub.exceptions import DuplicateRecordError, EquipmentUnavailableError, InvalidScheduleError
from tests import factories
from tests.factories import NOW, TODAY


class EquipmentTests(unittest.TestCase):
    def setUp(self):
        self.item = factories.make_equipment()

    def test_usability_changes_with_breakage_and_repair(self):
        self.assertTrue(self.item.is_usable())
        self.item.mark_broken()
        self.assertFalse(self.item.is_usable())
        self.item.repair()
        self.assertIs(self.item.condition, EquipmentCondition.GOOD)

    def test_age_and_current_value(self):
        self.assertEqual(self.item.age_years(TODAY), 6)
        self.assertEqual(self.item.current_value(TODAY), Decimal("200"))
        self.assertEqual(self.item.current_value(date(2040, 1, 1)), Decimal("0"))

    def test_log_usage_wears_out_item(self):
        self.item.log_usage(10.0)
        self.assertIs(self.item.condition, EquipmentCondition.GOOD)
        self.item.log_usage(1000.0)
        self.assertIs(self.item.condition, EquipmentCondition.WORN)

    def test_log_usage_rejects_non_positive_hours(self):
        with self.assertRaises(InvalidScheduleError):
            self.item.log_usage(0)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory(location=factories.make_hall())
        self.inventory.add_item(factories.make_equipment("SN-1"))
        self.member = factories.make_member()

    def test_add_item_rejects_duplicate_serial(self):
        with self.assertRaises(DuplicateRecordError):
            self.inventory.add_item(factories.make_equipment("SN-1"))

    def test_rent_marks_item_as_unavailable(self):
        rental = self.inventory.rent("Гантели", self.member, NOW, NOW + timedelta(days=1))
        self.assertTrue(rental.is_active())
        with self.assertRaises(EquipmentUnavailableError):
            self.inventory.find_available("Гантели")

    def test_find_available_fails_for_unknown_or_broken_item(self):
        with self.assertRaises(EquipmentUnavailableError):
            self.inventory.find_available("Штанга")
        self.inventory.items[0].mark_broken()
        with self.assertRaises(EquipmentUnavailableError):
            self.inventory.find_available("Гантели")

    def test_return_item_charges_overdue_fee(self):
        rental = self.inventory.rent("Гантели", self.member, NOW, NOW + timedelta(days=1))
        fee = self.inventory.return_item(rental, NOW + timedelta(days=4))
        self.assertEqual(fee, Decimal("15"))
        self.assertFalse(rental.is_active())
        self.assertEqual(self.inventory.find_available("Гантели").serial_number, "SN-1")


class EquipmentRentalTests(unittest.TestCase):
    def setUp(self):
        inventory = Inventory(location=factories.make_hall(), items=[factories.make_equipment()])
        self.rental = inventory.rent("Гантели", factories.make_member(), NOW, NOW + timedelta(hours=2))

    def test_overdue_logic(self):
        self.assertFalse(self.rental.is_overdue(NOW))
        self.assertEqual(self.rental.overdue_days(NOW), 0)
        later = NOW + timedelta(days=3)
        self.assertTrue(self.rental.is_overdue(later))
        self.assertEqual(self.rental.overdue_days(later), 2)
        self.assertEqual(self.rental.overdue_fee(later), Decimal("10"))

    def test_closed_rental_is_not_overdue(self):
        self.rental.close(NOW)
        self.assertFalse(self.rental.is_overdue(NOW + timedelta(days=5)))


class MaintenanceRecordTests(unittest.TestCase):
    def setUp(self):
        self.equipment = factories.make_equipment()
        self.record = MaintenanceRecord(
            equipment=self.equipment, technician=factories.make_receptionist(), performed_on=TODAY, cost=Decimal("600")
        )

    def test_apply_repairs_equipment(self):
        self.equipment.mark_broken()
        self.record.apply()
        self.assertTrue(self.equipment.is_usable())

    def test_expensive_and_summary(self):
        self.assertTrue(self.record.is_expensive())
        self.assertIn("Гантели", self.record.summary())

    def test_total_with_sums_only_same_equipment(self):
        same = MaintenanceRecord(
            equipment=self.equipment, technician=factories.make_receptionist(), performed_on=TODAY, cost=Decimal("50")
        )
        other = MaintenanceRecord(
            equipment=factories.make_equipment("SN-2"),
            technician=factories.make_receptionist(),
            performed_on=TODAY,
            cost=Decimal("70"),
        )
        self.assertEqual(self.record.total_with(same), Decimal("650"))
        self.assertEqual(self.record.total_with(other), Decimal("0"))


class DatetimeSanityTests(unittest.TestCase):
    def test_now_is_datetime(self):
        self.assertIsInstance(NOW, datetime)
