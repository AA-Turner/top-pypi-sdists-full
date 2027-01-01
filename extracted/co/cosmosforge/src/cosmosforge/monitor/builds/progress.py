"""Extract structured progress without returning build commands or log text."""

import re

_SIZE = r"([0-9]{1,12}(?:\.[0-9]{1,8})?)\s*([kKMGT]?i?B)"
_PAIR = _SIZE + r"\s*/\s*" + _SIZE
_VERTEX = re.compile(r"^#(\d+)\s+(.*)")
_STEP = re.compile(r"^\[([^\]]+)\]\s+(FROM|RUN|COPY|ADD|WORKDIR|ENV|ARG|USER|LABEL|SHELL|ENTRYPOINT|CMD)\b")
_LAYER = re.compile(r"^(sha256:[0-9a-f]{12,64})\s+" + _PAIR + r"\s+[\d.]+s")
_PULL = re.compile(r"^([0-9a-f]{12,64}):\s+(Downloading|Extracting|Download complete|Pull complete|Waiting|Pulling fs layer|Already exists)\b(.*)")
_RATE = re.compile(_SIZE + r"/s\b")
_PACKAGE = re.compile(r"\b(?:Downloading|Collecting)\s+([\w.-]{1,120})(?=\s|\(|$)", re.ASCII)
_TIMED = re.compile(r"^[0-9]+(?:\.[0-9]+)?\s+(.*)")
_BLOB = re.compile(r"^Copying blob (sha256:[0-9a-f]{12,64})\b")


def size(value, unit):
    power = "BKMGT".index(unit[0].upper())
    return round(float(value) * (1024 if "i" in unit else 1000) ** power)


def pair(match, start=1):
    a, b, c, d = match.groups()[start - 1:start + 3]
    return size(a, b), size(c, d)


def parse(lines, phase):
    steps, counters, totals = {}, {}, {}
    last = action = package = None
    for line in lines:
        line = line.strip()
        if phase == "Pulling image":
            if match := _PULL.match(line):
                layer, action, detail = match.groups()
                if action == "Downloading" and (amount := re.search(_PAIR, detail)):
                    counters[layer], totals[layer] = pair(amount)
                elif action in {"Download complete", "Extracting", "Pull complete"} and layer in totals:
                    counters[layer] = totals[layer]
                last = layer
            elif match := _BLOB.match(line):
                last, action = match[1].removeprefix("sha256:"), "Copying blob"
            continue
        if phase != "Building image" or not (entry := _VERTEX.match(line)):
            continue
        vertex, msg = entry.groups()
        if match := _STEP.match(msg):
            stage, instruction = match.groups()
            step = re.search(r"(?:^|\s)(\d+/\d+)$", stage)
            steps[vertex] = ("Step " + step[1] + " · " if step else "") + instruction
            last, action, package = vertex, None, None
        elif match := _LAYER.match(msg):
            layer = vertex + ":" + match[1]
            counters[layer], totals[layer] = pair(match, 2)
            last, action, package = vertex, "Downloading layers", None
        elif msg.startswith(("DONE", "CACHED", "ERROR", "CANCELED", "extracting ")):
            if msg.startswith(("DONE", "CACHED")):
                for layer in totals:
                    if layer.startswith(vertex + ":"):
                        counters[layer] = totals[layer]
            last, action, package = vertex, (
                "Extracting layers" if msg.startswith("extracting ") else msg.split()[0].title()
            ), None
        elif vertex in steps and (timed := _TIMED.match(msg)):
            if last != vertex:
                package = None
            last, action = vertex, None
            if match := _PACKAGE.search(timed[1]):
                package = match[1] if match[1] not in {"http", "https"} else None
    step = steps.get(last)
    if phase == "Pulling image" and last:
        step = "Layer " + last[:12]
    return {"step": step, "action": action, "package": package}, counters, totals


def package_peak(lines):
    """Only consider timed BuildKit output from the new part of the log."""
    peak = None
    for line in lines:
        if "B/s" not in line:
            continue
        vertex = _VERTEX.match(line.strip())
        if vertex and (timed := _TIMED.match(vertex[2])) and (match := _RATE.search(timed[1])):
            peak = max(peak or 0, size(*match.groups()))
    return peak
