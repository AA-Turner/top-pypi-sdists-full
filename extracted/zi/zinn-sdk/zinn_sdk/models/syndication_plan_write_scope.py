from enum import StrEnum


class SyndicationPlanWriteScope(StrEnum):
    ORG_DEFAULT = "org_default"
    POST = "post"
    RECIPE = "recipe"

    def __str__(self) -> str:
        return str(self.value)
