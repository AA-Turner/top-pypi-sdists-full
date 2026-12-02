from enum import StrEnum


class AdsShieldClickReasonsItem(StrEnum):
    BOT_UA = "bot_ua"
    CONVERTED = "converted"
    DATACENTER = "datacenter"
    GEO_MISMATCH = "geo_mismatch"
    NETWORK = "network"
    NO_JS = "no_js"
    REPEAT_IP = "repeat_ip"
    REPEAT_NETWORK = "repeat_network"
    ZERO_DWELL = "zero_dwell"

    def __str__(self) -> str:
        return str(self.value)
