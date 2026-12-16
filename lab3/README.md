# Лабораторная работа №3. Банковская система

Крупный ООП-проект на Python: объектная модель банковской системы
(клиенты, сотрудники, счета, переводы, карты, кредиты, вклады, отделения,
безопасность и отчёты).

## Запуск

```bash
cd lab3
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m banksystem_cli          # консольное меню
python -m unittest discover -v    # тесты
coverage run -m unittest discover && coverage report   # покрытие
ruff check .                      # линтер
```

## Структура

- `banksystem/` — предметная область (классы, исключения, константы);
- `banksystem_cli/` — консольный интерфейс, отделённый от предметной области;
- `tests/` — unit-тесты (`unittest`), покрытие более 90%;
- `tools/generate_readme.py` — генератор таблицы классов ниже.


## Итоговая статистика

| Показатель | Значение |
|---|---|
| Классы предметной области | 53 |
| Поля | 207 |
| Поведения (методы) | 178 |
| Ассоциации | 65 |
| Собственные исключения | 16 |

## Классы, поля, методы и ассоциации

Формат строки: `Класс | модуль | число полей | число методов | связанные классы`.

| Класс | Модуль | Поля | Методы | Ассоциации (связанные классы) |
|---|---|---|---|---|
| AccessPolicy | security | 2 | 4 | — |
| Account | accounts | 8 | 8 | AccountHold, Customer, Transaction |
| AccountHold | accounts | 5 | 2 | Account |
| AccountOpeningRequest | accounts | 5 | 2 | Customer, Employee |
| Address | people | 4 | 2 | — |
| Atm | cards | 4 | 3 | Address, Card, CardPin, Transaction |
| AuditEntry | security | 4 | 2 | — |
| Bank | bank | 9 | 10 | Account, AuditEntry, Branch, CurrencyConverter, Customer, FeeSchedule, Ledger |
| Beneficiary | people | 3 | 2 | — |
| BonusPromotion | services | 4 | 3 | — |
| Branch | branches | 6 | 3 | Address, BranchManager |
| BranchManager | people | 1 | 3 | Employee |
| Card | cards | 5 | 6 | Account, Customer |
| CardPin | cards | 3 | 3 | Card |
| CheckingAccount | accounts | 1 | 2 | — |
| Collateral | loans | 3 | 2 | Customer |
| Complaint | services | 4 | 3 | Customer |
| CreditCard | cards | 2 | 4 | — |
| CreditScore | loans | 3 | 3 | Customer |
| CurrencyConverter | transactions | 1 | 3 | ExchangeRate |
| Customer | people | 6 | 5 | Account, Address, CurrencyConverter, Passport |
| DailyReport | bank | 2 | 4 | Bank |
| Deposit | deposits | 5 | 5 | Customer, DepositProduct, InterestPolicy |
| DepositProduct | deposits | 4 | 2 | — |
| Employee | people | 4 | 3 | — |
| ExchangeRate | transactions | 4 | 3 | — |
| FeeSchedule | transactions | 4 | 3 | — |
| FraudAlert | security | 5 | 2 | Transaction |
| FraudDetector | security | 3 | 4 | Transaction |
| Installment | loans | 4 | 4 | — |
| InterestPolicy | deposits | 3 | 3 | — |
| JointAccount | accounts | 1 | 2 | Customer |
| Ledger | transactions | 2 | 4 | Account, Transaction |
| Loan | loans | 5 | 5 | Account, Installment, LoanApplication, LoanPayment |
| LoanApplication | loans | 8 | 4 | Customer, LoanOfficer, LoanProduct |
| LoanOfficer | people | 2 | 3 | CreditScore, LoanApplication |
| LoanPayment | loans | 4 | 2 | — |
| LoanProduct | loans | 5 | 3 | CreditScore |
| Notification | services | 4 | 3 | Person |
| Passport | people | 4 | 2 | — |
| Person | people | 5 | 4 | — |
| QueueTicket | branches | 4 | 3 | Customer |
| SafeDepositBox | branches | 4 | 3 | Branch, Customer |
| SavingsAccount | accounts | 1 | 3 | — |
| SavingsGoal | accounts | 4 | 4 | Account |
| StandingOrder | services | 5 | 4 | Account |
| Statement | accounts | 3 | 4 | Account |
| Teller | people | 2 | 3 | Account |
| Transaction | transactions | 6 | 3 | Account |
| TransactionLimit | accounts | 4 | 3 | Account |
| Transfer | transactions | 6 | 2 | Account, CurrencyConverter, FeeSchedule |
| TwoFactorCode | security | 4 | 3 | Customer |
| Vault | branches | 3 | 3 | Branch |

