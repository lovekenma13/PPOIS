# Лабораторная работа №2. Спортивный клуб

Крупный ООП-проект на Python: объектная модель спортивного клуба
(члены клуба, тренеры, абонементы, залы, инвентарь, тренировки,
соревнования, финансы, магазин).

## Запуск

```bash
cd lab2
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python -m sportsclub_cli          # консольное меню
python -m unittest discover -v    # тесты
coverage run -m unittest discover && coverage report   # покрытие
ruff check .                      # линтер
```

## Структура

- `sportsclub/` — предметная область (классы, исключения, константы);
- `sportsclub_cli/` — консольный интерфейс, отделённый от предметной области;
- `tests/` — unit-тесты (`unittest`), покрытие более 90%;
- `tools/generate_readme.py` — генератор таблицы классов ниже.


## Итоговая статистика

| Показатель | Значение |
|---|---|
| Классы предметной области | 54 |
| Поля | 234 |
| Поведения (методы) | 207 |
| Ассоциации | 84 |
| Собственные исключения | 17 |

## Классы, поля, методы и ассоциации

Формат строки: `Класс | модуль | число полей | число методов | связанные классы`.

| Класс | Модуль | Поля | Методы | Ассоциации (связанные классы) |
|---|---|---|---|---|
| Address | facilities | 4 | 3 | — |
| Attendance | training | 4 | 3 | Member, TrainingSession |
| AttendanceReport | club | 4 | 5 | SportsClub, Visit |
| Award | competitions | 4 | 3 | Competition, Member |
| BodyMeasurement | health | 5 | 4 | Member |
| Budget | finance | 4 | 4 | — |
| Certification | people | 4 | 3 | — |
| Competition | competitions | 6 | 3 | CompetitionEntry, Sport |
| CompetitionEntry | competitions | 4 | 3 | Competition, Member, Payment |
| Discount | membership | 5 | 3 | — |
| EmergencyContact | people | 3 | 2 | — |
| Equipment | equipment | 6 | 6 | — |
| EquipmentRental | equipment | 5 | 5 | Equipment, Member |
| Exercise | training | 5 | 3 | Sport |
| Feedback | services | 4 | 3 | Member |
| FreezeRequest | membership | 6 | 4 | Manager, Membership |
| Hall | facilities | 5 | 4 | Equipment |
| HallCalendar | facilities | 2 | 4 | Hall, Reservation |
| InjuryRecord | health | 4 | 3 | Member |
| Inventory | equipment | 3 | 4 | Equipment, EquipmentRental, Hall, Member |
| Invoice | finance | 5 | 5 | InvoiceItem, Member, Payment |
| InvoiceItem | finance | 3 | 1 | — |
| Locker | facilities | 3 | 3 | Member |
| LockerRoom | facilities | 3 | 4 | Locker, Member |
| LoyaltyAccount | membership | 3 | 4 | Member |
| MaintenanceRecord | equipment | 5 | 4 | Equipment, Staff |
| Manager | people | 3 | 4 | Discount, Staff |
| Match | competitions | 6 | 5 | Competition, Team |
| MedicalCertificate | health | 4 | 3 | — |
| Member | people | 7 | 7 | EmergencyContact, MedicalCertificate, Membership |
| Membership | membership | 6 | 7 | Member, MembershipPlan |
| MembershipPlan | membership | 5 | 3 | Discount |
| Notification | services | 4 | 3 | Person |
| NutritionPlan | health | 5 | 3 | Member |
| Payment | finance | 5 | 4 | Member |
| PayrollRecord | finance | 4 | 3 | Staff |
| Person | people | 5 | 4 | — |
| PersonalPlan | training | 6 | 4 | Member, Trainer, TrainingProgram |
| Pool | facilities | 3 | 3 | Staff |
| Ranking | competitions | 2 | 3 | Member, Sport |
| Receptionist | people | 2 | 3 | LockerRoom, Member |
| Refund | finance | 4 | 3 | Manager, Payment |
| Reservation | facilities | 5 | 3 | Hall, Member |
| Schedule | training | 2 | 5 | Trainer, TrainingSession |
| ShopItem | services | 4 | 3 | — |
| ShopOrder | services | 4 | 3 | Member, ShopItem |
| Sport | training | 3 | 3 | — |
| SportsClub | club | 6 | 8 | Address, Hall, Member, MembershipPlan, Staff |
| Staff | people | 4 | 3 | — |
| Team | competitions | 5 | 4 | Member, Sport, Trainer |
| Trainer | people | 5 | 6 | Certification, Member, Sport |
| TrainingProgram | training | 5 | 4 | Exercise, Sport |
| TrainingSession | training | 7 | 6 | Hall, Member, Trainer, TrainingProgram |
| Visit | membership | 4 | 4 | Hall, Member |

