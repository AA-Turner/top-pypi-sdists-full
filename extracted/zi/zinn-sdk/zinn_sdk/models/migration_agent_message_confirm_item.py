from enum import StrEnum


class MigrationAgentMessageConfirmItem(StrEnum):
    MIGRATION_CANCEL = "migration_cancel"
    MIGRATION_ROLLBACK = "migration_rollback"
    MIGRATION_START = "migration_start"
    MIGRATION_START_NEW_SITE = "migration_start_new_site"

    def __str__(self) -> str:
        return str(self.value)
