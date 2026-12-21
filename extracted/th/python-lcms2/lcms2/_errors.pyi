from typing import TypeAlias
from ._lcms2 import LCMSError

__all__ = [
    "CMSError",
    "ICCParseError",
    "ICCWriteError",
    "ICCWriteWarning",
    "UnknownNameError",
    "UnknownProfileError",
]

CMSError: TypeAlias = LCMSError

class ICCParseError(CMSError): ...
class ICCWriteError(CMSError): ...
class ICCWriteWarning(UserWarning): ...

class UnknownNameError(KeyError, ValueError):
    def __str__(self) -> str: ...

class UnknownProfileError(UnknownNameError, FileNotFoundError): ...