## Исключения

- `SportsClubError` — Базовое исключение предметной области.
- `InvalidMemberDataError` — Некорректные данные человека или записи.
- `DuplicateRecordError` — Запись с таким идентификатором уже существует.
- `MembershipExpiredError` — Абонемент отсутствует, закончился или заморожен.
- `PlanNotFoundError` — Тарифный план не найден.
- `InsufficientFundsError` — Недостаточно средств или бонусных баллов.
- `PaymentDeclinedError` — Платёж или скидка отклонены.
- `TrainerUnavailableError` — Тренер занят или не может принять клиента.
- `HallOverbookedError` — Зал занят или вместимость превышена.
- `SessionFullError` — На тренировке нет свободных мест.
- `EquipmentUnavailableError` — Инвентарь недоступен для аренды.
- `OutOfStockError` — Товара нет на складе магазина.
- `InvalidScheduleError` — Некорректное время, расписание или даты.
- `AgeRestrictionError` — Возраст не подходит для услуги.
- `MedicalClearanceError` — Нет действующей медицинской справки.
- `LockerUnavailableError` — Нет свободных шкафчиков.
- `CompetitionEntryError` — Регистрация на соревнование или в команду невозможна.

## Подробное описание классов

### Address

Почтовый адрес.

- Поля: `street`, `city`, `postal_code`, `country`
- Методы: `full_address()`, `is_same_city()`, `is_complete()`

### Attendance

Отметка о посещении тренировки.

- Поля: `member`, `session`, `attended`, `marked_at`
- Методы: `mark_present()`, `mark_absent()`, `was_late()`

### AttendanceReport

Отчёт о посещаемости клуба за период.

- Поля: `club`, `period_start`, `period_end`, `visits`
- Методы: `add_visit()`, `total_visits()`, `unique_visitors()`, `average_duration_minutes()`, `busiest_hour()`

### Award

Награда участнику соревнования.

- Поля: `member`, `competition`, `place`, `awarded_on`
- Методы: `medal_name()`, `is_podium()`, `bonus_points()`

### BodyMeasurement

Замер параметров тела.

- Поля: `member`, `measured_on`, `weight_kg`, `height_cm`, `body_fat_percent`
- Методы: `body_mass_index()`, `is_healthy_bmi()`, `fat_mass_kg()`, `weight_change_since()`

### Budget

Бюджет клуба за период.

- Поля: `name`, `income`, `expenses`, `reserve`
- Методы: `register_income()`, `register_expense()`, `balance()`, `is_deficit()`

### Certification

Квалификационный сертификат тренера.

- Поля: `title`, `issuer`, `issued_on`, `valid_until`
- Методы: `is_valid_on()`, `days_until_expiry()`, `renew()`

### Competition

Соревнование клуба.

- Поля: `name`, `sport`, `held_on`, `entry_fee`, `max_entries`, `entries`
- Методы: `open_places()`, `is_registration_open()`, `register()`

### CompetitionEntry

Заявка участника на соревнование.

- Поля: `competition`, `member`, `registered_on`, `paid`
- Методы: `confirm()`, `is_confirmed()`, `withdraw()`

### Discount

Скидка по промокоду.

- Поля: `code`, `percent`, `valid_until`, `max_uses`, `uses`
- Методы: `is_valid_on()`, `remaining_uses()`, `apply_to()`

### EmergencyContact

Контакт для экстренной связи.

- Поля: `name`, `phone`, `relation`
- Методы: `describe()`, `is_reachable()`

### Equipment

Единица спортивного оборудования.

- Поля: `name`, `serial_number`, `condition`, `purchase_date`, `price`, `hours_used`
- Методы: `is_usable()`, `age_years()`, `current_value()`, `log_usage()`, `mark_broken()`, `repair()`

### EquipmentRental

Аренда единицы оборудования членом клуба.

- Поля: `equipment`, `member`, `rented_at`, `due_at`, `returned_at`
- Методы: `is_active()`, `is_overdue()`, `overdue_days()`, `overdue_fee()`, `close()`

### Exercise

