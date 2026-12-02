from enum import StrEnum


class AdsSiteLanguageSourcesItem(StrEnum):
    HREFLANG = "hreflang"
    HTML_LANG = "html_lang"
    LOCALE_URL = "locale_url"

    def __str__(self) -> str:
        return str(self.value)
