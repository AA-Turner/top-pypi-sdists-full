from enum import StrEnum


class PartnerSiteMoveStep(StrEnum):
    CANCELLED = "cancelled"
    CHECKING = "checking"
    CREATING_SITE = "creating_site"
    DOWNLOADING = "downloading"
    FAILED = "failed"
    IMPORTING_DATABASE = "importing_database"
    IMPORTING_FILES = "importing_files"
    LIVE = "live"
    QUEUED = "queued"
    READY_TO_SWITCH = "ready_to_switch"
    SECURING = "securing"
    SWITCHING = "switching"
    WAITING_FOR_DNS = "waiting_for_dns"
    WAITING_FOR_SPACE = "waiting_for_space"

    def __str__(self) -> str:
        return str(self.value)