Упражнение: подходы, повторения, отдых.

- Поля: `name`, `sport`, `repetitions`, `sets`, `rest_seconds`
- Методы: `total_repetitions()`, `estimated_minutes()`, `scale()`

### Feedback

Отзыв члена клуба.

- Поля: `member`, `rating`, `comment`, `submitted_at`
- Методы: `validate()`, `is_positive()`, `preview()`

### FreezeRequest

Заявка на заморозку абонемента.

- Поля: `membership`, `start_date`, `days`, `reason`, `approved`, `approved_by`
- Методы: `validate()`, `end_date()`, `overlaps()`, `approve()`

### Hall

Зал клуба.

- Поля: `name`, `hall_type`, `capacity`, `area_sq_m`, `equipment`
- Методы: `fits()`, `area_per_person()`, `install_equipment()`, `usable_equipment()`

### HallCalendar

Календарь броней одного зала.

- Поля: `hall`, `reservations`
- Методы: `add()`, `cancel()`, `reservations_on()`, `booked_minutes()`

### InjuryRecord

Запись о травме.

- Поля: `member`, `description`, `injured_on`, `recovered_on`
- Методы: `is_active_on()`, `mark_recovered()`, `recovery_days()`

### Inventory

Склад инвентаря зала.

- Поля: `location`, `items`, `rentals`
- Методы: `add_item()`, `find_available()`, `rent()`, `return_item()`

### Invoice

Счёт на оплату услуг.

- Поля: `member`, `issued_on`, `due_on`, `items`, `paid`
- Методы: `add_item()`, `total()`, `is_overdue()`, `late_fee()`, `pay()`

### InvoiceItem

Строка счёта.

- Поля: `description`, `quantity`, `unit_price`
- Методы: `total()`

### Locker

Шкафчик в раздевалке.

- Поля: `number`, `room_name`, `occupant`
- Методы: `is_free()`, `assign()`, `release()`

### LockerRoom

Раздевалка со шкафчиками.

- Поля: `name`, `floor`, `lockers`
- Методы: `free_lockers()`, `find_locker_of()`, `issue()`, `release_member()`

### LoyaltyAccount

Бонусный счёт члена клуба.

- Поля: `owner`, `points`, `tier`
- Методы: `earn()`, `earn_for_payment()`, `spend()`, `refresh_tier()`

### MaintenanceRecord

Запись об обслуживании оборудования.

- Поля: `equipment`, `technician`, `performed_on`, `cost`, `notes`
- Методы: `apply()`, `is_expensive()`, `summary()`, `total_with()`

### Manager

Менеджер клуба: руководит сотрудниками и согласует скидки.

- Поля: `department`, `discount_limit_percent`, `subordinates`
- Методы: `assign()`, `dismiss()`, `approve_discount()`, `team_payroll()`

### Match

Матч между двумя командами.

- Поля: `competition`, `home`, `away`, `home_score`, `away_score`, `played`
- Методы: `record_result()`, `is_draw()`, `winner()`, `total_goals()`, `points_for()`

### MedicalCertificate

Медицинская справка о допуске к занятиям.

- Поля: `doctor_name`, `issued_on`, `valid_until`, `allows_sports`
- Методы: `is_valid_on()`, `days_left()`, `renew()`

### Member

Член клуба с кошельком, абонементом и медицинской справкой.

- Поля: `member_id`, `joined_on`, `emergency_contact`, `status`, `wallet_balance`, `membership`, `medical_certificate`
- Методы: `deposit()`, `withdraw()`, `attach_membership()`, `submit_medical_certificate()`, `has_active_membership()`, `ensure_can_visit()`, `membership_ends_within()`

### Membership

Абонемент члена клуба.

- Поля: `plan`, `owner`, `start_date`, `end_date`, `remaining_visits`, `frozen`
- Методы: `from_plan()`, `is_active_on()`, `days_left()`, `consume_visit()`, `extend()`, `freeze()`, `unfreeze()`

### MembershipPlan

Тарифный план абонемента.

- Поля: `name`, `monthly_price`, `duration_days`, `visits_limit`, `includes_pool`
- Методы: `is_unlimited()`, `total_price()`, `discounted_price()`

### Notification

Уведомление человеку.

- Поля: `recipient`, `message`, `channel`, `sent_at`
- Методы: `send()`, `is_sent()`, `preview()`

### NutritionPlan

План питания.

