from enum import StrEnum

class NeedsYouList(StrEnum):
    ACCESS_CHANGES = "access-changes"
    ACCESS_TOKENS = "access-tokens"
    FORGE_NOTIFICATIONS = "forge-notifications"
    LEAKED_SECRETS = "leaked-secrets"
    MAIN_BRANCHES = "main-branches"
    OFFLINE_RUNNERS = "offline-runners"
    PUSH_MIRRORS = "push-mirrors"
    VULNERABILITY_REPORTS = "vulnerability-reports"

    def __str__(self) -> str:
        return str(self.value)
