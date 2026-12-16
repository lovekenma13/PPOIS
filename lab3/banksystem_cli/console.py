"""Консольное меню банковской системы."""
from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import Decimal

from banksystem.accounts import Statement
from banksystem.bank import DailyReport
from banksystem.deposits import Deposit
from banksystem.enums import Currency, LoanStatus
from banksystem.exceptions import AccountNotFoundError, BankError, InvalidDataError
from banksystem.loans import CreditScore, Loan, LoanApplication
from banksystem.people import Address, Customer, Passport
from banksystem_cli.context import PASSPORT_VALIDITY, BankContext, build_demo_context

DATE_FORMAT = "%Y-%m-%d"
EXIT_COMMAND = "0"
STATEMENT_DAYS = 30
DEFAULT_CREDIT_SCORE = 600
DEFAULT_COUNTRY = "Беларусь"
ACCOUNT_PREFIX = "ACC"
ACCOUNT_NUMBER_WIDTH = 6
MENU_TITLE = "=== Банковская система ==="


class BankConsole:
    """Меню, через которое доступны основные операции банка."""

    def __init__(
        self,
        context: BankContext,
        read: Callable[[str], str] = input,
        write: Callable[[str], None] = print,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.context = context
        self.read = read
        self.write = write
        self.clock = clock
        self.commands = self._build_commands()

    def _build_commands(self) -> dict:
        return {
            "1": ("Список клиентов и счетов", self.list_customers),
            "2": ("Зарегистрировать клиента", self.register_customer),
            "3": ("Открыть счёт", self.open_account),
            "4": ("Внести наличные (касса)", self.deposit_cash),
            "5": ("Снять наличные (касса)", self.withdraw_cash),
            "6": ("Перевод между счетами", self.transfer),
            "7": ("Оформить кредит", self.apply_loan),
            "8": ("Открыть вклад", self.open_deposit),
            "9": ("Оплата картой", self.pay_by_card),
            "10": ("Выписка по счёту", self.show_statement),
            "11": ("Конвертация валют", self.convert_currency),
            "12": ("Отчёт за день", self.show_daily_report),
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
        except BankError as error:
            self.write(f"Ошибка: {error}")
        except (ValueError, ArithmeticError):
            self.write("Некорректный ввод")

    def pick_name(self, options: list, prompt: str) -> str:
        answer = self.read(prompt).strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        return answer

    def ask_customer(self) -> Customer:
        return self.context.bank.find_customer(self.read("Номер клиента: ").strip())

    def ask_currency(self) -> Currency:
        codes = [currency.value for currency in Currency]
        self.write("Валюты: " + ", ".join(f"{index}. {code}" for index, code in enumerate(codes, start=1)))
        return Currency(self.pick_name(codes, "Номер или код валюты: ").upper())

    def ask_amount(self, prompt: str = "Сумма: ") -> Decimal:
        return Decimal(self.read(prompt))

    def ask_account_number(self, prompt: str = "Номер счёта: ") -> str:
        return self.read(prompt).strip()

    def list_customers(self) -> None:
        for customer in self.context.bank.customers.values():
            self.write(f"{customer.customer_id}. {customer.full_name()}")
            for account in customer.accounts:
                self.write(f"    {account.number}: {account.balance} {account.currency.value}")

    def ask_address(self) -> Address:
        street = self.read("Улица: ")
        city = self.read("Город: ")
        return Address(street=street, city=city, postal_code=self.read("Индекс: "), country=DEFAULT_COUNTRY)

    def ask_passport(self, today) -> Passport:
        number = self.read("Номер паспорта: ")
        return Passport(number=number, issued_by="МВД", issued_on=today, valid_until=today + PASSPORT_VALIDITY)

    def register_customer(self) -> None:
        bank = self.context.bank
        today = self.clock().date()
        customer = Customer(
            first_name=self.read("Имя: "),
            last_name=self.read("Фамилия: "),
            birth_date=datetime.strptime(self.read("Дата рождения (ГГГГ-ММ-ДД): "), DATE_FORMAT).date(),
            phone=self.read("Телефон: "),
            email=self.read("Email: "),
            customer_id=f"C{len(bank.customers) + 1}",
            registered_on=today,
            passport=self.ask_passport(today),
            address=self.ask_address(),
        )
        customer.update_contact(customer.phone, customer.email)
        if not customer.is_adult(today):
            raise InvalidDataError("Клиент должен быть совершеннолетним")
        bank.register_customer(customer)
        self.write(f"Клиент зарегистрирован: {customer.customer_id}")

    def open_account(self) -> None:
        bank = self.context.bank
        customer = self.ask_customer()
        number = f"{ACCOUNT_PREFIX}{len(bank.accounts) + 1:0{ACCOUNT_NUMBER_WIDTH}d}"
        account = bank.open_account(customer.customer_id, self.ask_currency(), number, self.clock().date())
        self.write(f"Открыт счёт {account.number} ({account.currency.value})")

    def deposit_cash(self) -> None:
        account = self.context.bank.find_account(self.ask_account_number())
        transaction = self.context.teller.process_deposit(account, self.ask_amount(), self.clock())
        self.context.bank.ledger.record(transaction)
        self.write(f"Баланс: {account.balance} {account.currency.value}")

    def withdraw_cash(self) -> None:
        account = self.context.bank.find_account(self.ask_account_number())
        transaction = self.context.teller.process_withdrawal(account, self.ask_amount(), self.clock())
        self.context.bank.ledger.record(transaction)
        self.write(f"Баланс: {account.balance} {account.currency.value}")

    def transfer(self) -> None:
        source = self.ask_account_number("Со счёта: ")
        target = self.ask_account_number("На счёт: ")
        transfer = self.context.bank.transfer(source, target, self.ask_amount(), self.clock())
        self.write(f"Перевод выполнен, комиссия {transfer.fee}")

    def choose_loan_product(self):
        products = self.context.loan_products
        for index, product in enumerate(products, start=1):
            self.write(f"{index}. {product.name} — {product.annual_rate}% годовых")
        name = self.pick_name([product.name for product in products], "Номер или название кредита: ")
        return next(product for product in products if product.name == name)

    def _issue_loan(self, application: LoanApplication) -> None:
        now = self.clock()
        loan = Loan.issue(application, now.date())
        transaction = self.context.bank.find_account(self.ask_account_number("Счёт для зачисления: ")).deposit(
            application.amount, now
        )
        self.context.bank.ledger.record(transaction)
        self.context.loans.append(loan)
        self.write(f"Кредит выдан, ежемесячный платёж {application.monthly_payment()}")

    def apply_loan(self) -> None:
        customer = self.ask_customer()
        application = LoanApplication(
            customer=customer,
            product=self.choose_loan_product(),
            amount=self.ask_amount(),
            months=int(self.read("Срок в месяцах: ")),
            submitted_on=self.clock().date(),
        )
        default = CreditScore(customer=customer, score=DEFAULT_CREDIT_SCORE, updated_on=application.submitted_on)
        score = self.context.scores.setdefault(customer.customer_id, default)
        if self.context.officer.review(application, score) is LoanStatus.APPROVED:
            self._issue_loan(application)
        else:
            self.write(f"Кредит отклонён: {application.reason}")

    def open_deposit(self) -> None:
        customer = self.ask_customer()
        products = self.context.deposit_products
        for index, product in enumerate(products, start=1):
            self.write(f"{index}. {product.name} — {product.annual_rate}%, {product.term_months} мес.")
        name = self.pick_name([product.name for product in products], "Номер или название вклада: ")
        product = next((item for item in products if item.name == name), None)
        if product is None:
            raise InvalidDataError("Вклад не найден")
        amount = self.ask_amount()
        if not product.is_amount_allowed(amount):
            raise InvalidDataError(f"Минимальная сумма вклада {product.min_amount}")
        self.context.bank.find_account(self.ask_account_number("Списать со счёта: ")).withdraw(amount, self.clock())
        deposit = Deposit(owner=customer, product=product, amount=amount, opened_on=self.clock().date())
        self.context.deposits.append(deposit)
        self.write(f"Вклад открыт до {deposit.matures_on()}, проценты {deposit.interest_at_maturity()}")

    def pay_by_card(self) -> None:
        number = self.read("Номер карты: ").strip()
        if number not in self.context.cards:
            raise AccountNotFoundError("Карта не найдена")
        self.context.pins[number].verify(self.read("PIN: ").strip())
        transaction = self.context.cards[number].pay(self.ask_amount(), self.clock())
        self.context.bank.ledger.record(transaction)
        self.write(f"Оплата прошла, остаток {transaction.account.balance}")

    def show_statement(self) -> None:
        account = self.context.bank.find_account(self.ask_account_number())
        today = self.clock().date()
        statement = Statement(
            account=account, period_start=today - timedelta(days=STATEMENT_DAYS), period_end=today
        )
        for item in statement.entries():
            self.write(f"{item.created_at:%d.%m %H:%M} {item.kind.value}: {item.amount}")
        self.write(f"Поступления: {statement.total_credits()}, списания: {statement.total_debits()}")

    def convert_currency(self) -> None:
        amount = self.ask_amount()
        base = self.ask_currency()
        quote = self.ask_currency()
        result = self.context.bank.converter.convert(amount, base, quote)
        self.write(f"{amount} {base.value} = {result} {quote.value}")

    def show_daily_report(self) -> None:
        report = DailyReport(bank=self.context.bank, day=self.clock().date())
        self.write(f"Операций: {report.transactions_count()}, оборот: {report.total_volume()}")
        largest = report.largest_transaction()
        if largest is not None:
            self.write(f"Крупнейшая операция: {largest.amount} ({largest.kind.value})")


def main() -> None:
    context = build_demo_context(datetime.now())
    BankConsole(context, read=input, write=print).run()
