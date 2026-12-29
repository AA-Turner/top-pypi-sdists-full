from enum import StrEnum


class SiteCleanerJobMessageCode(StrEnum):
    ADDON_INACTIVE = "addon_inactive"
    BACKUP_GONE = "backup_gone"
    CMS_NO_ANSWER = "cms_no_answer"
    DB_BACKUP_FAILED = "db_backup_failed"
    FILE_BACKUP_FAILED = "file_backup_failed"
    FOREIGN_DB = "foreign_db"
    JOB_UNNAMED = "job_unnamed"
    NOT_ONLINE = "not_online"
    NOT_OWN_FLEET = "not_own_fleet"
    NOT_STARTED = "not_started"
    NO_SPACE = "no_space"
    SITE_NO_ANSWER = "site_no_answer"
    STEP_FAILED = "step_failed"
    UNDO_INCOMPLETE = "undo_incomplete"
    UNEXPECTED = "unexpected"
    UNREADABLE_ANSWER = "unreadable_answer"

    def __str__(self) -> str:
        return str(self.value)
