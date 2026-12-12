"""Здоровье членов клуба: справки, замеры, травмы, питание."""
from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import (
    CALORIE_TOLERANCE_PERCENT,
    CALORIES_PER_GRAM_CARBS,
    CALORIES_PER_GRAM_FAT,
    CALORIES_PER_GRAM_PROTEIN,
    CM_PER_METER,
    HEALTHY_BMI_MAX,
    HEALTHY_BMI_MIN,
    MEDICAL_VALIDITY_DAYS,
    PERCENT_BASE,
)
from sportsclub.exceptions import InvalidMemberDataError, InvalidScheduleError

if TYPE_CHECKING:
    from sportsclub.people import Member


@entity
class MedicalCertificate:
    """Медицинская справка о допуске к занятиям."""

    doctor_name: str
    issued_on: date
    valid_until: date
    allows_sports: bool = True

    def is_valid_on(self, day: date) -> bool:
        return self.allows_sports and self.issued_on <= day <= self.valid_until

    def days_left(self, day: date) -> int:
        return max(0, (self.valid_until - day).days)

    def renew(self, issued_on: date) -> None:
        self.issued_on = issued_on
        self.valid_until = issued_on + timedelta(days=MEDICAL_VALIDITY_DAYS)


@entity
class BodyMeasurement:
    """Замер параметров тела."""

    member: Member
    measured_on: date
    weight_kg: float
    height_cm: float
    body_fat_percent: float

    def body_mass_index(self) -> float:
        height_m = self.height_cm / CM_PER_METER
        return self.weight_kg / (height_m * height_m)

    def is_healthy_bmi(self) -> bool:
        return HEALTHY_BMI_MIN <= self.body_mass_index() <= HEALTHY_BMI_MAX

    def fat_mass_kg(self) -> float:
        return self.weight_kg * self.body_fat_percent / PERCENT_BASE

    def weight_change_since(self, previous: BodyMeasurement) -> float:
        if previous.member is not self.member:
            raise InvalidMemberDataError("Замеры относятся к разным людям")
        return self.weight_kg - previous.weight_kg


@entity
class InjuryRecord:
    """Запись о травме."""

    member: Member
    description: str
    injured_on: date
    recovered_on: date | None = None

    def is_active_on(self, day: date) -> bool:
        return self.injured_on <= day and (self.recovered_on is None or day < self.recovered_on)

    def mark_recovered(self, day: date) -> None:
        if day < self.injured_on:
            raise InvalidScheduleError("Выздоровление раньше травмы")
        self.recovered_on = day

    def recovery_days(self) -> int:
        if self.recovered_on is None:
            raise InvalidScheduleError("Травма ещё не вылечена")
        return (self.recovered_on - self.injured_on).days


@entity
class NutritionPlan:
    """План питания."""

    member: Member
    daily_calories: int
    protein_grams: int
    carbs_grams: int
    fat_grams: int

    def macro_calories(self) -> int:
        return (
            self.protein_grams * CALORIES_PER_GRAM_PROTEIN
            + self.carbs_grams * CALORIES_PER_GRAM_CARBS
            + self.fat_grams * CALORIES_PER_GRAM_FAT
        )

    def is_balanced(self) -> bool:
        difference = abs(self.macro_calories() - self.daily_calories)
        return difference * PERCENT_BASE <= self.daily_calories * CALORIE_TOLERANCE_PERCENT

    def adjust_calories(self, delta: int) -> None:
        if self.daily_calories + delta <= 0:
            raise InvalidMemberDataError("Калорийность должна быть положительной")
        self.daily_calories += delta
