from enum import StrEnum


class VendorFailureClass(StrEnum):
    CREDENTIAL_PROBLEM = "credential_problem"
    OUR_FAULT = "our_fault"
    PROVIDER_OUTAGE = "provider_outage"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
