from enum import StrEnum


class SiteCmsTargetWriteKind(StrEnum):
    GIT_STATIC = "git_static"
    HEADLESS_REST = "headless_rest"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