- Поля: `member`, `daily_calories`, `protein_grams`, `carbs_grams`, `fat_grams`
- Методы: `macro_calories()`, `is_balanced()`, `adjust_calories()`

### Payment

Платёж члена клуба.

- Поля: `member`, `amount`, `method`, `status`, `paid_at`
- Методы: `process()`, `decline()`, `is_refundable()`, `mark_refunded()`

### PayrollRecord

Расчётная ведомость сотрудника.

- Поля: `staff`, `period_start`, `bonus`, `penalty`
- Методы: `gross()`, `tax()`, `net()`

### Person

Человек: общие данные членов клуба и сотрудников.

- Поля: `first_name`, `last_name`, `birth_date`, `phone`, `email`
- Методы: `full_name()`, `age_on()`, `is_adult()`, `update_contact()`

### PersonalPlan

Персональный план занятий с тренером.

- Поля: `member`, `trainer`, `program`, `goal`, `start_date`, `weekly_sessions`
- Методы: `end_date()`, `is_active_on()`, `total_sessions()`, `progress_percent()`

### Pool

Бассейн с дорожками и спасателем.

- Поля: `lanes`, `water_temperature`, `lifeguard`
- Методы: `swimmers_per_lane()`, `assign_lifeguard()`, `is_safe()`

### Ranking

Рейтинг участников по виду спорта.

- Поля: `sport`, `scores`
- Методы: `add_score()`, `top()`, `position_of()`

### Receptionist

Администратор на ресепшене.

- Поля: `desk_number`, `languages`
- Методы: `speaks()`, `check_in()`, `issue_locker()`

### Refund

Возврат средств по платежу.

- Поля: `payment`, `amount`, `reason`, `approved_by`
- Методы: `validate()`, `approve()`, `apply()`

### Reservation

Бронь зала на интервал времени.

- Поля: `hall`, `member`, `start`, `end`, `attendees`
- Методы: `duration_minutes()`, `overlaps()`, `validate()`

### Schedule

Расписание тренировок клуба.

- Поля: `club_name`, `sessions`
- Методы: `add()`, `cancel()`, `sessions_for_trainer()`, `sessions_on()`, `next_session()`

### ShopItem

Товар в магазине клуба.

- Поля: `sku`, `name`, `price`, `stock`
- Методы: `is_in_stock()`, `reserve()`, `restock()`

### ShopOrder

Заказ члена клуба в магазине.

- Поля: `member`, `ordered_at`, `lines`, `paid`
- Методы: `add_line()`, `total()`, `checkout()`

### Sport

Вид спорта.

- Поля: `name`, `team_size`, `indoor`
- Методы: `is_team_sport()`, `is_individual()`, `minimum_players_for_match()`

### SportsClub

Спортивный клуб: члены, сотрудники, тарифы и залы.

- Поля: `name`, `address`, `members`, `staff`, `plans`, `halls`
- Методы: `register_member()`, `find_member()`, `hire()`, `add_plan()`, `add_hall()`, `find_hall()`, `sell_membership()`, `active_members()`

### Staff

Сотрудник клуба.

- Поля: `staff_id`, `position`, `monthly_salary`, `hired_on`
- Методы: `years_of_service()`, `is_senior()`, `raise_salary()`

### Team

Команда клуба.

- Поля: `name`, `sport`, `captain`, `coach`, `players`
- Методы: `add_player()`, `remove_player()`, `is_complete()`, `roster_size()`

### Trainer

Тренер со специализацией, сертификатами и клиентами.

- Поля: `specialization`, `hourly_rate`, `certifications`, `clients`, `max_clients`
- Методы: `add_certification()`, `has_valid_certification()`, `session_price()`, `can_teach()`, `accept_client()`, `release_client()`

### TrainingProgram

Программа тренировок.

- Поля: `name`, `sport`, `level`, `duration_weeks`, `exercises`
- Методы: `add_exercise()`, `total_minutes()`, `is_suitable_for()`, `weekly_load_minutes()`

### TrainingSession

Групповая тренировка в зале.

- Поля: `program`, `trainer`, `hall`, `start`, `duration_minutes`, `capacity`, `participants`
- Методы: `end_time()`, `free_places()`, `is_full()`, `overlaps()`, `enroll()`, `unenroll()`

### Visit

Посещение клуба.

- Поля: `member`, `entered_at`, `left_at`, `hall`
- Методы: `is_open()`, `close()`, `duration_minutes()`, `assign_hall()`