## Исключения

- `BankError` — Базовое исключение предметной области.
- `InvalidDataError` — Некорректные входные данные.
- `DuplicateRecordError` — Запись с таким идентификатором уже существует.
- `AccountNotFoundError` — Счёт или клиент не найден.
- `AccountStatusError` — Операция невозможна из-за состояния счёта.
- `InsufficientFundsError` — Недостаточно средств.
- `LimitExceededError` — Превышен лимит операции.
- `CardBlockedError` — Карта заблокирована или просрочена.
- `InvalidPinError` — Неверный или некорректный PIN-код.
- `AuthenticationError` — Одноразовый код недействителен.
- `LoanRejectedError` — Кредитная заявка отклонена или некорректна.
- `AtmOutOfCashError` — В банкомате недостаточно наличных.
- `FraudSuspectedError` — Операция похожа на мошенническую.
- `ExchangeRateNotFoundError` — Курс обмена валют не найден.
- `AccessDeniedError` — Действие запрещено политикой доступа.
- `DepositTermError` — Срок вклада ещё не истёк или вклад закрыт.

## Подробное описание классов

### AccessPolicy

Права доступа роли.

- Поля: `role`, `allowed_actions`
- Методы: `allows()`, `ensure_allowed()`, `grant()`, `revoke()`

### Account

Банковский счёт клиента.

- Поля: `number`, `owner`, `currency`, `opened_on`, `balance`, `status`, `transactions`, `holds`
- Методы: `ensure_active()`, `blocked_amount()`, `available_balance()`, `place_hold()`, `deposit()`, `withdraw()`, `freeze()`, `close()`

### AccountHold

Блокировка части средств на счёте.

- Поля: `account`, `amount`, `reason`, `placed_on`, `released`
- Методы: `release()`, `is_active()`

### AccountOpeningRequest

Заявка на открытие нового счёта.

- Поля: `customer`, `currency`, `requested_on`, `approved`, `approved_by`
- Методы: `approve()`, `describe()`

### Address

Почтовый адрес.

- Поля: `street`, `city`, `postal_code`, `country`
- Методы: `full_address()`, `is_same_city()`

### Atm

Банкомат с запасом наличных.

- Поля: `atm_id`, `address`, `cash_available`, `withdrawals`
- Методы: `can_dispense()`, `refill()`, `dispense()`

### AuditEntry

Запись журнала аудита.

- Поля: `actor`, `action`, `timestamp`, `details`
- Методы: `describe()`, `involves()`

### Bank

Банк: клиенты, счета, отделения и журнал операций.

- Поля: `name`, `license_number`, `fees`, `converter`, `ledger`, `customers`, `accounts`, `branches`, `audit_log`
- Методы: `register_customer()`, `find_customer()`, `find_account()`, `add_branch()`, `open_account()`, `deposit()`, `withdraw()`, `transfer()`, `total_assets()`, `log()`

### Beneficiary

Получатель платежа.

- Поля: `name`, `account_number`, `relation`
- Методы: `is_valid()`, `describe()`

### BonusPromotion

Акция с бонусом за пополнение.

- Поля: `name`, `bonus_percent`, `valid_until`, `min_deposit`
- Методы: `is_active()`, `applies_to()`, `bonus_for()`

### Branch

Отделение банка.

- Поля: `code`, `name`, `address`, `opens_at`, `closes_at`, `manager`
- Методы: `is_open_at()`, `working_hours()`, `assign_manager()`

### BranchManager

Управляющий отделением.

- Поля: `subordinates`
- Методы: `assign_employee()`, `dismiss_employee()`, `team_payroll()`

