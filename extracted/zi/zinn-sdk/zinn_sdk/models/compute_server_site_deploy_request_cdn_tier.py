from enum import StrEnum


class ComputeServerSiteDeployRequestCdnTier(StrEnum):
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)
