from enum import StrEnum


class SocialVideoTemplate(StrEnum):
    AUTO = "auto"
    BEFORE_AFTER = "before_after"
    LISTICLE = "listicle"
    NEWS = "news"
    PROMO = "promo"
    QUOTE = "quote"
    TESTIMONIAL = "testimonial"

    def __str__(self) -> str:
        return str(self.value)