### Card

Дебетовая карта, привязанная к счёту.

- Поля: `number`, `holder`, `account`, `expires_on`, `status`
- Методы: `is_valid_on()`, `ensure_usable()`, `block()`, `unblock()`, `masked_number()`, `pay()`

### CardPin

PIN-код карты (хранится в виде хеша).

- Поля: `card`, `pin_hash`, `failed_attempts`
- Методы: `hash_pin()`, `verify()`, `change()`

### CheckingAccount

Расчётный счёт с овердрафтом.

- Поля: `overdraft_limit`
- Методы: `available_balance()`, `overdraft_used()`

### Collateral

Залог по кредиту.

- Поля: `description`, `value`, `owner`
- Методы: `loan_to_value_percent()`, `covers()`

### Complaint

Жалоба клиента.

- Поля: `customer`, `subject`, `opened_on`, `resolved_on`
- Методы: `is_open()`, `resolve()`, `age_days()`

### CreditCard

Кредитная карта с лимитом.

- Поля: `credit_limit`, `used_credit`
- Методы: `available_credit()`, `charge()`, `repay()`, `utilization_percent()`

### CreditScore

Кредитный рейтинг клиента.

- Поля: `customer`, `score`, `updated_on`
- Методы: `rating()`, `adjust()`, `is_good()`

### CurrencyConverter

Конвертер валют по сохранённым курсам.

- Поля: `rates`
- Методы: `add_rate()`, `has_rate()`, `convert()`

### Customer

Клиент банка со счетами и сегментом обслуживания.

- Поля: `customer_id`, `registered_on`, `passport`, `address`, `segment`, `accounts`
- Методы: `add_account()`, `find_account()`, `has_valid_passport()`, `total_balance()`, `refresh_segment()`

### DailyReport

Ежедневный отчёт банка.

- Поля: `bank`, `day`
- Методы: `entries()`, `transactions_count()`, `total_volume()`, `largest_transaction()`

### Deposit

Вклад клиента.

- Поля: `owner`, `product`, `amount`, `opened_on`, `closed`
- Методы: `matures_on()`, `is_mature()`, `interest_at_maturity()`, `payout()`, `close_early()`

### DepositProduct

Вклад как продукт банка.

- Поля: `name`, `annual_rate`, `min_amount`, `term_months`
- Методы: `is_amount_allowed()`, `projected_interest()`

### Employee

Сотрудник банка.

- Поля: `employee_id`, `position`, `monthly_salary`, `hired_on`
- Методы: `years_of_service()`, `is_senior()`, `give_raise()`

### ExchangeRate

Курс обмена одной валюты на другую.

- Поля: `base`, `quote`, `rate`, `updated_at`
- Методы: `convert()`, `inverse()`, `is_stale()`

### FeeSchedule

Тарифы на комиссии.

- Поля: `transfer_fee_percent`, `withdrawal_fee`, `monthly_fee`, `free_transfer_limit`
- Методы: `is_free_transfer()`, `transfer_fee()`, `yearly_service_cost()`

### FraudAlert

Предупреждение о подозрительной операции.

- Поля: `transaction`, `reason`, `risk`, `raised_at`, `resolved`
- Методы: `resolve()`, `is_critical()`

### FraudDetector

Простейшая проверка операций на мошенничество.

- Поля: `amount_threshold`, `max_per_hour`, `blacklist`
- Методы: `add_to_blacklist()`, `is_blacklisted()`, `inspect()`, `ensure_safe()`

### Installment

Платёж графика погашения.

- Поля: `number`, `due_date`, `amount`, `paid`
- Методы: `overdue_days()`, `is_overdue()`, `penalty()`, `mark_paid()`

### InterestPolicy

Правила начисления процентов и штрафов по вкладам.

- Поля: `early_closure_penalty_percent`, `minimum_balance`, `compounding_per_year`
- Методы: `penalty()`, `meets_minimum()`, `compound()`

### JointAccount

Совместный счёт нескольких клиентов.

- Поля: `co_owners`
- Методы: `add_co_owner()`, `is_owner()`

### Ledger

