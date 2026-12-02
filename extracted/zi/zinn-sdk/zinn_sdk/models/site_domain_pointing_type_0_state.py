from enum import StrEnum


class SiteDomainPointingType0State(StrEnum):
    AWAITING_POINTING = "awaiting_pointing"
    AWAITING_RECORD = "awaiting_record"
    MOVING_IN = "moving_in"
    NOT_REGISTERED = "not_registered"
    POINTED_ELSEWHERE = "pointed_elsewhere"
    PROPAGATING = "propagating"
    SERVING = "serving"
    SERVING_VIA_OTHER_DNS = "serving_via_other_dns"
    UNKNOWN = "unknown"
    ZONE_EXPIRED = "zone_expired"

    def __str__(self) -> str:
        return str(self.value)
