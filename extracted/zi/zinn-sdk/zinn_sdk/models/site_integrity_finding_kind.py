from enum import StrEnum


class SiteIntegrityFindingKind(StrEnum):
    ADDRESS = "address"
    ATTACKER_PERSISTENCE = "attacker_persistence"
    CORE_EXTRA = "core_extra"
    CORE_MISSING = "core_missing"
    CORE_MODIFIED = "core_modified"
    INJECTED_CONTENT = "injected_content"
    MALWARE_FILE = "malware_file"
    ROGUE_ADMIN = "rogue_admin"
    UNCHECKED = "unchecked"

    def __str__(self) -> str:
        return str(self.value)
