from enum import StrEnum


class LeadsFiltersAudiencesItem(StrEnum):
    BUSINESS = "business"
    BUYER = "buyer"
    CUSTOMER = "customer"
    FREELANCER = "freelancer"
    MEMBER = "member"
    RECRUITER = "recruiter"
    SELLER = "seller"

    def __str__(self) -> str:
        return str(self.value)
