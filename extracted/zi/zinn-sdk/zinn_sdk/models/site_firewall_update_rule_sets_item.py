from enum import StrEnum


class SiteFirewallUpdateRuleSetsItem(StrEnum):
    BLOCK_AGGRESSIVE_BOTS = "block_aggressive_bots"
    BLOCK_AUTHOR_SCANS = "block_author_scans"
    BLOCK_INFO_FILES = "block_info_files"
    BLOCK_PHP_IN_UPLOADS = "block_php_in_uploads"

    def __str__(self) -> str:
        return str(self.value)
