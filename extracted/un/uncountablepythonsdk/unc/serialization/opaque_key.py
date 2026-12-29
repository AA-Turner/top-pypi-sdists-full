from typing import Self


# Blocks a string key value from being interpreted for case conversion
class OpaqueKey(str):  # ruff: ignore[subclass-builtin]
    __slots__ = ()

    def __new__(cls, key: str) -> Self:
        return str.__new__(cls, key)
