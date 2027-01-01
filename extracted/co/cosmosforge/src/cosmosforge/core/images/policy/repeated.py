"""Compare only the current domestic and overseas BuildKit invocations."""

import re
from urllib.parse import urlsplit

from cosmosforge.core.environment.mirror_task import _mirror_values

from .dependencies import BuildDependencyError, _PIN, _STEP

_EXIT = re.compile(r'^(#\d+) ERROR: process "(.+)" did not complete successfully: exit code: 1$', re.M)
_UNCERTAIN = re.compile(
    r"retrying|timed? out|timeout(?:error)?\b|connection (?:reset|refused|broken)|"
    r"temporary failure|network is unreachable|could not fetch|certificate verify failed|"
    r"unauthorized|forbidden|too many requests|(?:HTTP\S* |status code: ?)(?:40[13]|429|5\d\d)|"
    r"--(?:no-index|find-links|extra-index-url)|looking in links:|from versions: none",
    re.I,
)
_VERSIONS = re.compile(
    rf"ERROR: Could not find a version that satisfies the requirement ({_PIN}) "
    r"\(from versions: ([\w.!+-]+(?:, [\w.!+-]+)*)\)"
)
_FILE = re.compile(r"(?:\w+sum): ([\w./+-]+): No such file or directory")
_FAILED = re.compile(r"(/[\w./+-]+): FAILED")
_DOWNLOAD = re.compile(r"\b(?:curl|wget|git|pip3?|apt-get|npm)\b|https?://")


class RouteFailure(RuntimeError):
    """One route failed. This remains retryable until independently confirmed."""

    def __init__(self, log, command, reason, index=None):
        super().__init__(f"Environment preparation failed (exit 1); see {log}")
        self.command = command
        self.reason = reason
        self.log = log
        self.index = index

    def confirmed(self, previous):
        if self.index and (self.index != "pypi.org" or getattr(previous, "index", None) in (None, self.index)):
            return None
        if isinstance(previous, RouteFailure) and (
                previous.command, previous.reason) == (self.command, self.reason):
            return BuildDependencyError(
                f"{self.reason} Both domestic and overseas builds failed at the same RUN. "
                f"Build logs: {previous.log}, {self.log}")


def route_failure(output, log):
    exits = _EXIT.findall(output)
    if len(exits) != 1 or _UNCERTAIN.search(output):
        return None
    step, command = exits[0]
    lines = [m[3] for line in output.splitlines()
             if (m := _STEP.match(line)) and m[1] == step and m[2]]
    for line in reversed(lines):
        if match := _VERSIONS.fullmatch(line):
            pin, versions = match.groups()
            indexes = [value.removeprefix("Looking in indexes: ") for value in lines
                       if value.startswith("Looking in indexes: ")]
            if len(indexes) > 1 or re.search(r"--index-url| -i |PIP_INDEX_URL", command):
                continue
            source = indexes[0].rstrip("/") if indexes else "https://pypi.org/simple"
            if source not in ("https://pypi.org/simple", _mirror_values()[1].rstrip("/")):
                continue
            if (pin in command and pin.split("==")[1] not in versions.split(", ")
                    and f"ERROR: No matching distribution found for {pin}" in lines):
                return RouteFailure(log, command, f"No matching distribution for {pin}. Check the pinned version.",
                                    urlsplit(source).hostname)
        if _DOWNLOAD.search(command):
            continue
        if match := _FILE.fullmatch(line):
            return RouteFailure(log, command, f"Missing build input {match[1]}. Check COPY paths and step order.")
        if (match := _FAILED.fullmatch(line)) and match[1] in command and "sum -c" in command:
            return RouteFailure(log, command, f"Build input validation failed for {match[1]}. Check the supplied file.")
    return None
