from typing import Literal

MedicationFrequency = Literal[
    "once",
    "once_daily",
    "twice_daily",
    "three_times_daily",
    "four_times_daily",
    "every_4_hours",
    "every_6_hours",
    "every_8_hours",
    "every_12_hours",
    "every_48_hours",
    "weekly",
    "biweekly",
    "monthly",
    "as_needed",
    "other",
]
