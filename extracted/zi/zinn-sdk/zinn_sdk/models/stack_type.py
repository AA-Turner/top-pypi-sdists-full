from enum import StrEnum


class StackType(StrEnum):
    DOTNET = "dotnet"
    HEADLESS_CMS = "headless_cms"
    NEXTCLOUD = "nextcloud"
    NODE = "node"
    ONE_CLICK = "one_click"
    OWNCLOUD = "owncloud"
    PHP = "php"
    PHP_APP = "php_app"
    PYTHON = "python"
    RUBY = "ruby"
    STATIC = "static"
    WOOCOMMERCE = "woocommerce"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
