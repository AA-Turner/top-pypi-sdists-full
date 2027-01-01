from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SubscriberConfiguration:
    first_consumption_timestamp: datetime
