from enum import StrEnum


class AdminAiModelCatalogueChangeKind(StrEnum):
    ADDED = "added"
    HELD_UNPRICED = "held_unpriced"
    MIGRATED = "migrated"
    PRICE = "price"
    PROVIDER_FAILED = "provider_failed"
    PUBLISHED = "published"
    RECOMMENDED = "recommended"
    REMOVED = "removed"
    RETIRING = "retiring"
    RETURNED = "returned"

    def __str__(self) -> str:
        return str(self.value)
