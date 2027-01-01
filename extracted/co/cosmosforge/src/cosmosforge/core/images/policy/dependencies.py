"""Identify deterministic Python dependency failures from failed build output."""

import re

from .recovery import transient


class BuildDependencyError(RuntimeError):
    """Building the same task environment again cannot resolve this error."""


class BuildDependencyConflict(BuildDependencyError):
    """A dependency resolver conflict."""


_NAME = r"[A-Za-z0-9_.-]+"
_PIN = rf"{_NAME}==[A-Za-z0-9_.!+-]+"
_CAUSES = (
    (re.compile(rf"ModuleNotFoundError: No module named '({_NAME})'$"),
     "Missing Python module '{0}'. Install its providing package before this step."),
    (re.compile(rf"PackageNotFoundError: No package metadata was found for ({_NAME})$"),
     "Missing Python package metadata for '{0}'. Install the distribution in this Python environment."),
    (re.compile(rf"Package '({_NAME})' requires a different Python: ([0-9.]+) not in '([0-9.,<>=!~* ]+)'$"),
     "{0} requires Python {2}, but the image runs Python {1}. Use a compatible package or base image."),
)
_PINS = re.compile(rf"Cannot install ({_PIN}(?:(?:, | and |, and ){_PIN})+) because these package versions have conflicting dependencies\.$")
_URLS = re.compile(rf"Requirements contain conflicting URLs for package .({_NAME}).:")
_STEP = re.compile(r"^(#\d+)\s+(\d+(?:\.\d+)?\s+)?(.*)$")
_RUN_STEP = re.compile(r"^\[(?:[A-Za-z0-9_.-]+ )?(\d+/\d+)\]\s+RUN\b")
_LOCATION = re.compile(r"(?m)^(Dockerfile(?:[.-][\w.-]+)?):(\d+)\s*$")


class DockerfileLimitError(BuildDependencyError):
    """Mirror rewriting may have lengthened a valid line."""


def dependency_error(output, log):
    if transient(output.encode()):
        return None
    if match := re.search(
            r"^ERROR: failed to build: failed to solve: dockerfile line greater than max allowed size of (\d+)\s*\Z",
            output, re.M):
        return DockerfileLimitError(
            f"Dockerfile line exceeds {match[1]} bytes. Split the long instruction. Build log: {log}")
    failed_step = None
    location = _LOCATION.findall(output)
    where = f"{location[-1][0]}:{location[-1][1]}" if location else ""
    steps = {}
    candidates = []
    for line in output.splitlines():
        step = None
        if match := _STEP.match(line.strip()):
            step, _, line = match.groups()
            if run := _RUN_STEP.match(line):
                steps[step] = run[1]
            if line.startswith("ERROR: process "):
                failed_step = step
        line = line.removeprefix("ERROR: ").strip()
        if match := _PINS.fullmatch(line):
            candidates.append((step, BuildDependencyConflict,
                               f"Incompatible package pins ({match[1]}). Choose compatible versions."))
        elif match := _URLS.search(line):
            candidates.append((step, BuildDependencyConflict,
                               f"Conflicting dependency URLs for {match[1]}. Use a single compatible source."))
        else:
            for pattern, message in _CAUSES:
                if match := pattern.search(line):
                    candidates.append((step, BuildDependencyError, message.format(*match.groups())))
                    break
    for step, error_type, message in reversed(candidates):
        if failed_step and step != failed_step:
            continue
        context = where or (f"Dockerfile RUN step {steps[step]}" if step in steps else "Dockerfile build")
        return error_type(f"{message} {context}. Build log: {log}")
    return None


def reported_dependency_error(message):
    """Recognize typed errors after Harbor serializes the exception."""
    return bool(re.search(r"\b(?:BuildDependency(?:Error|Conflict)|DockerfileLimitError): ", str(message)))
