from enum import StrEnum


class PostLeadStoreShareOutboundResponse200RefusedItemReason(StrEnum):
    BAD_CAMPAIGN = "bad_campaign"
    BAD_JOB_URL = "bad_job_url"
    BAD_REQUEST_ID = "bad_request_id"
    BAD_ROW = "bad_row"
    BAD_STEPS = "bad_steps"
    BAD_STEP_DAY = "bad_step_day"
    BAD_STEP_LINK = "bad_step_link"
    BAD_STEP_SUBJECT = "bad_step_subject"
    BAD_STEP_TEXT = "bad_step_text"
    BAD_UNSUBSCRIBE_URL = "bad_unsubscribe_url"
    CUSTOMER_OF_ANY_PROJECT = "customer_of_any_project"
    INVALID_SYNTAX = "invalid_syntax"
    LEGAL_DESK_HELD = "legal_desk_held"
    NEVER_MAILABLE = "never_mailable"
    STEP_HTML_TOO_BIG = "step_html_too_big"
    SUPPRESSED = "suppressed"

    def __str__(self) -> str:
        return str(self.value)
