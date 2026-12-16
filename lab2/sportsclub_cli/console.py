"""Консольное меню спортивного клуба."""
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal

from sportsclub.club import AttendanceReport
from sportsclub.competitions import CompetitionEntry
from sportsclub.enums import PaymentMethod
from sportsclub.exceptions import SportsClubError
from sportsclub.facilities import Hall, Reservation
from sportsclub.finance import Payment
from sportsclub.health import MedicalCertificate
from sportsclub.people import EmergencyContact, Member
from sportsclub.services import ShopOrder
from sportsclub_cli.context import ClubContext, build_demo_context

DATE_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%d %H:%M"
EXIT_COMMAND = "0"
DEFAULT_RENTAL_DAYS = 1
REPORT_PERIOD_DAYS = 30
MEDICAL_VALIDITY_DAYS = 365
MENU_TITLE = "=== Спортивный клуб ==="


class ClubConsole:
    """Меню, через которое доступны основные операции клуба."""

    def __init__(
        self,
        context: ClubContext,
        read: Callable[[str], str] = input,
        write: Callable[[str], None] = print,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.context = context
        self.read = read
        self.write = write
        self.clock = clock
        self.commands = self._build_commands()

    def _build_commands(self) -> dict[str, tuple[str, Callable[[], None]]]:
        return {
            "1": ("Список членов клуба", self.list_members),
            "2": ("Зарегистрировать члена клуба", self.register_member),
            "3": ("Пополнить кошелёк", self.deposit),
            "4": ("Купить абонемент", self.buy_membership),
            "5": ("Оформить медицинскую справку", self.submit_certificate),
            "6": ("Отметить приход (ресепшен)", self.check_in),
            "7": ("Забронировать зал", self.book_hall),
            "8": ("Записаться на тренировку", self.enroll_in_session),
            "9": ("Арендовать инвентарь", self.rent_equipment),
            "10": ("Купить товар в магазине", self.buy_from_shop),
            "11": ("Записаться на соревнование", self.join_competition),
            "12": ("Отчёт о посещаемости", self.show_report),
        }

    def run(self) -> None:
        while True:
            self.show_menu()
            choice = self.read("Выберите пункт: ").strip()
            if choice == EXIT_COMMAND:
                self.write("До свидания!")
                return
            self.execute(choice)

    def show_menu(self) -> None:
        self.write(MENU_TITLE)
        for key, (title, _) in self.commands.items():
            self.write(f"{key}. {title}")
        self.write(f"{EXIT_COMMAND}. Выход")

    def execute(self, choice: str) -> None:
        if choice not in self.commands:
            self.write("Неизвестная команда")
            return
        try:
            self.commands[choice][1]()
        except SportsClubError as error:
            self.write(f"Ошибка: {error}")
        except (ValueError, ArithmeticError):
            self.write("Некорректный ввод")

    def ask_member(self) -> Member:
        return self.context.club.find_member(int(self.read("Номер члена клуба: ")))

    def list_members(self) -> None:
        today = self.clock().date()
        for member in self.context.club.members.values():
            state = "абонемент активен" if member.has_active_membership(today) else "без абонемента"
            self.write(f"{member.member_id}. {member.full_name()} — {state}, баланс {member.wallet_balance}")

    def register_member(self) -> None:
        club = self.context.club
        member = Member(
            first_name=self.read("Имя: "),
            last_name=self.read("Фамилия: "),
            birth_date=datetime.strptime(self.read("Дата рождения (ГГГГ-ММ-ДД): "), DATE_FORMAT).date(),
            phone=self.read("Телефон: "),
            email=self.read("Email: "),
            member_id=max(club.members, default=0) + 1,
            joined_on=self.clock().date(),
            emergency_contact=EmergencyContact(
                name=self.read("Контакт для связи: "), phone=self.read("Телефон контакта: "), relation="родственник"
            ),
        )
        member.update_contact(member.phone, member.email)
        club.register_member(member)
        self.write(f"Зарегистрирован член клуба №{member.member_id}")

    def deposit(self) -> None:
        member = self.ask_member()
        member.deposit(Decimal(self.read("Сумма: ")))
        self.write(f"Баланс: {member.wallet_balance}")

    def pick_name(self, options: list[str], prompt: str) -> str:
        answer = self.read(prompt).strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        return answer

    def choose_plan(self) -> str:
        plans = self.context.club.plans
        for index, name in enumerate(plans, start=1):
            self.write(f"{index}. {name} — {plans[name].monthly_price} в месяц")
        return self.pick_name(list(plans), "Номер или название тарифа: ")

    def choose_hall(self) -> Hall:
        halls = self.context.club.halls
        for index, hall in enumerate(halls, start=1):
            self.write(f"{index}. {hall.name} (вместимость {hall.capacity})")
        name = self.pick_name([hall.name for hall in halls], "Номер или название зала: ")
        return self.context.club.find_hall(name)

    def choose_equipment(self) -> str:
        names = list(dict.fromkeys(item.name for item in self.context.inventory.items))
        for index, name in enumerate(names, start=1):
            self.write(f"{index}. {name}")
        return self.pick_name(names, "Номер или название инвентаря: ")

    def buy_membership(self) -> None:
        member_id = self.ask_member().member_id
        plan_name = self.choose_plan()
        months = int(self.read("Количество месяцев: "))
        membership = self.context.club.sell_membership(member_id, plan_name, self.clock().date(), months)
        self.write(f"Абонемент действует до {membership.end_date}")

    def submit_certificate(self) -> None:
        member = self.ask_member()
        today = self.clock().date()
        certificate = MedicalCertificate(
            doctor_name=self.read("Врач: "), issued_on=today, valid_until=today + timedelta(days=MEDICAL_VALIDITY_DAYS)
        )
        member.submit_medical_certificate(certificate)
        self.write(f"Справка действует до {certificate.valid_until}")

    def check_in(self) -> None:
        member = self.ask_member()
        visit = self.context.receptionist.check_in(member, self.clock())
        self.context.visits.append(visit)
        self.write(f"{member.full_name()} отмечен, вход в {visit.entered_at:%H:%M}")

    def book_hall(self) -> None:
        hall = self.choose_hall()
        start = datetime.strptime(self.read("Начало (ГГГГ-ММ-ДД ЧЧ:ММ): "), DATETIME_FORMAT)
        minutes = int(self.read("Длительность в минутах: "))
        reservation = Reservation(
            hall=hall,
            member=self.ask_member(),
            start=start,
            end=start + timedelta(minutes=minutes),
            attendees=int(self.read("Количество человек: ")),
        )
        self.context.calendars[hall.name].add(reservation)
        self.write("Зал забронирован")

    def enroll_in_session(self) -> None:
        sessions = self.context.schedule.sessions
        for index, session in enumerate(sessions, start=1):
            self.write(f"{index}. {session.program.name}, {session.start:%d.%m %H:%M}, мест: {session.free_places()}")
        session = sessions[int(self.read("Номер тренировки: ")) - 1]
        session.enroll(self.ask_member(), self.clock().date())
        self.write("Вы записаны на тренировку")

    def rent_equipment(self) -> None:
        now = self.clock()
        name = self.choose_equipment()
        rental = self.context.inventory.rent(name, self.ask_member(), now, now + timedelta(days=DEFAULT_RENTAL_DAYS))
        self.write(f"Выдано: {rental.equipment.name}, вернуть до {rental.due_at:%d.%m %H:%M}")

    def buy_from_shop(self) -> None:
        item = self.context.shop.get(self.read("Артикул товара: "))
        if item is None:
            self.write("Товар не найден")
            return
        order = ShopOrder(member=self.ask_member(), ordered_at=self.clock())
        order.add_line(item, int(self.read("Количество: ")))
        order.checkout()
        self.write(f"Покупка на сумму {order.total()} оплачена")

    def join_competition(self) -> None:
        competition = self.context.competition
        member = self.ask_member()
        now = self.clock()
        entry = CompetitionEntry(competition=competition, member=member, registered_on=now.date())
        competition.register(entry)
        payment = Payment(member=member, amount=competition.entry_fee, method=PaymentMethod.WALLET)
        payment.process(now)
        entry.confirm(payment)
        self.write(f"Заявка на «{competition.name}» подтверждена")

    def show_report(self) -> None:
        today: date = self.clock().date()
        report = AttendanceReport(
            club=self.context.club, period_start=today - timedelta(days=REPORT_PERIOD_DAYS), period_end=today
        )
        for visit in self.context.visits:
            report.add_visit(visit)
        self.write(f"Посещений: {report.total_visits()}, уникальных гостей: {report.unique_visitors()}")
        self.write(f"Самый загруженный час: {report.busiest_hour()}")


def main() -> None:
    context = build_demo_context(datetime.now())
    ClubConsole(context, read=input, write=print).run()
