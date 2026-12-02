from enum import StrEnum


class GetConnectorStatusResponse200ReasonKey(StrEnum):
    CONNECTOR_REFUSED_NOT_IN_GOOD_STANDING = "connector.refused.not_in_good_standing"

    def __str__(self) -> str:
        return str(self.value)
