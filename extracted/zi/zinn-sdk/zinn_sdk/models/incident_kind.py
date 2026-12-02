from enum import StrEnum


class IncidentKind(StrEnum):
    BACKUP = "backup"
    BOX = "box"
    CDN_SUSPENDED = "cdn_suspended"
    CERTIFICATE = "certificate"
    CLUSTER = "cluster"
    DATABASE = "database"
    DNS = "dns"
    MAIL = "mail"
    PLATFORM_ALERT = "platform_alert"
    REDIRECT_LOOP = "redirect_loop"
    SITE_DOWN = "site_down"
    SITE_ERRORS = "site_errors"
    SITE_SLOW = "site_slow"

    def __str__(self) -> str:
        return str(self.value)
