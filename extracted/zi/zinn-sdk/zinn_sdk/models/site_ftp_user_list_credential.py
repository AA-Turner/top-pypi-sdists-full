from enum import StrEnum


class SiteFtpUserListCredential(StrEnum):
    PASSWORD = "password"
    PUBLIC_KEY = "public_key"
    SSH = "ssh"

    def __str__(self) -> str:
        return str(self.value)
