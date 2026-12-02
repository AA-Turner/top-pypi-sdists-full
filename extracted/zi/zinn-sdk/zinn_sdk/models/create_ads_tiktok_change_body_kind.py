from enum import StrEnum


class CreateAdsTiktokChangeBodyKind(StrEnum):
    ADGROUPS = "adgroups"
    ADS = "ads"
    CAMPAIGNS = "campaigns"

    def __str__(self) -> str:
        return str(self.value)
