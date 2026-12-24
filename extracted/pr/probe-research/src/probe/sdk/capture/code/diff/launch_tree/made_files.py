"""What a tool wrote into the repository, not a person: environments, installed packages, a run's results, generated code.
Every such file is on disk again after an install, a build or a run (round 3 of the review of #7643)."""

from __future__ import annotations

import os
import re
from collections.abc import Callable

from ...code import SKIP_GENERATED_DIRS

#: A file at the root of an environment, whatever the folder is called: venv, uv and virtualenv; conda.
_ENVIRONMENT_MARKS = ("pyvenv.cfg", "conda-meta")
_ENVIRONMENT_FOLDERS = frozenset({".venv", "venv", "virtualenv"})
#: Where an environment keeps what was installed, and its interpreter: beside a stray mark there is neither.
_INSTALLED_IN_ENVIRONMENT = re.compile(r"(?:bin|Scripts|Lib|lib(?:64)?/python[^/]*)/")
_INTERPRETERS = ("bin/python", "Scripts/python.exe", "python.exe")
_PACKAGE_FOLDERS = frozenset({"site-packages", "dist-packages", "node_modules"})
#: The model code Hugging Face downloads and imports.
_MODEL_CODE_FOLDERS = frozenset({"transformers_modules", "datasets_modules"})
#: Where Hugging Face and torch keep what they download, in the cache a variable names.
_DOWNLOAD_FOLDER = "hub"
#: Each names a package or model cache, which may be put inside the repository, or be a folder of the person's.
_CACHE_VARIABLES = (
    "HF_HOME", "HF_HUB_CACHE", "HF_MODULES_CACHE", "HUGGINGFACE_HUB_CACHE", "TRANSFORMERS_CACHE", "HF_DATASETS_CACHE", "TORCH_HOME",
    "UV_CACHE_DIR", "PIP_CACHE_DIR", "XDG_CACHE_HOME",
)  # fmt: skip
#: Where trainers and trackers write, copies of the code included. Plain words too, so one that holds a tracked file is
#: the person's.
_RESULT_FOLDERS = frozenset({"wandb", "mlruns", "outputs", "multirun", "lightning_logs", "runs"})
#: What `pip install .` copies the code to before it builds the package.
_BUILD_FOLDER = re.compile(r"(?:.*/)?build/(?:lib|lib\.[^/]+|bdist\.[^/]+)")
#: `env` is also what people call their RL environment: it counts by its mark alone.
_OTHER_FOLDERS = (SKIP_GENERATED_DIRS - {"env"}) | _PACKAGE_FOLDERS | _MODEL_CODE_FOLDERS

_HEAD_BYTES = 2_048
_HEAD_LINES = 15
_SUBJECT = r"\W*(?:this |the )?(?:file |module |code )?(?:is |was )?(?:auto(?:matically)?[- ]?)?generated\b"
#: The first comment of a tool's own file: setuptools-scm, hatch-vcs, protoc and grpc, or `@generated`.
_KNOWN_TOOL = re.compile(
    rf"{_SUBJECT} by (?:setuptools[-_]scm|vcs[-_]versioning|hatch(?:ling|-vcs)|(?:the )?(?:protocol buffer compiler|protoc|grpc))"
    r"|\W*@generated\b",
    re.IGNORECASE,
)
_ANY_TOOL = re.compile(_SUBJECT, re.IGNORECASE)
_DO_NOT_EDIT = "DO NOT EDIT"
#: Code a person or a model wrote: no build brings it back, whatever its first line says.
_NO_TOOL = re.compile(r"\b(?:hand|claude|chatgpt|gpt|codex|copilot|cursor|gemini|llm|ai|agent)\b", re.IGNORECASE)


