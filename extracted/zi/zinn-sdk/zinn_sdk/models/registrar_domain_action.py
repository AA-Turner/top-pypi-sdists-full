from enum import StrEnum


class RegistrarDomainAction(StrEnum):
    AUTH_CODE = "auth_code"
    AUTO_RENEW_OFF = "auto_renew_off"
    AUTO_RENEW_ON = "auto_renew_on"
    LOCK = "lock"
    PRIVACY_OFF = "privacy_off"
    PRIVACY_ON = "privacy_on"
    UNLOCK = "unlock"

    def __str__(self) -> str:
        return str(self.value)
