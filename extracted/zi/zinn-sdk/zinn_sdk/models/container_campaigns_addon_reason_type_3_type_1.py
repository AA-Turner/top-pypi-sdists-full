from enum import StrEnum


class ContainerCampaignsAddonReasonType3Type1(StrEnum):
    NO_ACCESS = "no_access"
    NO_BRANCH = "no_branch"
    NO_CONNECTION = "no_connection"
    NO_REPO = "no_repo"
    PUSH_REFUSED = "push_refused"
    STARTER_TEMPLATE = "starter_template"
    UNKNOWN_LAYOUT = "unknown_layout"
    UPLOAD_TOO_LARGE = "upload_too_large"
    UPLOAD_UNREADABLE = "upload_unreadable"

    def __str__(self) -> str:
        return str(self.value)
