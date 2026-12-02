from enum import StrEnum


class PlatformTransferStatus(StrEnum):
    AWAITING_CUSTOMER = "awaiting_customer"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    PAYMENT_FAILED = "payment_failed"
    PREVIEW = "preview"
    QUEUED = "queued"
    SEO_QA = "seo_qa"

    def __str__(self) -> str:
        return str(self.value)
