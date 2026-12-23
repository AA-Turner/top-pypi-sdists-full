from enum import StrEnum


class LeadsFiltersSourcesItem(StrEnum):
    DATA_PARTNERS = "data_partners"
    DIRECTORIES = "directories"
    JOBS = "jobs"
    LAUNCHES = "launches"
    MAKERS = "makers"
    NEW_STORES = "new_stores"
    REGISTERS = "registers"
    SITE_FOOTERS = "site_footers"
    WEB_SEARCH = "web_search"

    def __str__(self) -> str:
        return str(self.value)
