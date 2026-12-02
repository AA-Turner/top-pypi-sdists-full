from enum import StrEnum


class SeoProductCode(StrEnum):
    AMAZON = "amazon"
    BRIEF = "brief"
    DOMAIN_OVERVIEW = "domain_overview"
    GEO_GRID = "geo_grid"
    QUESTIONS = "questions"
    REVIEWS = "reviews"
    SENTIMENT = "sentiment"
    SHOPPING = "shopping"
    SNAPSHOT = "snapshot"
    TECHNOLOGY = "technology"
    TRAFFIC = "traffic"
    TRENDS = "trends"
    VISIBILITY = "visibility"
    YOUTUBE = "youtube"

    def __str__(self) -> str:
        return str(self.value)
