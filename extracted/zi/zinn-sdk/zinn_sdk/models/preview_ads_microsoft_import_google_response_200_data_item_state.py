from enum import StrEnum


class PreviewAdsMicrosoftImportGoogleResponse200DataItemState(StrEnum):
    ALREADYTHERE = "alreadyThere"
    NEEDSMAXCPC = "needsMaxCpc"
    NOADGROUPS = "noAdGroups"
    NODAILYBUDGET = "noDailyBudget"
    NOMICROSOFTLANGUAGE = "noMicrosoftLanguage"
    NOMICROSOFTLOCATION = "noMicrosoftLocation"
    NOTSEARCH = "notSearch"
    QUEUED = "queued"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
