from enum import StrEnum


class SiteCdnSettingsEdgeCacheTtl(StrEnum):
    PROVIDER_DEFAULT = "provider_default"
    VALUE_0 = "600"
    VALUE_1 = "1800"
    VALUE_10 = "432000"
    VALUE_11 = "518400"
    VALUE_12 = "648000"
    VALUE_13 = "691200"
    VALUE_14 = "777600"
    VALUE_15 = "864000"
    VALUE_16 = "950400"
    VALUE_17 = "1036800"
    VALUE_2 = "3600"
    VALUE_3 = "14400"
    VALUE_4 = "43200"
    VALUE_5 = "86400"
    VALUE_6 = "129600"
    VALUE_7 = "172800"
    VALUE_8 = "259200"
    VALUE_9 = "345600"

    def __str__(self) -> str:
        return str(self.value)
