from enum import StrEnum


class ContainerStarterLaunchPlan(StrEnum):
    CTR_1G = "ctr_1g"
    CTR_2G = "ctr_2g"
    CTR_4G = "ctr_4g"
    CTR_512M = "ctr_512m"
    CTR_8G = "ctr_8g"
    CTR_FREE = "ctr_free"

    def __str__(self) -> str:
        return str(self.value)
