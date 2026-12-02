from enum import StrEnum


class SiteIntegrityFindingRepairReason(StrEnum):
    BACKUP_FAILED = "backup_failed"
    BOX_UNREACHABLE = "box_unreachable"
    FILES_UNMOVABLE = "files_unmovable"
    NEEDS_PERSON = "needs_person"
    REPAIR_FAILED = "repair_failed"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
