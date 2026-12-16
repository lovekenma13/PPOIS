"""Безопасность: аудит, мошенничество, одноразовые коды, права доступа."""
from __future__ import annotations

from dataclasses import field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from banksystem.base import entity
from banksystem.constants import FRAUD_AMOUNT_THRESHOLD, MAX_OPERATIONS_PER_HOUR, OTP_VALID_MINUTES
from banksystem.enums import RiskLevel
from banksystem.exceptions import AccessDeniedError, AuthenticationError, FraudSuspectedError

if TYPE_CHECKING:
    from banksystem.people import Customer
    from banksystem.transactions import Transaction

ONE_HOUR = timedelta(hours=1)


@entity
class AuditEntry:
    """Запись журнала аудита."""

    actor: str
    action: str
    timestamp: datetime
    details: str = ""

    def describe(self) -> str:
        return f"{self.timestamp:%Y-%m-%d %H:%M} {self.actor}: {self.action} {self.details}".strip()

    def involves(self, actor: str) -> bool:
        return self.actor == actor


@entity
class FraudAlert:
    """Предупреждение о подозрительной операции."""

    transaction: Transaction
    reason: str
    risk: RiskLevel
    raised_at: datetime
    resolved: bool = False

    def resolve(self) -> None:
        self.resolved = True

    def is_critical(self) -> bool:
        return self.risk is RiskLevel.HIGH and not self.resolved


@entity
class FraudDetector:
    """Простейшая проверка операций на мошенничество."""

    amount_threshold: Decimal = FRAUD_AMOUNT_THRESHOLD
    max_per_hour: int = MAX_OPERATIONS_PER_HOUR
    blacklist: set[str] = field(default_factory=set)

    def add_to_blacklist(self, account_number: str) -> None:
        self.blacklist.add(account_number)

    def is_blacklisted(self, account_number: str) -> bool:
        return account_number in self.blacklist

    def inspect(self, transaction: Transaction, recent: list[Transaction]) -> FraudAlert | None:
        verdict = self._assess(transaction, recent)
        if verdict is None:
            return None
        risk, reason = verdict
        return FraudAlert(transaction=transaction, reason=reason, risk=risk, raised_at=transaction.created_at)

    def ensure_safe(self, transaction: Transaction, recent: list[Transaction]) -> None:
        alert = self.inspect(transaction, recent)
        if alert is not None and alert.is_critical():
            raise FraudSuspectedError(alert.reason)

    def _assess(self, transaction: Transaction, recent: list[Transaction]) -> tuple[RiskLevel, str] | None:
        if self.is_blacklisted(transaction.account.number):
            return RiskLevel.HIGH, "Счёт в чёрном списке"
        if transaction.amount >= self.amount_threshold:
            return RiskLevel.HIGH, "Слишком крупная операция"
        window_start = transaction.created_at - ONE_HOUR
        count = sum(1 for item in recent if item.created_at >= window_start)
        if count >= self.max_per_hour:
            return RiskLevel.MEDIUM, "Слишком частые операции"
        return None


@entity
class TwoFactorCode:
    """Одноразовый код подтверждения."""

    customer: Customer
    code: str
    expires_at: datetime
    used: bool = False

    @staticmethod
    def issue(customer: Customer, code: str, now: datetime) -> TwoFactorCode:
        return TwoFactorCode(customer=customer, code=code, expires_at=now + timedelta(minutes=OTP_VALID_MINUTES))

    def is_valid(self, entered: str, now: datetime) -> bool:
        return not self.used and entered == self.code and now <= self.expires_at

    def consume(self, entered: str, now: datetime) -> None:
        if not self.is_valid(entered, now):
            raise AuthenticationError("Код недействителен")
        self.used = True


@entity
class AccessPolicy:
    """Права доступа роли."""

    role: str
    allowed_actions: set[str] = field(default_factory=set)

    def allows(self, action: str) -> bool:
        return action in self.allowed_actions

    def ensure_allowed(self, action: str) -> None:
        if not self.allows(action):
            raise AccessDeniedError(f"Роль {self.role} не может выполнять {action}")

    def grant(self, action: str) -> None:
        self.allowed_actions.add(action)

    def revoke(self, action: str) -> None:
        self.allowed_actions.discard(action)
