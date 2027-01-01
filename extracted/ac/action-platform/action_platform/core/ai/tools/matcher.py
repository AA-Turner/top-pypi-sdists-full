"""The search of a pattern over files, run in its own interpreter so that a slow pattern can be stopped: it reads one request from stdin and writes the matches to stdout."""

import json
import re
import sys


def content(path, max_bytes):
    try:
        with open(path, "rb") as file:
            data = file.read(max_bytes + 1)
    except OSError:
        return None

    if len(data) > max_bytes or b"\0" in data[:8000]:
        return None

    return data.decode("utf-8", errors="replace")


def matches(request):
    expression = re.compile(request["pattern"])
    hits = []

    for label, path, text in request["files"]:
        if text is None:
            text = content(path, request["max_bytes"])

        if text is None:
            continue

        for number, line in enumerate(text.splitlines(), 1):
            if expression.search(line):
                hits.append([label, number, line[:300]])

                if len(hits) >= request["limit"]:
                    return hits

    return hits


if __name__ == "__main__":
    json.dump(matches(json.load(sys.stdin)), sys.stdout)
