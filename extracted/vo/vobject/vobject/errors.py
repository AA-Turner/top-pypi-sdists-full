class VObjectError(Exception):
    """Base class for vobject exceptions."""

    def __init__(self, msg: str, line_number: int = None):
        """Initialize the exception.

        @param msg: Textual description of issue
        @param line_numner: index of line in file/stream where error occurred"""
        self.msg = msg
        if line_number is not None:
            self.lineNumber = line_number

    def __str__(self):
        if hasattr(self, "lineNumber"):
            return f"At line {self.lineNumber}: {self.msg}"
        else:
            return repr(self.msg)


class ParseError(VObjectError):
    """Error parsing serialized vobject."""

    def __init__(self, msg, line_number=None, *, inputs=None):
        super().__init__(msg, line_number)
        self.inputs = inputs


class ValidateError(VObjectError):
    """Parsed object failed validation."""

    pass


class NativeError(VObjectError):
    """???"""

    pass


class AmbiguousTimeError(VObjectError):
    """pytz error for ambiguous times during transition daylight->standard"""

    pass


class NonExistentTimeError(VObjectError):
    """pytz error for non-existent times during transition standard->daylight"""

    pass
