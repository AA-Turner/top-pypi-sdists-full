"""Which YAML and JSON files of a repo its own code reads.

A config key that happens to spell a constructor parameter says nothing about
the model unless the code reads that file (an augmentation's ``scale``). The
code reads a file it names in a string, any file of the format it loads from a
path it is given at run time (``yaml.safe_load(open(args.config))``), and the
files a library writes for the model itself. Read with ``ast``, never run.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import PurePosixPath

from tracebloc.convert.owncode.source_tree import SourceModule, SourceTree, dotted

YAML = (".yaml", ".yml")
JSON = (".json",)

#: Calls that load a config, by the library they come from, and its formats.
LOADERS = {
    "yaml.": YAML,
    "ruamel.": YAML,
    "omegaconf.": YAML,
    "hydra.": YAML,
    "json.": JSON,
}
LOADS = ("load", "safe_load", "full_load", "unsafe_load", "loads", "main", "compose")

#: Lightning's command line, which reads the YAML it is given.
COMMAND_LINES = ("LightningCLI",)

#: Code that keeps the model's own arguments in the folder's ``config.json``.
HUB_NAMES = frozenset(
    {
        "PyTorchModelHubMixin",
        "PreTrainedModel",
        "PretrainedConfig",
        "PreTrainedConfig",
        "from_pretrained",
        "save_pretrained",
    }
)

#: Where Lightning saves a model's hyper-parameters, and where the refusal of a
#: pickled checkpoint tells the peer to put them.
SAVED_ARGUMENTS = ("hparams.yaml", "hparams.yml")


class ConfigReads:
    """Answers whether the code in ``tree`` reads a config file."""

    def __init__(self, tree: SourceTree):
        self._named: set[tuple[str, ...]] = set()
        self._given: set[str] = set()
        self._hub = False
        for module in tree.modules.values():
            for node in ast.walk(module.tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if node.value.endswith((*YAML, *JSON)):
                        self._named.add(_parts(node.value))
                elif isinstance(node, (ast.Name, ast.Attribute)):
                    name = node.id if isinstance(node, ast.Name) else node.attr
                    self._hub = self._hub or name in HUB_NAMES
            for scope in _scopes(module.tree.body):
                self._given.update(_loaded_from_a_given_path(tree, module, scope))

    def reads(self, relative: str) -> bool:
        path = PurePosixPath(relative)
        if path.name in SAVED_ARGUMENTS or path.suffix in self._given:
            return True
        if relative == "config.json" and self._hub:
            return True
        return any(
            named[-len(path.parts) :] == path.parts or path.parts[-len(named) :] == named
            for named in self._named
            if named
        )


def _parts(text: str) -> tuple[str, ...]:
    """The path ``text`` names, less the leading steps that only locate it."""
    parts = PurePosixPath(text.replace("\\", "/")).parts
    return tuple(p for p in parts if p not in (".", "..", "/"))


def _scopes(body: list[ast.stmt]) -> Iterator[ast.stmt]:
    """Each top-level statement, a class read as its own statements."""
    for stmt in body:
        if isinstance(stmt, ast.ClassDef):
            yield from _scopes(stmt.body)
        else:
            yield stmt


def _loaded_from_a_given_path(
    tree: SourceTree, module: SourceModule, scope: ast.stmt
) -> set[str]:
    """The formats ``scope`` loads without naming a file of that format itself."""
    formats: set[str] = set()
    for node in ast.walk(scope):
        if not isinstance(node, ast.Call):
            continue
        name = tree.qualify(module, node.func) or ".".join(dotted(node.func) or [])
        last = name.rpartition(".")[2]
        if last in COMMAND_LINES:
            formats.update(YAML)
        elif last in LOADS:
            for library, suffixes in LOADERS.items():
                if name.startswith(library):
                    formats.update(suffixes)
    named = {
        PurePosixPath(n.value).suffix
        for n in ast.walk(scope)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }
    for family in (YAML, JSON):
        if named.intersection(family):
            formats.difference_update(family)
    return formats
