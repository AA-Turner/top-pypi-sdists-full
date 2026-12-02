from enum import StrEnum


class SiteApmTraceCostKind(StrEnum):
    DATABASE_QUERY = "database_query"
    OTHER = "other"
    PHP_EXTENSION = "php_extension"
    PHP_FUNCTION = "php_function"
    WORDPRESS_PLUGIN = "wordpress_plugin"

    def __str__(self) -> str:
        return str(self.value)
