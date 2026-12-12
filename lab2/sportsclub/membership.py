"""Абонементы, скидки, лояльность и посещения."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import (
    GOLD_TIER_POINTS,
    MAX_FREEZE_DAYS,
    MIN_FREEZE_DAYS,
    PERCENT_BASE,
    POINTS_DIVISOR,
    SECONDS_PER_MINUTE,
    SILVER_TIER_POINTS,
)
from sportsclub.enums import LoyaltyTier
from sportsclub.exceptions import (
    InsufficientFundsError,
    InvalidMemberDataError,
    InvalidScheduleError,
    MembershipExpiredError,
    PaymentDeclinedError,
)

if TYPE_CHECKING:
    from sportsclub.facilities import Hall
    from sportsclub.people import Manager, Member


@entity
class MembershipPlan:
    """Тарифный план абонемента."""

    name: str
    monthly_price: Decimal
    duration_days: int
    visits_limit: int | None = None
    includes_pool: bool = False

    def is_unlimited(self) -> bool:
        return self.visits_limit is None

    def total_price(self, months: int) -> Decimal:
        if months <= 0:
            raise InvalidMemberDataError("Количество месяцев должно быть положительным")
        return self.monthly_price * months

    def discounted_price(self, discount: Discount, months: int, today: date) -> Decimal:
        return discount.apply_to(self.total_price(months), today)


@entity
class Membership:
    """Абонемент члена клуба."""

    plan: MembershipPlan
    owner: Member
    start_date: date
    end_date: date
    remaining_visits: int | None = None
    frozen: bool = False

    @staticmethod
    def from_plan(plan: MembershipPlan, owner: Member, start_date: date) -> Membership:
        return Membership(
            plan=plan,
            owner=owner,
            start_date=start_date,
            end_date=start_date + timedelta(days=plan.duration_days),
            remaining_visits=plan.visits_limit,
        )

    def is_active_on(self, day: date) -> bool:
        return not self.frozen and self.start_date <= day <= self.end_date

    def days_left(self, day: date) -> int:
        return max(0, (self.end_date - day).days)

    def consume_visit(self) -> None:
        if self.remaining_visits is None:
            return
        if self.remaining_visits == 0:
            raise MembershipExpiredError("Лимит посещений исчерпан")
        self.remaining_visits -= 1

    def extend(self, days: int) -> None:
        if days <= 0:
            raise InvalidScheduleError("Продление должно быть положительным")
        self.end_date += timedelta(days=days)

    def freeze(self) -> None:
        self.frozen = True

    def unfreeze(self) -> None:
        self.frozen = False


@entity
class Discount:
    """Скидка по промокоду."""

    code: str
    percent: int
    valid_until: date
    max_uses: int
    uses: int = 0

    def is_valid_on(self, day: date) -> bool:
        return self.uses < self.max_uses and day <= self.valid_until

    def remaining_uses(self) -> int:
        return self.max_uses - self.uses

    def apply_to(self, price: Decimal, day: date) -> Decimal:
        if not self.is_valid_on(day):
            raise PaymentDeclinedError("Скидка недействительна")
        self.uses += 1
        return price - price * self.percent / PERCENT_BASE


@entity
class LoyaltyAccount:
    """Бонусный счёт члена клуба."""

    owner: Member
    points: int = 0
    tier: LoyaltyTier = LoyaltyTier.BRONZE

    def earn(self, points: int) -> None:
        if points <= 0:
            raise InvalidMemberDataError("Баллы должны быть положительными")
        self.points += points
        self.refresh_tier()

    def earn_for_payment(self, amount: Decimal) -> int:
        points = int(amount) // POINTS_DIVISOR
        if points > 0:
            self.earn(points)
        return points

    def spend(self, points: int) -> None:
        if points > self.points:
            raise InsufficientFundsError("Недостаточно бонусных баллов")
        self.points -= points
        self.refresh_tier()

    def refresh_tier(self) -> LoyaltyTier:
        if self.points >= GOLD_TIER_POINTS:
            self.tier = LoyaltyTier.GOLD
        elif self.points >= SILVER_TIER_POINTS:
            self.tier = LoyaltyTier.SILVER
        else:
            self.tier = LoyaltyTier.BRONZE
        return self.tier


@entity
class FreezeRequest:
    """Заявка на заморозку абонемента."""

    membership: Membership
    start_date: date
    days: int
    reason: str
    approved: bool = False
    approved_by: Manager | None = None

    def validate(self) -> None:
        if not MIN_FREEZE_DAYS <= self.days <= MAX_FREEZE_DAYS:
            raise InvalidScheduleError("Недопустимая длительность заморозки")

    def end_date(self) -> date:
        return self.start_date + timedelta(days=self.days)

    def overlaps(self, other: FreezeRequest) -> bool:
        return self.start_date < other.end_date() and other.start_date < self.end_date()

    def approve(self, manager: Manager) -> None:
        self.validate()
        self.membership.extend(self.days)
        self.approved = True
        self.approved_by = manager


@entity
class Visit:
    """Посещение клуба."""

    member: Member
    entered_at: datetime
    left_at: datetime | None = None
    hall: Hall | None = None

    def is_open(self) -> bool:
        return self.left_at is None

    def close(self, at: datetime) -> None:
        if at < self.entered_at:
            raise InvalidScheduleError("Выход раньше входа")
        self.left_at = at

    def duration_minutes(self) -> int:
        if self.left_at is None:
            raise InvalidScheduleError("Посещение ещё не завершено")
        return int((self.left_at - self.entered_at).total_seconds()) // SECONDS_PER_MINUTE

    def assign_hall(self, hall: Hall) -> None:
        self.hall = hall
