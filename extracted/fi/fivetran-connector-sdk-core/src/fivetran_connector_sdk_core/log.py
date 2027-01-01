"""How the core says what it is doing.

The core does not decide how a message looks: it hands each one to the logger a front end installs with `set_logger`. Until
one is installed, a message is printed as it is, with its level when that is a warning or worse.
"""
from enum import IntEnum
from typing import Callable, Optional


class Level(IntEnum):
    DEBUG = 1
    FINE = 2
    INFO = 3
    WARNING = 4
    ERROR = 5
    SEVERE = 6
    CRITICAL = 7


class Icon(IntEnum):
    NONE = 1
    STEP = 2
    INFO = 3
    FAILURE = 4
    SUCCESS = 5
    LIGHTNING = 6


Logger = Callable[[str, Level, Icon, bool], None]


def _print(message: str, level: Level, icon: Icon, indent: bool) -> None:
    text = f"  {message}" if indent else message
    print(text if level < Level.WARNING else f"{level.name}: {text}")


_logger: Logger = _print
_told: set = set()  # what `warn_once` has said since the run began, or the logger was installed


def set_logger(logger: Optional[Logger]) -> None:
    """Installs `logger(message, level, icon, indent)`; `None` goes back to printing. A new logger is a new run: what it has
    not been told yet, `warn_once` says again."""
    global _logger
    _logger = logger or _print
    forget_warnings()


def forget_warnings() -> None:
    """Starts over what `warn_once` says once: a run does, so that a second run in the same process is told too."""
    _told.clear()


def log(message: str, level: Level = Level.INFO, icon: Icon = Icon.NONE, indent: bool = False) -> None:
    _logger(message, level, icon, indent)


def warn_once(key: tuple, message: str) -> None:
    """Warns the first time it is called with `key`, so that a thousand rows with the same problem say it once."""
    if key not in _told:
        _told.add(key)
        log(message, Level.WARNING)
