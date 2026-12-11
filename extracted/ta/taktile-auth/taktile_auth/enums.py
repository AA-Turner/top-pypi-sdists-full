import typing as t
from enum import Enum


class ExtendedEnum(str, Enum):
    @classmethod
    def set(cls) -> t.Set[str]:
        return {c.value for c in cls}

    @classmethod
    def list(cls) -> t.List[str]:
        return [c.value for c in cls]


class Action(ExtendedEnum):
    read = "r"
    write = "w"
    delete = "d"
    execute = "execute"
    deploy = "deploy"
    credentials = "credentials"


class Wildcard(ExtendedEnum):
    allowed = "wildcard"
    partial = "partial_wildcard"
    not_allowed = "specified"
