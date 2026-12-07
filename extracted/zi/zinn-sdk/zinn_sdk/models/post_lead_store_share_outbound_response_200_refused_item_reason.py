from enum import StrEnum


class PostLeadStoreShareOutboundResponse200RefusedItemReason(StrEnum):
    BAD_CAMPAIGN = "bad_campaign"
    BAD_JOB_URL = "bad_job_url"
    BAD_REQUEST_ID = "bad_request_id"
    BAD_ROW = "bad_row"
    CUSTOMER_OF_ANY_PROJECT = "customer_of_any_project"
    INVALID_SYNTAX = "invalid_syntax"
    LEGAL_DESK_HELD = "legal_desk_held"
    NEVER_MAILABLE = "never_mailable"
    SUPPRESSED = "suppressed"

    def __str__(self) -> str:
        return str(self.value)
