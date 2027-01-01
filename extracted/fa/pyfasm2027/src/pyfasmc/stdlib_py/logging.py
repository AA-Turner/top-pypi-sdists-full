"""Pure-FASM compiled `logging` subset (levels, LogRecord, Formatter, Handler, Logger)."""

from __future__ import annotations

NOTSET: int = 0
DEBUG: int = 10
INFO: int = 20
WARNING: int = 30
WARN: int = 30
ERROR: int = 40
CRITICAL: int = 50
FATAL: int = 50


def _level_name(level: int) -> str:
    if level >= CRITICAL:
        return "CRITICAL"
    if level >= ERROR:
        return "ERROR"
    if level >= WARNING:
        return "WARNING"
    if level >= INFO:
        return "INFO"
    if level >= DEBUG:
        return "DEBUG"
    return "NOTSET"


class LogRecord:
    name: str
    levelno: int
    levelname: str
    msg: str

    def __init__(self, name: str, level: int, msg: str) -> None:
        self.name = name
        self.levelno = level
        self.levelname = _level_name(level)
        self.msg = msg

    def getMessage(self) -> str:
        return self.msg


class Formatter:
    fmt: str

    def __init__(self, fmt: str = "%(message)s") -> None:
        self.fmt = fmt

    def format(self, record: LogRecord) -> str:
        out: str = self.fmt.replace("%(message)s", record.getMessage())
        out = out.replace("%(levelname)s", record.levelname)
        out = out.replace("%(name)s", record.name)
        return out


class Handler:
    level: int
    formatter: Formatter | None

    def __init__(self, level: int = NOTSET) -> None:
        self.level = level
        self.formatter = None

    def setLevel(self, level: int) -> None:
        self.level = level

    def setFormatter(self, fmt: Formatter) -> None:
        self.formatter = fmt

    def format(self, record: LogRecord) -> str:
        f: Formatter | None = self.formatter
        if f is not None:
            return f.format(record)
        return record.getMessage()

    def emit(self, record: LogRecord) -> None:
        _r: LogRecord = record
        return


class Logger:
    name: str
    level: int
    handlers: list[Handler]

    def __init__(self, name: str = "root", level: int = WARNING) -> None:
        self.name = name
        self.level = level
        self.handlers = []

    def setLevel(self, level: int) -> None:
        self.level = level

    def addHandler(self, hdlr: Handler) -> None:
        self.handlers.append(hdlr)

    def _dispatch(self, level: int, msg: str) -> None:
        if level < self.level:
            return
        rec: LogRecord = LogRecord(self.name, level, msg)
        for h in self.handlers:
            if level >= h.level:
                h.emit(rec)

    def debug(self, msg: str) -> None:
        self._dispatch(DEBUG, msg)

    def info(self, msg: str) -> None:
        self._dispatch(INFO, msg)

    def warning(self, msg: str) -> None:
        self._dispatch(WARNING, msg)

    def error(self, msg: str) -> None:
        self._dispatch(ERROR, msg)

    def critical(self, msg: str) -> None:
        self._dispatch(CRITICAL, msg)


_LOGGERS: dict[str, Logger] = {}


def getLogger(name: str = "root") -> Logger:
    if name in _LOGGERS:
        return _LOGGERS[name]
    lg: Logger = Logger(name, WARNING)
    _LOGGERS[name] = lg
    return lg
