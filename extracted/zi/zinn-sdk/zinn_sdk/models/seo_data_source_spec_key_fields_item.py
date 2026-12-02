from enum import StrEnum


class SeoDataSourceSpecKeyFieldsItem(StrEnum):
    ACCESS_ID = "access_id"
    ACCESS_SECRET = "access_secret"
    API_KEY = "api_key"

    def __str__(self) -> str:
        return str(self.value)
