from enum import StrEnum


class CampaignDbConnectionTlsMode(StrEnum):
    DISABLE = "disable"
    REQUIRE = "require"
    VERIFY = "verify"

    def __str__(self) -> str:
        return str(self.value)
