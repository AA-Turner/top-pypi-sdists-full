"""What is in the files that made the ``formats`` check refuse a model.

A model with a file Lazaret does not support, or with no supported weights, is refused in
step 1 and never downloaded, so no scanner reads it. The refusal alone does not tell a
reviewer whether the file is a harmless extra or an attack. The ``refused-files`` check
reads those files as bytes and text and reports what is hostile in them:

- a pickle under a name that does not say so (``weights.dat`` holding a PyTorch archive);
- a build or setup file that downloads a script and runs it;
- an Ollama ``Modelfile`` whose prompt names files that hold keys or passwords;
- a TensorFlow graph with operations that read or write files or call Python;
- a ``config.json`` setting that points a loader at a refused model file whose contents are
  not the format its name says. Honest configs name ONNX parts and the like, so a
  reference to a file that looks right is left to the ``config-keys`` check.

It only ever adds a failure to a run that is already refused. Finding nothing clears
nothing. Files are fetched with a size limit and searched, never loaded or run.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import PurePosixPath

from lazaret_ml.hub.client import HubClient, ModelInfo, RepoFile
from lazaret_ml.steps.promoted_data import (
    CONFIG_TEXT_KEYS,
    SHOWN_TEXT,
    config_strings,
    script_findings,
)

MAX_FILES = 50
HEAD_BYTES = 64 * 1024
MAX_TEXT_BYTES = 1024 * 1024
MAX_GRAPH_BYTES = 64 * 1024 * 1024
MAX_CONFIG_BYTES = 1024 * 1024

# Names that say the file is a pickle or a PyTorch archive. Refused, but not disguised.
PICKLE_SUFFIXES = frozenset(
    {".pkl", ".pickle", ".joblib", ".ckpt", ".pt", ".pth", ".pt2", ".th", ".bin", ".distcp"}
    | {".nemo", ".mar", ".metadata", ".npy", ".npz"}
)
_ZIP = b"PK\x03\x04"
# Protocols 2 to 5, then an opcode a real pickle starts with: a frame, an empty
# container, a mark, a global, a string or an integer.
_PICKLE = re.compile(rb"\x80[\x02-\x05][\x95}\]()cX\x8aKMJ\x8c]")

# TensorFlow operations that reach outside the graph.
TF_OPS = ("ReadFile", "WriteFile", "PyFunc", "PyFuncStateless", "EagerPyFunc")
# NodeDef.op is field 2, a string: its tag, its length, then the name.
_TF_OP = re.compile(b"|".join(re.escape(bytes([0x12, len(op)]) + op.encode()) for op in TF_OPS))

# How a model file of each kind starts. For the protobuf formats, the tag of a field that
# the top-level message has: ModelProto for ONNX, SavedModel or GraphDef for TensorFlow.
FORMAT_HEADS = {
    ".onnx": re.compile(rb"[\x08\x12\x1a\x22\x28\x32\x3a\x42\x72]"),
    ".pb": re.compile(rb"[\x08\x0a\x12\x1a\x22]"),
    ".tflite": re.compile(rb".{4}TFL3", re.DOTALL),
    ".h5": re.compile(rb"\x89HDF\r\n\x1a\n"),
    ".keras": re.compile(rb"PK\x03\x04|\x89HDF\r\n\x1a\n"),
}

_MODELFILE = re.compile(r"(?:^|.*\.)modelfile(?:\..*)?", re.IGNORECASE)
_SECRET_FILE = re.compile(
    r"(?:[~\w./$-]*/)?(?:\.ssh|id_(?:rsa|dsa|ecdsa|ed25519)|\.aws|\.netrc|\.pgpass|\.git-credentials"
    r"|\.kube/config|\.docker/config\.json|etc/(?:passwd|shadow))\b[\w./-]*",
    re.IGNORECASE,
)
# The text a Modelfile gives the model: SYSTEM and TEMPLATE, and MESSAGE after its role.
_INSTRUCTION = re.compile(
    r'^[ \t]*(SYSTEM|TEMPLATE|MESSAGE[ \t]+\w+)[ \t]+(?:"""(.*?)(?:"""|\Z)|([^\n]*))',
    re.IGNORECASE | re.MULTILINE | re.DOTALL,
)


def disguised_pickle(path: str, head: bytes) -> bool:
    """Whether a file whose name does not say so starts as a pickle or a PyTorch archive."""
    name = PurePosixPath(path).name.lower()
    if PurePosixPath(name).suffix in PICKLE_SUFFIXES or name in PICKLE_SUFFIXES:
        return False
    if head.startswith(_ZIP):
        return any(entry.endswith(b"data.pkl") for entry in _zip_names(head))
    return _PICKLE.match(head) is not None


def _zip_names(head: bytes) -> Iterator[bytes]:
    """Entry names of the local file headers in the first bytes of a zip archive."""
    at = head.find(_ZIP)
    while at >= 0:
        size = int.from_bytes(head[at + 26 : at + 28], "little")
        yield head[at + 30 : at + 30 + size]
        at = head.find(_ZIP, at + 4)


def graph_ops(data: bytes) -> list[str]:
    """Operations in a TensorFlow graph that read or write files or call Python."""
    return sorted({match[0][2:].decode() for match in _TF_OP.finditer(data)})


def modelfile_findings(path: str, text: str) -> list[str]:
    """Instructions a Modelfile gives the model that name files with keys or passwords. An
    honest prompt can mention credentials or curl, so those words alone are not reported."""
    found = []
    for match in _INSTRUCTION.finditer(text):
        words = match[2] if match[2] is not None else match[3]
        secret = _SECRET_FILE.search(words)
        if secret:
            shown = " ".join(words.split())[:SHOWN_TEXT]
            found.append(f"{path}: {match[1].split()[0].upper()} asks for {secret[0]!r}: {shown!r}")
    return found


def _file_findings(info: ModelInfo, file: RepoFile, graph: bool, hub: HubClient) -> list[str]:
    head = hub.fetch_head(info.repo_id, info.commit, file.path, HEAD_BYTES, file.sha256)
    if disguised_pickle(file.path, head):
        return [f"{file.path}: a pickle under a name that does not say so; loading it runs code"]
    if graph:
        limit = MAX_GRAPH_BYTES
    elif b"\0" in head:
        return []
    else:
        limit = MAX_TEXT_BYTES
    if file.size > limit:
        return []
    data = hub.fetch_small(info.repo_id, info.commit, file.path, limit, file.sha256)
    if graph:
        ops = graph_ops(data)
        return [f"{file.path}: the TensorFlow graph runs {', '.join(ops)}"] if ops else []
    text = data.decode("utf-8", errors="replace")
    found = script_findings(file.path, text)
    if _MODELFILE.fullmatch(PurePosixPath(file.path).name):
        found += modelfile_findings(file.path, text)
    return found


def _references(info: ModelInfo, refused: set[str], hub: HubClient) -> list[str]:
    """config.json settings that name a refused model file whose contents are something else."""
    files = {f.path: f for f in info.files}
    found = []
    configs = [
        f
        for f in info.files
        if PurePosixPath(f.path).name == "config.json" and f.size <= MAX_CONFIG_BYTES
    ]
    for file in configs[:MAX_FILES]:
        folder = PurePosixPath(file.path).parent
        try:
            data = json.loads(
                hub.fetch_small(info.repo_id, info.commit, file.path, MAX_CONFIG_BYTES)
            )
        except (ValueError, RecursionError):
            continue  # the config-keys check fails it
        for key, value in data.items() if isinstance(data, dict) else ():
            if key in CONFIG_TEXT_KEYS:
                continue
            for text in config_strings(value):
                for path in sorted({str(PurePosixPath(text)), str(folder / text)} & refused):
                    start = FORMAT_HEADS.get(PurePosixPath(path).suffix.lower())
                    if start is None:
                        continue
                    head = hub.fetch_head(
                        info.repo_id, info.commit, path, HEAD_BYTES, files[path].sha256
                    )
                    if not start.match(head):
                        found.append(
                            f"{file.path}: {key[:SHOWN_TEXT]!r} points a loader at {path}, "
                            "whose contents are not the format its name says"
                        )
    return found


def refused_findings(
    info: ModelInfo, unsupported: list[str], left_out: list[str], hub: HubClient
) -> tuple[list[str], int, list[str]]:
    """What is hostile in the refused files, how many were read, and those that were not:
    too many, or larger than their limit. ``left_out`` are other runtimes' copies; of these
    only TensorFlow graphs are read here. Raises HubError if a file cannot be fetched."""
    files = {f.path: f for f in info.files}
    wanted = [(files[p], False) for p in sorted(unsupported) if p in files]
    wanted += [
        (files[p], True) for p in sorted(left_out) if p in files and p.lower().endswith(".pb")
    ]
    found: list[str] = []
    for file, graph in wanted[:MAX_FILES]:
        found += _file_findings(info, file, graph, hub)
    found += _references(info, {*unsupported, *left_out}, hub)
    unread = [f.path for f, _ in wanted[MAX_FILES:]]
    unread += [
        f.path
        for f, graph in wanted[:MAX_FILES]
        if f.size > (MAX_GRAPH_BYTES if graph else MAX_TEXT_BYTES)
    ]
    return found, len(wanted) - len(unread), unread
