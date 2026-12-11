from typing import TypeAlias
from ._lcms2 import LCMSError

__all__ = ["CMSError", "ICCParseError", "ICCWriteError", "ICCWriteWarning"]

CMSError: TypeAlias = LCMSError

class ICCParseError(CMSError): ...
class ICCWriteError(CMSError): ...
class ICCWriteWarning(UserWarning): ...
