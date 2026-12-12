"""Люди клуба: члены, сотрудники, тренеры."""
from __future__ import annotations

from dataclasses import field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from sportsclub.base import entity
from sportsclub.constants import (
    ADULT_AGE,
    DAYS_PER_YEAR,
    DEFAULT_MAX_CLIENTS,
    MIN_PHONE_LENGTH,
    MINUTES_PER_HOUR,
    PERCENT_BASE,
    SENIOR_YEARS_OF_SERVICE,
    ZERO,
)
from sportsclub.enums import MemberStatus
from sportsclub.exceptions import (
    InsufficientFundsError,
    InvalidMemberDataError,
    InvalidScheduleError,
    MedicalClearanceError,
    MembershipExpiredError,
    TrainerUnavailableError,
)
from sportsclub.membership import Visit

if TYPE_CHECKING:
    from sportsclub.facilities import Locker, LockerRoom
    from sportsclub.health import MedicalCertificate
    from sportsclub.membership import Discount, Membership
    from sportsclub.training import Sport


@entity
class Person:
    """Человек: общие данные членов клуба и сотрудников."""

    first_name: str
    last_name: str
    birth_date: date
    phone: str
    email: str

    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def age_on(self, today: date) -> int:
        had_birthday = (today.month, today.day) >= (self.birth_date.month, self.birth_date.day)
        return today.year - self.birth_date.year - (0 if had_birthday else 1)

    def is_adult(self, today: date) -> bool:
        return self.age_on(today) >= ADULT_AGE

    def update_contact(self, phone: str, email: str) -> None:
        if "@" not in email or len(phone) < MIN_PHONE_LENGTH:
            raise InvalidMemberDataError("Некорректные контактные данные")
        self.phone = phone
        self.email = email


@entity
class EmergencyContact:
    """Контакт для экстренной связи."""

    name: str
    phone: str
    relation: str

    def describe(self) -> str:
        return f"{self.name} ({self.relation}): {self.phone}"

    def is_reachable(self) -> bool:
        return len(self.phone.strip()) >= MIN_PHONE_LENGTH


@entity
class Certification:
    """Квалификационный сертификат тренера."""

    title: str
    issuer: str
    issued_on: date
    valid_until: date

    def is_valid_on(self, day: date) -> bool:
        return self.issued_on <= day <= self.valid_until

    def days_until_expiry(self, day: date) -> int:
        return (self.valid_until - day).days

    def renew(self, new_valid_until: date) -> None:
        if new_valid_until <= self.valid_until:
            raise InvalidScheduleError("Новая дата должна быть позже текущей")
        self.valid_until = new_valid_until


@entity
class Staff(Person):
    """Сотрудник клуба."""

    staff_id: int
    position: str
    monthly_salary: Decimal
    hired_on: date

    def years_of_service(self, today: date) -> int:
        return (today - self.hired_on).days // DAYS_PER_YEAR

    def is_senior(self, today: date) -> bool:
        return self.years_of_service(today) >= SENIOR_YEARS_OF_SERVICE

    def raise_salary(self, percent: int) -> Decimal:
        if percent <= 0:
            raise InvalidMemberDataError("Процент повышения должен быть положительным")
        self.monthly_salary += self.monthly_salary * percent / PERCENT_BASE
        return self.monthly_salary


@entity
class Trainer(Staff):
    """Тренер со специализацией, сертификатами и клиентами."""

    specialization: Sport
    hourly_rate: Decimal
    certifications: list[Certification] = field(default_factory=list)
    clients: list[Member] = field(default_factory=list)
    max_clients: int = DEFAULT_MAX_CLIENTS

    def add_certification(self, certification: Certification) -> None:
        self.certifications.append(certification)

    def has_valid_certification(self, day: date) -> bool:
        return any(item.is_valid_on(day) for item in self.certifications)

    def session_price(self, minutes: int) -> Decimal:
        if minutes <= 0:
            raise InvalidScheduleError("Длительность должна быть положительной")
        return self.hourly_rate * minutes / MINUTES_PER_HOUR

    def can_teach(self, sport: Sport) -> bool:
        return self.specialization.name == sport.name

    def accept_client(self, member: Member) -> None:
        if len(self.clients) >= self.max_clients or member in self.clients:
            raise TrainerUnavailableError("Тренер не может принять клиента")
        self.clients.append(member)

    def release_client(self, member: Member) -> None:
        if member not in self.clients:
            raise TrainerUnavailableError("Клиент не закреплён за тренером")
        self.clients.remove(member)


@entity
class Receptionist(Staff):
    """Администратор на ресепшене."""

    desk_number: int
    languages: list[str] = field(default_factory=list)

    def speaks(self, language: str) -> bool:
        return language.lower() in (item.lower() for item in self.languages)

    def check_in(self, member: Member, at: datetime) -> Visit:
        member.ensure_can_visit(at.date())
        member.membership.consume_visit()
        return Visit(member=member, entered_at=at)

    def issue_locker(self, member: Member, room: LockerRoom) -> Locker:
        return room.issue(member)


@entity
class Manager(Staff):
    """Менеджер клуба: руководит сотрудниками и согласует скидки."""

    department: str
    discount_limit_percent: int
    subordinates: list[Staff] = field(default_factory=list)

    def assign(self, employee: Staff) -> None:
        if employee in self.subordinates:
            raise InvalidMemberDataError("Сотрудник уже в подчинении")
        self.subordinates.append(employee)

    def dismiss(self, employee: Staff) -> None:
        if employee not in self.subordinates:
            raise InvalidMemberDataError("Сотрудник не в подчинении")
        self.subordinates.remove(employee)

    def approve_discount(self, discount: Discount) -> bool:
        return discount.percent <= self.discount_limit_percent

    def team_payroll(self) -> Decimal:
        return sum((employee.monthly_salary for employee in self.subordinates), ZERO)


@entity
class Member(Person):
    """Член клуба с кошельком, абонементом и медицинской справкой."""

    member_id: int
    joined_on: date
    emergency_contact: EmergencyContact
    status: MemberStatus = MemberStatus.ACTIVE
    wallet_balance: Decimal = ZERO
    membership: Membership | None = None
    medical_certificate: MedicalCertificate | None = None

    def deposit(self, amount: Decimal) -> None:
        if amount <= ZERO:
            raise InvalidMemberDataError("Сумма пополнения должна быть положительной")
        self.wallet_balance += amount

    def withdraw(self, amount: Decimal) -> None:
        if amount > self.wallet_balance:
            raise InsufficientFundsError("Недостаточно средств на кошельке")
        self.wallet_balance -= amount

    def attach_membership(self, membership: Membership) -> None:
        self.membership = membership
        self.status = MemberStatus.ACTIVE

    def submit_medical_certificate(self, certificate: MedicalCertificate) -> None:
        self.medical_certificate = certificate

    def has_active_membership(self, today: date) -> bool:
        return self.membership is not None and self.membership.is_active_on(today)

    def ensure_can_visit(self, today: date) -> None:
        if not self.has_active_membership(today):
            raise MembershipExpiredError("Нет действующего абонемента")
        certificate = self.medical_certificate
        if certificate is None or not certificate.is_valid_on(today):
            raise MedicalClearanceError("Нет действующей медицинской справки")

    def membership_ends_within(self, today: date, days: int) -> bool:
        if self.membership is None:
            return False
        return today <= self.membership.end_date <= today + timedelta(days=days)
