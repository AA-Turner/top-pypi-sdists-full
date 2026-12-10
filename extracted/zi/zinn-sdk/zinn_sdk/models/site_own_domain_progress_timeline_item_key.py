from enum import StrEnum


class SiteOwnDomainProgressTimelineItemKey(StrEnum):
    CERTIFICATE = "certificate"
    HTTPS_LIVE = "https_live"
    MAIL_RECORDS = "mail_records"
    NAME_ACCEPTED = "name_accepted"
    POINTING_METHOD = "pointing_method"
    RECORDS = "records"
    VERIFICATION = "verification"

    def __str__(self) -> str:
        return str(self.value)
