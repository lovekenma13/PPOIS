"""Контекст приложения и демонстрационные данные."""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from sportsclub.club import SportsClub
from sportsclub.competitions import Competition
from sportsclub.enums import EquipmentCondition, HallType, TrainingLevel
from sportsclub.equipment import Equipment, Inventory
from sportsclub.facilities import Address, Hall, HallCalendar, Pool
from sportsclub.health import MedicalCertificate
from sportsclub.membership import MembershipPlan, Visit
from sportsclub.people import EmergencyContact, Member, Receptionist, Trainer
from sportsclub.services import ShopItem
from sportsclub.training import Schedule, Sport, TrainingProgram, TrainingSession

DEMO_PHONE = "+375291112233"
DEMO_BIRTH_DATE = date(1990, 1, 1)
DEMO_SALARY = Decimal("1500")
MEDICAL_VALIDITY = timedelta(days=365)
COMPETITION_DELAY = timedelta(days=30)
SESSION_DELAY = timedelta(days=1)
GYM_CAPACITY = 30
POOL_CAPACITY = 20
SESSION_CAPACITY = 10
SESSION_MINUTES = 60
COMPETITION_ENTRIES = 8
SHOP_STOCK = 5


@dataclass
class ClubContext:
    """Все объекты, с которыми работает консольное меню."""

    club: SportsClub
    schedule: Schedule
    inventory: Inventory
    calendars: dict[str, HallCalendar]
    shop: dict[str, ShopItem]
    competition: Competition
    receptionist: Receptionist
    visits: list[Visit] = field(default_factory=list)


def _build_member(member_id: int, first_name: str, balance: str, today: date) -> Member:
    return Member(
        first_name=first_name,
        last_name="Демонстрационный",
        birth_date=DEMO_BIRTH_DATE,
        phone=DEMO_PHONE,
        email=f"{first_name.lower()}@example.com",
        member_id=member_id,
        joined_on=today,
        emergency_contact=EmergencyContact(name="Контакт", phone=DEMO_PHONE, relation="друг"),
        wallet_balance=Decimal(balance),
    )


def _build_trainer(sport: Sport, today: date) -> Trainer:
    return Trainer(
        first_name="Олег",
        last_name="Сидоров",
        birth_date=DEMO_BIRTH_DATE,
        phone=DEMO_PHONE,
        email="oleg@example.com",
        staff_id=1,
        position="Тренер",
        monthly_salary=DEMO_SALARY,
        hired_on=today,
        specialization=sport,
        hourly_rate=Decimal("60"),
    )


def _build_receptionist(today: date) -> Receptionist:
    return Receptionist(
        first_name="Мария",
        last_name="Ким",
        birth_date=DEMO_BIRTH_DATE,
        phone=DEMO_PHONE,
        email="maria@example.com",
        staff_id=2,
        position="Администратор",
        monthly_salary=DEMO_SALARY,
        hired_on=today,
        desk_number=1,
        languages=["русский"],
    )


def _build_halls() -> tuple[Hall, Pool]:
    gym = Hall(name="Тренажёрный зал", hall_type=HallType.GYM, capacity=GYM_CAPACITY, area_sq_m=200.0)
    pool = Pool(
        name="Бассейн",
        hall_type=HallType.POOL,
        capacity=POOL_CAPACITY,
        area_sq_m=250.0,
        lanes=4,
        water_temperature=27.0,
    )
    return gym, pool


def _build_plans() -> list[MembershipPlan]:
    return [
        MembershipPlan(name="Стандарт", monthly_price=Decimal("100"), duration_days=30),
        MembershipPlan(
            name="Бассейн 8", monthly_price=Decimal("80"), duration_days=30, visits_limit=8, includes_pool=True
        ),
    ]


def _build_club(today: date, staff: list, halls: tuple[Hall, Pool]) -> SportsClub:
    address = Address(street="ул. Спортивная, 1", city="Минск", postal_code="220000", country="Беларусь")
    club = SportsClub(name="Атлет", address=address)
    for plan in _build_plans():
        club.add_plan(plan)
    for hall in halls:
        club.add_hall(hall)
    for employee in staff:
        club.hire(employee)
    regular = _build_member(1, "Анна", "500", today)
    certificate = MedicalCertificate(
        doctor_name="Доктор Смирнов", issued_on=today, valid_until=today + MEDICAL_VALIDITY
    )
    regular.submit_medical_certificate(certificate)
    club.register_member(regular)
    club.register_member(_build_member(2, "Борис", "300", today))
    club.sell_membership(1, "Стандарт", today)
    return club


def _build_schedule(club: SportsClub, sport: Sport, trainer: Trainer, gym: Hall, now: datetime) -> Schedule:
    program = TrainingProgram(name="Йога для начинающих", sport=sport, level=TrainingLevel.BEGINNER, duration_weeks=8)
    session = TrainingSession(
        program=program,
        trainer=trainer,
        hall=gym,
        start=now + SESSION_DELAY,
        duration_minutes=SESSION_MINUTES,
        capacity=SESSION_CAPACITY,
    )
    schedule = Schedule(club_name=club.name)
    schedule.add(session)
    return schedule


def _build_inventory(gym: Hall, today: date) -> Inventory:
    inventory = Inventory(location=gym)
    for serial, name in (("SN-1", "Гантели"), ("SN-2", "Коврик")):
        inventory.add_item(
            Equipment(
                name=name,
                serial_number=serial,
                condition=EquipmentCondition.NEW,
                purchase_date=today,
                price=Decimal("50"),
            )
        )
    return inventory


def _build_competition(sport: Sport, today: date) -> Competition:
    return Competition(
        name="Кубок клуба",
        sport=sport,
        held_on=today + COMPETITION_DELAY,
        entry_fee=Decimal("20"),
        max_entries=COMPETITION_ENTRIES,
    )


def build_demo_context(now: datetime) -> ClubContext:
    today = now.date()
    sport = Sport(name="Йога", team_size=1, indoor=True)
    trainer = _build_trainer(sport, today)
    receptionist = _build_receptionist(today)
    halls = _build_halls()
    club = _build_club(today, [trainer, receptionist], halls)
    return ClubContext(
        club=club,
        schedule=_build_schedule(club, sport, trainer, halls[0], now),
        inventory=_build_inventory(halls[0], today),
        calendars={hall.name: HallCalendar(hall=hall) for hall in halls},
        shop={"W-1": ShopItem(sku="W-1", name="Бутылка", price=Decimal("10"), stock=SHOP_STOCK)},
        competition=_build_competition(sport, today),
        receptionist=receptionist,
    )
