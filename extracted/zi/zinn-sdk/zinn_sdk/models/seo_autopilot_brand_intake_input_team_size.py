from enum import StrEnum


class SeoAutopilotBrandIntakeInputTeamSize(StrEnum):
    VALUE_0 = ""
    VALUE_1 = "1"
    VALUE_2 = "2-10"
    VALUE_3 = "11-50"
    VALUE_4 = "51-200"
    VALUE_5 = "201-500"
    VALUE_6 = "501-1000"
    VALUE_7 = "1001+"

    def __str__(self) -> str:
        return str(self.value)
