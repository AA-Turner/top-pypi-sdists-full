"""Extract bounded, structured progress from Harbor Docker build logs."""

import re

from cosmosforge.core.images.upstream.instructions import instructions

_VERTEX = re.compile(r"^#(\d+)\s+(.*)")
_STEP = re.compile(r"^\[(?!internal\]|auth\])([^\]]+)\]\s+(FROM|RUN|COPY|ADD|WORKDIR|ENV|ARG|USER|LABEL|SHELL|ENTRYPOINT|CMD)\s+(.+)")
_TIMED = re.compile(r"^(\d+(?:\.\d+)?)\s+(.*)")
_TRANSFER = re.compile(r"^(sha256:[a-f0-9]+)\s+([\d.]+)([kKMG]?i?B)\s*/\s*([\d.]+)([kKMG]?i?B)\s+(\d+(?:\.\d+)?)s")
_RATE = re.compile(r"(?<![\w.])([\d.]+)\s*([kKMG]?i?B)/s\b")
_TERMINAL = re.compile(r"^(DONE|CACHED|ERROR|CANCELED)\b")


def tail(path, limit=65536):
    with path.open("rb") as stream:
        offset = max(0, stream.seek(0, 2) - limit)
        stream.seek(offset)
        if offset:
            stream.readline()
        return stream.read(limit).decode(errors="replace").splitlines()


def _bytes(value, unit):
    power = {"B": 0, "K": 1, "M": 2, "G": 3}.get(unit[0].upper(), 0)
    return float(value) * (1024 if "i" in unit else 1000) ** power


def _line(dockerfile, operation, arguments):
    if dockerfile is None or dockerfile.is_symlink():
        return None
    try:
        with dockerfile.open(encoding="utf-8", errors="replace") as stream:
            source = stream.read(262145)
    except OSError:
        return None
    if len(source) > 262144:
        return None
    number = 1
    matches = []
    if operation == "FROM":
        arguments = arguments.split("@sha256:", 1)[0]
        arguments = arguments.removeprefix("docker.io/").removeprefix("library/")
    for header, instruction, body in instructions(source):
        parts = instruction.split(None, 1)
        if len(parts) == 2 and parts[0].upper() == operation:
            candidate = parts[1]
            if operation == "FROM":
                candidate = candidate.split()[0].split("@sha256:", 1)[0]
                candidate = candidate.removeprefix("docker.io/").removeprefix("library/")
            if candidate.split() == arguments.split():
                matches.append(number)
        number += len((header + body).splitlines())
    return matches[0] if len(matches) == 1 else None


def read_build(log, dockerfile=None):
    steps = {}
    samples = {}
    speeds = {}
    last = None
    for line in tail(log):
        match = _VERTEX.match(line.strip())
        if not match:
            continue
        vertex, message = match.groups()
        if step := _STEP.match(message):
            steps[vertex] = step.groups()
        elif _TERMINAL.match(message):
            speeds.pop(vertex, None)
            steps.pop(vertex, None)
            if last == vertex:
                last = None
            continue
        elif transfer := _TRANSFER.match(message):
            layer, size, unit, total, total_unit, seconds = transfer.groups()
            current = _bytes(size, unit)
            seconds = float(seconds)
            previous = samples.get((vertex, layer))
            speeds.pop(vertex, None)
            if previous and seconds > previous[1] and current > previous[0]:
                speeds[vertex] = ((current - previous[0]) / (seconds - previous[1]), current,
                                  _bytes(total, total_unit))
            samples[vertex, layer] = current, seconds
        elif timed := _TIMED.match(message):
            # Package managers can report their own download rates.
            speeds.pop(vertex, None)
            if rate := _RATE.search(timed[2]):
                speeds[vertex] = (_bytes(*rate.groups()), None, None)
        if vertex in steps:
            last = vertex
    if last is None and steps:
        last = next(reversed(steps))
    if last is None:
        return {}
    step, operation, arguments = steps[last]
    progress = {"docker_step": step, "instruction": operation}
    if number := _line(dockerfile, operation, arguments):
        progress.update(dockerfile="Dockerfile", dockerfile_line=number)
    if speed := speeds.get(last):
        progress["download_bytes_per_second"] = round(speed[0])
        if speed[1] is not None:
            progress.update(downloaded_bytes=round(speed[1]), total_bytes=round(speed[2]))
    return progress
