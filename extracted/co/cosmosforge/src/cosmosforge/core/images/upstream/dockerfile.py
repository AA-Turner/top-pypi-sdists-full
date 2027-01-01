"""Select literal base images while preserving the original build context."""

import os
import re
import shutil
from pathlib import Path

from cosmosforge.core.environment.mirror_task import _mirror_image, _mirror_values, _replace_pypi_index
from cosmosforge.core.images.policy.recovery import package_transport
from . import acr
from .instructions import instructions

_FROM = re.compile(r"^(?P<prefix>\s*FROM\s+(?:(--platform=\S+)\s+)?)"
                   r"(?P<image>\S+)(?P<suffix>.*)$", re.I)


def prepare(original, mirrored, destination, output, remaining):
    return prepare_file(Path(original) / "Dockerfile", Path(mirrored) / "Dockerfile",
                        destination, output, remaining)


def prepare_file(original, mirrored, destination, output, remaining, *, pin=None):
    if not original.is_file() or not mirrored.is_file():
        return None
    replacements = {}
    fetched = {}
    registry = _mirror_values()[0]
    for _, _, match in _sources(original):
        if match:
            image = match["image"]
            if image not in fetched:
                local = acr.fetch(image, output, remaining(), preparation_budget=True)
                fetched[image] = pin(local) if local and pin else local
            replacements[image] = fetched[image]
            replacements[_mirror_image(image, registry)] = fetched[image]

    rewritten = []
    changed = False
    for header, body, match in _sources(mirrored):
        if match and (local := replacements.get(match["image"])):
            header = match["prefix"] + local + match["suffix"] + "\n"
            changed = True
        rewritten.append(header + body)
    if not changed:
        return None
    destination.write_text("".join(rewritten))
    ignore = mirrored.with_name(mirrored.name + ".dockerignore")
    if ignore.is_file():
        shutil.copyfile(ignore, destination.with_name(destination.name + ".dockerignore"))
    return destination


def _sources(path):
    """Only literal external bases for the target platform can be replaced."""
    stages = set()
    for header, instruction, body in instructions(path.read_text()):
        match = _FROM.match(instruction)
        if match:
            _, platform, image, suffix = match.groups()
            if image.lower() in stages or platform not in (None, "--platform=linux/amd64", "--platform=$TARGETPLATFORM"):
                match = None
            if alias := re.search(r"\s+AS\s+(\S+)", suffix, re.I):
                stages.add(alias[1].lower())
        yield header, body, match


def _tail(log):
    with log.open("rb") as stream:
        stream.seek(max(0, log.stat().st_size - 65536))
        return stream.read()


def failed_run(log):
    return log.is_file() and bool(re.search(rb'(?m)^#\d+ ERROR: process .* did not complete successfully', _tail(log)))


def alternate_pypi(context, log, directory, *, dockerfile=None):
    default = _mirror_values()[1]
    alternate = os.environ.get("COSMOSFORGE_PYPI_FALLBACK_MIRROR",
                               "https://mirrors.aliyun.com/pypi/simple")
    dockerfile = dockerfile or Path(context) / "Dockerfile"
    if not alternate or alternate == default or not log.is_file() or not dockerfile.is_file():
        return None
    tail = _tail(log)
    if not (package_transport(tail) or re.search(rb"from versions: none|Retrying.*(?:Connection|timed out)", tail, re.I)):
        return None
    source = dockerfile.read_text()
    rewritten = "".join(
        (_replace_pypi_index(header, default, alternate)
         if re.match(r"^\s*(ARG|ENV|RUN)\s", instruction, re.I) else header) + body
        for header, instruction, body in instructions(source)
    )
    if source == rewritten:
        return None
    target = Path(directory) / "Dockerfile"
    target.write_text(rewritten)
    ignore = dockerfile.with_name("Dockerfile.dockerignore")
    if ignore.is_file():
        shutil.copyfile(ignore, target.with_name(ignore.name))
    return target