class MadeFolders:
    """``find_tracked_folders`` gives the folders that hold a tracked file: such a folder is the person's, whatever marks
    or names it. It is asked only when one could matter."""

    def __init__(self, root: str, find_tracked_folders: Callable[[], set[str]]) -> None:
        self._root = root
        self._find_tracked_folders = find_tracked_folders
        self._caches = _list_cache_folders(root)
        self._tops: dict[str, str | None] = {"": None}

    def find_top(self, path: str) -> str | None:
        """The folder above ``path`` a tool made, of any kind, or None: a new file in it is not counted or saved."""
        folder = path.rpartition("/")[0]
        if folder not in self._tops:
            self._tops[folder] = self.find_top(folder) or (folder if self._is_made(folder) else None)
        return self._tops[folder]

    def is_installed(self, path: str) -> bool:
        """Whether an installer put this file there: into an environment, or among the packages."""
        folders = path.split("/")[:-1]
        if not _PACKAGE_FOLDERS.isdisjoint(folders):
            return True
        places = ("/".join(folders[:depth]) for depth in range(1, len(folders) + 1))
        return any(
            self._is_environment(place)
            and (_INSTALLED_IN_ENVIRONMENT.match(path, len(place) + 1) is not None or self._has_any(place, _INTERPRETERS))
            for place in places
        )

    def is_downloaded(self, path: str) -> bool:
        """Whether a library fetched this file: a model's own code, or what a model cache holds."""
        folders = path.split("/")[:-1]
        if not _MODEL_CODE_FOLDERS.isdisjoint(folders):
            return True
        return any(path.startswith(f"{cache}/{_DOWNLOAD_FOLDER}/") and not self._is_theirs(cache) for cache in self._caches)

    def _is_made(self, folder: str) -> bool:
        name = folder.rpartition("/")[2]
        if name in _OTHER_FOLDERS:
            return True
        is_one = name in _RESULT_FOLDERS or folder in self._caches or _BUILD_FOLDER.fullmatch(folder) or self._has_any(folder, _ENVIRONMENT_MARKS)
        return bool(is_one) and not self._is_theirs(folder)

    def _is_environment(self, folder: str) -> bool:
        return folder.rpartition("/")[2] in _ENVIRONMENT_FOLDERS or (
            self._has_any(folder, _ENVIRONMENT_MARKS) and not self._is_theirs(folder)
        )

    def _has_any(self, folder: str, names: tuple[str, ...]) -> bool:
        return any(os.path.lexists(os.path.join(self._root, folder, name)) for name in names)

    def _is_theirs(self, folder: str) -> bool:
        return folder in self._find_tracked_folders()


def is_environment(folder: str) -> bool:
    """Whether an installer made this folder, by its mark: `env` and `venv` are also what people call their own code."""
    return any(os.path.lexists(os.path.join(folder, name)) for name in _ENVIRONMENT_MARKS)


def is_generated_file(full: str) -> bool:
    """Whether the file's first comment is one a known tool writes. "Generated" alone is a word people use too."""
    try:
        with open(full, "rb") as fh:
            head = fh.read(_HEAD_BYTES).decode("utf-8", "replace")
    except OSError:
        return False
    lines = [line.strip() for line in head.splitlines()[:_HEAD_LINES]]
    comments = [line for line in lines if line.startswith(("#", "//", "/*", "*", '"""', "'''", "--"))]
    if any(_KNOWN_TOOL.match(line) for line in comments):
        return True
    says_so = any(_ANY_TOOL.match(line) and _NO_TOOL.search(line) is None for line in comments)
    return says_so and any(_DO_NOT_EDIT in line for line in comments)


def _list_cache_folders(root: str) -> frozenset[str]:
    found = set()
    real_root = os.path.realpath(root)
    for name in _CACHE_VARIABLES:
        value = os.environ.get(name)
        if value:
            path = os.path.relpath(os.path.realpath(os.path.expanduser(value)), real_root).replace(os.sep, "/")
            if path != "." and path.split("/", 1)[0] != "..":
                found.add(path)
    return frozenset(found)
