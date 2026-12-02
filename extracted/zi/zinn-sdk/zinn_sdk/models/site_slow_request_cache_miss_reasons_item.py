from enum import StrEnum


class SiteSlowRequestCacheMissReasonsItem(StrEnum):
    ADMIN = "admin"
    AJAX = "ajax"
    COOKIE = "cookie"
    DISALLOWED_FILE = "disallowed_file"
    MOBILE = "mobile"
    PREVIEW = "preview"
    QUERY_STRING = "query_string"
    SEARCH = "search"
    URI_RULE = "uri_rule"
    USER_AGENT = "user_agent"

    def __str__(self) -> str:
        return str(self.value)
