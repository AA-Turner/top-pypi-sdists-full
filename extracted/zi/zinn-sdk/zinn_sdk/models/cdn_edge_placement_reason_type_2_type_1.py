from enum import StrEnum


class CdnEdgePlacementReasonType2Type1(StrEnum):
    DOMAIN_MOVED_AWAY = "domain_moved_away"
    DOMAIN_NOT_REGISTERED = "domain_not_registered"
    EARLIER_ATTEMPT_FAILED = "earlier_attempt_failed"
    PROVIDER_REFUSED = "provider_refused"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
