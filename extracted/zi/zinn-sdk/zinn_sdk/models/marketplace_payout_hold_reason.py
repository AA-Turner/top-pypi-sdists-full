from enum import StrEnum


class MarketplacePayoutHoldReason(StrEnum):
    AWAITING_MANUAL_SEND = "awaiting_manual_send"
    BELOW_RAIL_MINIMUM = "below_rail_minimum"
    DESTINATION_COOLING_OFF = "destination_cooling_off"
    NO_DESTINATION = "no_destination"
    OVER_PER_PAYOUT_CEILING = "over_per_payout_ceiling"
    OVER_PER_RUN_CEILING = "over_per_run_ceiling"
    PAYOUT_METHOD_RETIRED = "payout_method_retired"
    SELLER_NOT_IN_GOOD_STANDING = "seller_not_in_good_standing"
    UNVERIFIED_VENDOR = "unverified_vendor"

    def __str__(self) -> str:
        return str(self.value)
