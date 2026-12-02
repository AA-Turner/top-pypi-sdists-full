from enum import StrEnum


class Runtime(StrEnum):
    DOTNET = "dotnet"
    NODE = "node"
    PHP = "php"
    PYTHON = "python"
    RUBY = "ruby"
    STATIC = "static"

    def __str__(self) -> str:
        return str(self.value)
