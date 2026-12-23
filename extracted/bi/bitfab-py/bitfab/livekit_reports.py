from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, TextIO

from bitfab.livekit_cloud import import_every, print_import
from bitfab.livekit_import import CallInputs, read_report

CLOUD_STORAGE_SCHEME = "gs://"
REPORT_SUFFIX = ".json"
WILDCARDS = ("*", "?", "[")
PARALLEL_READS = 8


def _gcloud_storage(*arguments: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["gcloud", "storage", *arguments],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as error:
        raise ValueError(
            f"Reading {arguments[-1]} needs the gcloud CLI. Install it, or "
            "download the report and pass its path."
        ) from error


def _cloud_storage_text(url: str) -> str:
    finished = _gcloud_storage("cat", url)
    if finished.returncode != 0:
        raise ValueError(f"gcloud storage cat {url} failed: {finished.stderr.strip()}")
    return finished.stdout


def read_report_source(source: str, stdin: TextIO = sys.stdin) -> Any:
    if source == "-":
        text = stdin.read()
    elif source.startswith(CLOUD_STORAGE_SCHEME):
        text = _cloud_storage_text(source)
    else:
        text = Path(source).read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except ValueError as error:
        raise ValueError(f"The report at {source} is not JSON: {error}") from error


def _cloud_storage_reports(url: str) -> list[str] | None:
    if url.endswith(REPORT_SUFFIX) and not any(sign in url for sign in WILDCARDS):
        return None
    listed_exactly = any(sign in url for sign in WILDCARDS)
    pattern = url if listed_exactly else f"{url.rstrip('/')}/**"
    finished = _gcloud_storage("ls", pattern)
    if finished.returncode != 0:
        if not listed_exactly and not url.endswith("/"):
            return None
        raise ValueError(
            f"gcloud storage ls {pattern} failed: {finished.stderr.strip()}"
        )
    return sorted(
        line.strip()
        for line in finished.stdout.splitlines()
        if line.strip().endswith(REPORT_SUFFIX)
    )


def report_sources(source: str) -> list[str] | None:
    if source == "-":
        return None
    if source.startswith(CLOUD_STORAGE_SCHEME):
        return _cloud_storage_reports(source)
    folder = Path(source)
    if not folder.is_dir():
        return None
    return sorted(
        str(path) for path in folder.rglob(f"*{REPORT_SUFFIX}") if path.is_file()
    )


def _source_name(source: str) -> str:
    if source.startswith(CLOUD_STORAGE_SCHEME):
        return source
    return str(Path(source).resolve())


def import_reports(
    integration: Any, sources: Sequence[str], *, stderr: TextIO, **options: Any
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    source_of_room: dict[str, str] = {}

    with ThreadPoolExecutor(max_workers=PARALLEL_READS) as pool:
        reads = {source: pool.submit(read_report_source, source) for source in sources}

        def import_one(source: str) -> dict[str, Any]:
            report = reads.pop(source).result()
            room = read_report(report).room_sid
            if room is not None:
                first = source_of_room.setdefault(room, source)
                if first != source:
                    raise ValueError(
                        f"It has the same room ID ({room}) as {first}, so it would "
                        "replace that call's trace. Import it on its own with "
                        "--external-id."
                    )
            imported = integration._import_call(
                report, unnamed_external_id=_source_name(source), **options
            )
            print_import(integration, imported, source, stderr)
            return {"report": source, **imported}

        return import_every(sources, import_one, "report", stderr)


def load_call_inputs(target: str) -> CallInputs:
    module_name, separator, name = target.partition(":")
    if not separator or not module_name or not name:
        raise ValueError(
            "--inputs takes module:function, such as scripts.call_inputs:build "
            f"(got {target!r})."
        )
    here = os.getcwd()
    if here not in sys.path:
        sys.path.insert(0, here)
    function: Any = importlib.import_module(module_name)
    for part in name.split("."):
        function = getattr(function, part, None)
    if not callable(function):
        raise ValueError(f"--inputs {target}: {module_name} has no function {name}.")
    return _naming_its_failures(function, target)


def _naming_its_failures(function: Callable[[Any], Any], target: str) -> CallInputs:
    def inputs(report: Any) -> Mapping[str, Any] | None:
        try:
            return function(report)
        except Exception as error:
            raise ValueError(
                f"{target} raised {type(error).__name__}: {error}"
            ) from error

    return inputs
