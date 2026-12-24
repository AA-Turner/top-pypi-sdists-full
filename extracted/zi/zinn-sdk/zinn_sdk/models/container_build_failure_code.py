from enum import StrEnum


class ContainerBuildFailureCode(StrEnum):
    BRANCH_NOT_FOUND = "branch_not_found"
    MISSING_LIBRARY = "missing_library"
    NOT_IN_CONTEXT = "not_in_context"
    NO_DOCKERFILE = "no_dockerfile"
    SECRETS_FOUND = "secrets_found"
    SYNTAX_FRONTEND = "syntax_frontend"
    VALUE_0 = ""
    WEB_PAGE = "web_page"

    def __str__(self) -> str:
        return str(self.value)
