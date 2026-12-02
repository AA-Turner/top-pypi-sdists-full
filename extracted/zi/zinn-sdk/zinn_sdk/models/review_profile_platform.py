from enum import StrEnum


class ReviewProfilePlatform(StrEnum):
    GOOGLE = "google"
    TRIPADVISOR = "tripadvisor"
    TRUSTPILOT = "trustpilot"

    def __str__(self) -> str:
        return str(self.value)
