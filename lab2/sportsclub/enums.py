"""Перечисления предметной области."""
from enum import Enum


class MemberStatus(Enum):
    ACTIVE = "active"
    FROZEN = "frozen"
    EXPIRED = "expired"


class PaymentMethod(Enum):
    CARD = "card"
    CASH = "cash"
    WALLET = "wallet"


class PaymentStatus(Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    REFUNDED = "refunded"
    DECLINED = "declined"


class EquipmentCondition(Enum):
    NEW = "new"
    GOOD = "good"
    WORN = "worn"
    BROKEN = "broken"


class HallType(Enum):
    GYM = "gym"
    STUDIO = "studio"
    POOL = "pool"
    COURT = "court"


class TrainingLevel(Enum):
    BEGINNER = 1
    INTERMEDIATE = 2
    ADVANCED = 3


class LoyaltyTier(Enum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"


class NotificationChannel(Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
