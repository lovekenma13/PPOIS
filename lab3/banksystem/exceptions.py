"""Собственные исключения банковской системы."""


class BankError(Exception):
    """Базовое исключение предметной области."""


class InvalidDataError(BankError):
    """Некорректные входные данные."""


class DuplicateRecordError(BankError):
    """Запись с таким идентификатором уже существует."""


class AccountNotFoundError(BankError):
    """Счёт или клиент не найден."""


class AccountStatusError(BankError):
    """Операция невозможна из-за состояния счёта."""


class InsufficientFundsError(BankError):
    """Недостаточно средств."""


class LimitExceededError(BankError):
    """Превышен лимит операции."""


class CardBlockedError(BankError):
    """Карта заблокирована или просрочена."""


class InvalidPinError(BankError):
    """Неверный или некорректный PIN-код."""


class AuthenticationError(BankError):
    """Одноразовый код недействителен."""


class LoanRejectedError(BankError):
    """Кредитная заявка отклонена или некорректна."""


class AtmOutOfCashError(BankError):
    """В банкомате недостаточно наличных."""


class FraudSuspectedError(BankError):
    """Операция похожа на мошенническую."""


class ExchangeRateNotFoundError(BankError):
    """Курс обмена валют не найден."""


class AccessDeniedError(BankError):
    """Действие запрещено политикой доступа."""


class DepositTermError(BankError):
    """Срок вклада ещё не истёк или вклад закрыт."""
