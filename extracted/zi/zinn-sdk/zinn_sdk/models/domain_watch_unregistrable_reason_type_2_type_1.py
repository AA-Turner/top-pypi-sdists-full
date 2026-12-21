from enum import StrEnum


class DomainWatchUnregistrableReasonType2Type1(StrEnum):
    EXAMPLE = "example"
    NO_SUCH_TLD = "no_such_tld"
    PLATFORM_SUBDOMAIN = "platform_subdomain"
    PUBLIC_SUFFIX = "public_suffix"
    RESERVED_TLD = "reserved_tld"

    def __str__(self) -> str:
        return str(self.value)
