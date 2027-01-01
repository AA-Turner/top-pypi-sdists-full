"""Deployment-owned message policy; defaults preserve the existing wire behavior."""

from dataclasses import dataclass
from enum import Enum
import hashlib
import json


class LateSystem(str, Enum):
    PRESERVE = "preserve"
    TO_USER_REMINDER = "to_user_reminder"


class AdjacentUser(str, Enum):
    PRESERVE = "preserve"
    MERGE_TEXT = "merge_text"


@dataclass(frozen=True)
class MessagePolicy:
    late_system: LateSystem = LateSystem.PRESERVE
    adjacent_user: AdjacentUser = AdjacentUser.PRESERVE

    def __post_init__(self):
        object.__setattr__(self, "late_system", LateSystem(self.late_system))
        object.__setattr__(self, "adjacent_user", AdjacentUser(self.adjacent_user))

    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict) or set(value) - {"late_system", "adjacent_user"}:
            raise ValueError("message_policy must contain only late_system and adjacent_user")
        return cls(**value)

    @property
    def active(self):
        return self.late_system != LateSystem.PRESERVE or self.adjacent_user != AdjacentUser.PRESERVE

    def resolved(self):
        return {"version": "1", "late_system": self.late_system.value,
                "adjacent_user": self.adjacent_user.value, "reminder_format": "system_reminder_v1"}

    @property
    def fingerprint(self):
        raw = json.dumps(self.resolved(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()
