import unittest
from datetime import date, timedelta

from sportsclub.exceptions import InvalidMemberDataError, InvalidScheduleError
from sportsclub.health import BodyMeasurement, InjuryRecord, NutritionPlan
from tests import factories
from tests.factories import TODAY


class MedicalCertificateTests(unittest.TestCase):
    def setUp(self):
        self.certificate = factories.make_certificate(valid_days=20)

    def test_validity_and_days_left(self):
        self.assertTrue(self.certificate.is_valid_on(TODAY))
        self.assertEqual(self.certificate.days_left(TODAY), 20)
        self.assertEqual(self.certificate.days_left(TODAY + timedelta(days=90)), 0)

    def test_certificate_without_permission_is_invalid(self):
        self.certificate.allows_sports = False
        self.assertFalse(self.certificate.is_valid_on(TODAY))

    def test_renew_sets_new_period(self):
        self.certificate.renew(date(2026, 2, 1))
        self.assertEqual(self.certificate.valid_until, date(2027, 2, 1))


class BodyMeasurementTests(unittest.TestCase):
    def setUp(self):
        self.member = factories.make_member()
        self.measurement = BodyMeasurement(
            member=self.member, measured_on=TODAY, weight_kg=70.0, height_cm=175.0, body_fat_percent=20.0
        )

    def test_body_mass_index_and_health(self):
        self.assertAlmostEqual(self.measurement.body_mass_index(), 22.86, places=2)
        self.assertTrue(self.measurement.is_healthy_bmi())
        self.measurement.weight_kg = 110.0
        self.assertFalse(self.measurement.is_healthy_bmi())

    def test_fat_mass(self):
        self.assertEqual(self.measurement.fat_mass_kg(), 14.0)

    def test_weight_change_since_previous(self):
        previous = BodyMeasurement(
            member=self.member, measured_on=TODAY, weight_kg=75.0, height_cm=175.0, body_fat_percent=22.0
        )
        self.assertEqual(self.measurement.weight_change_since(previous), -5.0)

    def test_weight_change_rejects_other_person(self):
        stranger = BodyMeasurement(
            member=factories.make_member(2), measured_on=TODAY, weight_kg=75.0, height_cm=175.0, body_fat_percent=22.0
        )
        with self.assertRaises(InvalidMemberDataError):
            self.measurement.weight_change_since(stranger)


class InjuryRecordTests(unittest.TestCase):
    def setUp(self):
        self.injury = InjuryRecord(member=factories.make_member(), description="растяжение", injured_on=TODAY)

    def test_active_until_recovery(self):
        self.assertTrue(self.injury.is_active_on(TODAY + timedelta(days=5)))
        self.assertFalse(self.injury.is_active_on(TODAY - timedelta(days=1)))
        self.injury.mark_recovered(TODAY + timedelta(days=10))
        self.assertFalse(self.injury.is_active_on(TODAY + timedelta(days=11)))
        self.assertEqual(self.injury.recovery_days(), 10)

    def test_recovery_before_injury_is_rejected(self):
        with self.assertRaises(InvalidScheduleError):
            self.injury.mark_recovered(TODAY - timedelta(days=1))

    def test_recovery_days_requires_recovery(self):
        with self.assertRaises(InvalidScheduleError):
            self.injury.recovery_days()


class NutritionPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = NutritionPlan(
            member=factories.make_member(), daily_calories=2000, protein_grams=150, carbs_grams=200, fat_grams=67
        )

    def test_macro_calories_and_balance(self):
        self.assertEqual(self.plan.macro_calories(), 2003)
        self.assertTrue(self.plan.is_balanced())
        self.plan.fat_grams = 120
        self.assertFalse(self.plan.is_balanced())

    def test_adjust_calories(self):
        self.plan.adjust_calories(-300)
        self.assertEqual(self.plan.daily_calories, 1700)
        with self.assertRaises(InvalidMemberDataError):
            self.plan.adjust_calories(-5000)
