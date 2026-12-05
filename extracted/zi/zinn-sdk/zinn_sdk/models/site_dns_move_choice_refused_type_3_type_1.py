from enum import StrEnum


class SiteDnsMoveChoiceRefusedType3Type1(StrEnum):
    CDN_RUNS_DNS = "cdn_runs_dns"
    INCOMPATIBLE = "incompatible"
    NO_APEX = "no_apex"

    def __str__(self) -> str:
        return str(self.value)
