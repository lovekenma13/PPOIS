"""Фабрики тестовых объектов."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal

from sportsclub.competitions import Competition, Team
from sportsclub.enums import EquipmentCondition, HallType, TrainingLevel
from sportsclub.equipment import Equipment
from sportsclub.facilities import Address, Hall, Locker, LockerRoom, Pool
from sportsclub.health import MedicalCertificate
from sportsclub.membership import Membership, MembershipPlan
from sportsclub.people import EmergencyContact, Manager, Member, Receptionist, Trainer
from sportsclub.training import Exercise, Sport, TrainingProgram, TrainingSession

TODAY = date(2026, 1, 15)
NOW = datetime(2026, 1, 15, 10, 0)
PERSON_PHONE = "+375291112233"
POOL_CAPACITY = 20


def make_sport(name: str = "Плавание", team_size: int = 1) -> Sport:
    return Sport(name=name, team_size=team_size, indoor=True)


def make_contact() -> EmergencyContact:
    return EmergencyContact(name="Анна Иванова", phone=PERSON_PHONE, relation="сестра")


def make_member(member_id: int = 1, birth_year: int = 1995, balance: str = "1000") -> Member:
    return Member(
        first_name="Иван",
        last_name=f"Петров{member_id}",
        birth_date=date(birth_year, 5, 20),
        phone=PERSON_PHONE,
        email="ivan@example.com",
        member_id=member_id,
        joined_on=date(2025, 1, 10),
        emergency_contact=make_contact(),
        wallet_balance=Decimal(balance),
    )


def make_certificate(valid_days: int = 100) -> MedicalCertificate:
    return MedicalCertificate(
        doctor_name="Доктор Смирнов",
        issued_on=TODAY - timedelta(days=10),
        valid_until=TODAY + timedelta(days=valid_days),
    )


def make_plan(visits_limit: int | None = None, name: str = "Стандарт") -> MembershipPlan:
    return MembershipPlan(
        name=name, monthly_price=Decimal("100"), duration_days=30, visits_limit=visits_limit, includes_pool=True
    )


def make_membership(member: Member, visits_limit: int | None = None) -> Membership:
    return Membership.from_plan(make_plan(visits_limit), member, TODAY)


def make_ready_member(member_id: int = 1, visits_limit: int | None = None) -> Member:
    member = make_member(member_id)
    member.submit_medical_certificate(make_certificate())
    member.attach_membership(make_membership(member, visits_limit))
    return member


def make_trainer(sport: Sport | None = None) -> Trainer:
    return Trainer(
        first_name="Олег",
        last_name="Сидоров",
        birth_date=date(1988, 3, 3),
        phone=PERSON_PHONE,
        email="oleg@example.com",
        staff_id=10,
        position="Тренер",
        monthly_salary=Decimal("2000"),
        hired_on=date(2018, 1, 1),
        specialization=sport or make_sport(),
        hourly_rate=Decimal("60"),
    )


def make_receptionist() -> Receptionist:
    return Receptionist(
        first_name="Мария",
        last_name="Ким",
        birth_date=date(1999, 9, 9),
        phone=PERSON_PHONE,
        email="maria@example.com",
        staff_id=11,
        position="Администратор",
        monthly_salary=Decimal("1200"),
        hired_on=date(2024, 6, 1),
        desk_number=1,
        languages=["русский", "English"],
    )


def make_manager() -> Manager:
    return Manager(
        first_name="Павел",
        last_name="Орлов",
        birth_date=date(1980, 1, 1),
        phone=PERSON_PHONE,
        email="pavel@example.com",
        staff_id=12,
        position="Менеджер",
        monthly_salary=Decimal("3000"),
        hired_on=date(2015, 1, 1),
        department="Продажи",
        discount_limit_percent=20,
    )


def make_address() -> Address:
    return Address(street="ул. Спортивная, 1", city="Минск", postal_code="220000", country="Беларусь")


def make_hall(capacity: int = POOL_CAPACITY, name: str = "Тренажёрный зал") -> Hall:
    return Hall(name=name, hall_type=HallType.GYM, capacity=capacity, area_sq_m=100.0)


def make_pool() -> Pool:
    return Pool(
        name="Бассейн",
        hall_type=HallType.POOL,
        capacity=POOL_CAPACITY,
        area_sq_m=250.0,
        lanes=4,
        water_temperature=27.0,
    )


def make_locker_room(size: int = 2) -> LockerRoom:
    room = LockerRoom(name="Мужская", floor=1)
    room.lockers = [Locker(number=index, room_name=room.name) for index in range(1, size + 1)]
    return room


def make_equipment(serial: str = "SN-1", name: str = "Гантели") -> Equipment:
    return Equipment(
        name=name,
        serial_number=serial,
        condition=EquipmentCondition.GOOD,
        purchase_date=date(2020, 1, 15),
        price=Decimal("500"),
    )


def make_exercise(sport: Sport | None = None) -> Exercise:
    return Exercise(name="Брасс", sport=sport or make_sport(), repetitions=10, sets=3, rest_seconds=30)


def make_program(sport: Sport | None = None, level: TrainingLevel = TrainingLevel.BEGINNER) -> TrainingProgram:
    return TrainingProgram(name="Старт", sport=sport or make_sport(), level=level, duration_weeks=4)


def make_session(
    trainer: Trainer | None = None,
    hall: Hall | None = None,
    start: datetime = NOW,
    capacity: int = 2,
    level: TrainingLevel = TrainingLevel.BEGINNER,
) -> TrainingSession:
    sport = make_sport()
    return TrainingSession(
        program=make_program(sport, level),
        trainer=trainer or make_trainer(sport),
        hall=hall or make_hall(),
        start=start,
        duration_minutes=60,
        capacity=capacity,
    )


def make_competition(sport: Sport | None = None, max_entries: int = 2) -> Competition:
    return Competition(
        name="Кубок клуба",
        sport=sport or make_sport(),
        held_on=TODAY + timedelta(days=30),
        entry_fee=Decimal("20"),
        max_entries=max_entries,
    )


def make_team(sport: Sport | None = None, name: str = "Орлы") -> Team:
    sport = sport or make_sport("Футбол", team_size=2)
    return Team(name=name, sport=sport, captain=make_member(50), coach=make_trainer(sport))
