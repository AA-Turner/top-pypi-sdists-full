from enum import StrEnum


class AdsOfferingInputObjective(StrEnum):
    INSTALLS = "installs"
    LEADS = "leads"
    REVENUE = "revenue"
    TRAFFIC = "traffic"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