Книга учёта всех операций банка.

- Поля: `name`, `entries`
- Методы: `record()`, `entries_for()`, `entries_on()`, `total_volume()`

### Loan

Выданный кредит с графиком платежей.

- Поля: `application`, `issued_on`, `outstanding`, `installments`, `payments`
- Методы: `issue()`, `next_installment()`, `pay_next()`, `is_paid()`, `progress_percent()`

### LoanApplication

Заявка на кредит.

- Поля: `customer`, `product`, `amount`, `months`, `submitted_on`, `status`, `reviewed_by`, `reason`
- Методы: `validate()`, `monthly_payment()`, `approve()`, `reject()`

### LoanOfficer

Кредитный инспектор: рассматривает заявки.

- Поля: `approval_limit`, `assigned`
- Методы: `assign()`, `can_approve()`, `review()`

### LoanPayment

Совершённый платёж по кредиту.

- Поля: `installment_number`, `amount`, `paid_on`, `penalty`
- Методы: `total()`, `was_late()`

### LoanProduct

Кредитный продукт банка.

- Поля: `name`, `annual_rate`, `max_amount`, `max_months`, `min_credit_score`
- Методы: `monthly_payment()`, `total_overpayment()`, `is_available_for()`

### Notification

Уведомление человеку.

- Поля: `recipient`, `message`, `channel`, `sent_at`
- Методы: `send()`, `is_sent()`, `preview()`

### Passport

Паспорт клиента.

- Поля: `number`, `issued_by`, `issued_on`, `valid_until`
- Методы: `is_valid_on()`, `days_left()`

### Person

Человек: общие данные клиентов и сотрудников.

- Поля: `first_name`, `last_name`, `birth_date`, `phone`, `email`
- Методы: `full_name()`, `age_on()`, `is_adult()`, `update_contact()`

### QueueTicket

Талон электронной очереди.

- Поля: `number`, `customer`, `issued_at`, `served_at`
- Методы: `is_served()`, `serve()`, `waiting_minutes()`

### SafeDepositBox

Банковская ячейка.

- Поля: `number`, `branch`, `annual_fee`, `renter`
- Методы: `is_available()`, `rent()`, `release()`

### SavingsAccount

Накопительный счёт с процентами.

- Поля: `interest_rate`
- Методы: `monthly_interest()`, `accrue_monthly_interest()`, `projected_balance()`

### SavingsGoal

Цель накоплений на счёте.

- Поля: `account`, `name`, `target_amount`, `deadline`
- Методы: `remaining()`, `is_reached()`, `progress_percent()`, `days_left()`

### StandingOrder

Регулярный платёж между счетами.

- Поля: `source`, `target`, `amount`, `day_of_month`, `active`
- Методы: `is_due()`, `pause()`, `resume()`, `build_transfer()`

### Statement

Выписка по счёту за период.

- Поля: `account`, `period_start`, `period_end`
- Методы: `entries()`, `total_credits()`, `total_debits()`, `net_change()`

### Teller

Кассир: принимает и выдаёт наличные.

- Поля: `window_number`, `cash_limit`
- Методы: `ensure_within_limit()`, `process_deposit()`, `process_withdrawal()`

### Transaction

Операция по счёту.

- Поля: `account`, `kind`, `amount`, `created_at`, `status`, `description`
- Методы: `is_credit()`, `signed_amount()`, `mark_reversed()`

### TransactionLimit

Лимиты операций по счёту.

- Поля: `account`, `per_operation_limit`, `daily_limit`, `spent_today`
- Методы: `check()`, `register()`, `reset_day()`

### Transfer

Перевод между двумя счетами.

- Поля: `source`, `target`, `amount`, `created_at`, `fee`, `status`
- Методы: `total_debit()`, `execute()`

### TwoFactorCode

Одноразовый код подтверждения.

- Поля: `customer`, `code`, `expires_at`, `used`
- Методы: `issue()`, `is_valid()`, `consume()`

### Vault

Хранилище наличных отделения.

- Поля: `branch`, `cash`, `capacity`
- Методы: `deposit_cash()`, `withdraw_cash()`, `fill_percent()`
