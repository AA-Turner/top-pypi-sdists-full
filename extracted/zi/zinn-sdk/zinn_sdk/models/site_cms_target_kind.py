from enum import StrEnum


class SiteCmsTargetKind(StrEnum):
    GIT_STATIC = "git_static"
    HEADLESS_REST = "headless_rest"
    VALUE_0 = ""
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
