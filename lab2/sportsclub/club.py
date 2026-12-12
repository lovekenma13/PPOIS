"""Спортивный клуб как агрегат всей предметной области."""
from __future__ import annotations

from collections import Counter
from dataclasses import field
from datetime import date
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.exceptions import DuplicateRecordError, InvalidMemberDataError, PlanNotFoundError
from sportsclub.membership import Membership, MembershipPlan, Visit

if TYPE_CHECKING:
    from sportsclub.facilities import Address, Hall
    from sportsclub.people import Member, Staff


@entity
class SportsClub:
    """Спортивный клуб: члены, сотрудники, тарифы и залы."""

    name: str
    address: Address
    members: dict[int, Member] = field(default_factory=dict)
    staff: list[Staff] = field(default_factory=list)
    plans: dict[str, MembershipPlan] = field(default_factory=dict)
    halls: list[Hall] = field(default_factory=list)

    def register_member(self, member: Member) -> None:
        if member.member_id in self.members:
            raise DuplicateRecordError("Член клуба с таким номером уже есть")
        self.members[member.member_id] = member

    def find_member(self, member_id: int) -> Member:
        if member_id not in self.members:
            raise InvalidMemberDataError("Член клуба не найден")
        return self.members[member_id]

    def hire(self, employee: Staff) -> None:
        self.staff.append(employee)

    def add_plan(self, plan: MembershipPlan) -> None:
        self.plans[plan.name] = plan

    def add_hall(self, hall: Hall) -> None:
        self.halls.append(hall)

    def find_hall(self, name: str) -> Hall:
        for hall in self.halls:
            if hall.name == name:
                return hall
        raise InvalidMemberDataError("Зал не найден")

    def sell_membership(self, member_id: int, plan_name: str, today: date, months: int = 1) -> Membership:
        if plan_name not in self.plans:
            raise PlanNotFoundError(f"Тариф не найден: {plan_name}")
        member = self.find_member(member_id)
        plan = self.plans[plan_name]
        member.withdraw(plan.total_price(months))
        membership = Membership.from_plan(plan, member, today)
        member.attach_membership(membership)
        return membership

    def active_members(self, today: date) -> list[Member]:
        return [member for member in self.members.values() if member.has_active_membership(today)]


@entity
class AttendanceReport:
    """Отчёт о посещаемости клуба за период."""

    club: SportsClub
    period_start: date
    period_end: date
    visits: list[Visit] = field(default_factory=list)

    def add_visit(self, visit: Visit) -> None:
        if not self.period_start <= visit.entered_at.date() <= self.period_end:
            raise InvalidMemberDataError("Посещение вне периода отчёта")
        self.visits.append(visit)

    def total_visits(self) -> int:
        return len(self.visits)

    def unique_visitors(self) -> int:
        return len({visit.member.member_id for visit in self.visits})

    def average_duration_minutes(self) -> float:
        closed = [visit.duration_minutes() for visit in self.visits if not visit.is_open()]
        return sum(closed) / len(closed) if closed else 0.0

    def busiest_hour(self) -> int | None:
        hours = Counter(visit.entered_at.hour for visit in self.visits)
        return hours.most_common(1)[0][0] if hours else None
