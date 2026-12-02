from enum import StrEnum


class AdsGrowPlanCalendarItemPeak(StrEnum):
    BACK_TO_WORK = "back_to_work"
    BLACK_FRIDAY = "black_friday"
    CYBER_MONDAY = "cyber_monday"
    NEW_YEAR = "new_year"
    YEAR_END = "year_end"

    def __str__(self) -> str:
        return str(self.value)
