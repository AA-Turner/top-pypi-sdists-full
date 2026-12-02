from enum import StrEnum


class SiteSeoSettingsReason(StrEnum):
    NOT_ENTITLED = "not_entitled"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NO_KEY_CONNECTED = "no_key_connected"
    OWN_KEY_UNUSABLE = "own_key_unusable"
    RESELLER_ADDON_REQUIRED = "reseller_addon_required"

    def __str__(self) -> str:
        return str(self.value)
