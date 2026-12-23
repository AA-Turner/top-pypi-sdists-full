from enum import StrEnum


class ContainerBuildFailureCode(StrEnum):
    NOT_IN_CONTEXT = "not_in_context"
    NO_DOCKERFILE = "no_dockerfile"
    SYNTAX_FRONTEND = "syntax_frontend"
    VALUE_0 = ""
    WEB_PAGE = "web_page"

    def __str__(self) -> str:
        return str(self.value)
