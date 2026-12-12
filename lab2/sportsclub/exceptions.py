"""Собственные исключения спортивного клуба."""


class SportsClubError(Exception):
    """Базовое исключение предметной области."""


class InvalidMemberDataError(SportsClubError):
    """Некорректные данные человека или записи."""


class DuplicateRecordError(SportsClubError):
    """Запись с таким идентификатором уже существует."""


class MembershipExpiredError(SportsClubError):
    """Абонемент отсутствует, закончился или заморожен."""


class PlanNotFoundError(SportsClubError):
    """Тарифный план не найден."""


class InsufficientFundsError(SportsClubError):
    """Недостаточно средств или бонусных баллов."""


class PaymentDeclinedError(SportsClubError):
    """Платёж или скидка отклонены."""


class TrainerUnavailableError(SportsClubError):
    """Тренер занят или не может принять клиента."""


class HallOverbookedError(SportsClubError):
    """Зал занят или вместимость превышена."""


class SessionFullError(SportsClubError):
    """На тренировке нет свободных мест."""


class EquipmentUnavailableError(SportsClubError):
    """Инвентарь недоступен для аренды."""


class OutOfStockError(SportsClubError):
    """Товара нет на складе магазина."""


class InvalidScheduleError(SportsClubError):
    """Некорректное время, расписание или даты."""


class AgeRestrictionError(SportsClubError):
    """Возраст не подходит для услуги."""


class MedicalClearanceError(SportsClubError):
    """Нет действующей медицинской справки."""


class LockerUnavailableError(SportsClubError):
    """Нет свободных шкафчиков."""


class CompetitionEntryError(SportsClubError):
    """Регистрация на соревнование или в команду невозможна."""
