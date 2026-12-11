from enum import StrEnum


class SeoChecklistItemKind(StrEnum):
    ACCEPT_MANAGER_INVITE = "accept_manager_invite"
    DNS_TXT = "dns_txt"
    FORWARD_CODE_EMAIL = "forward_code_email"
    META_TAG = "meta_tag"
    PHONE_CODE = "phone_code"
    POSTCARD = "postcard"
    VERIFY_FILE = "verify_file"
    VIDEO = "video"

    def __str__(self) -> str:
        return str(self.value)
