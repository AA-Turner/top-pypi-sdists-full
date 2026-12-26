"""Which of the peer's classes is the model, read from their source alone.

Candidates are the ``nn.Module`` subclasses in the tree. The model is the one
no other candidate uses, held by their Lightning module or built by their
``train.py``, whose attribute names cover the checkpoint's keys. A choice the
source and the checkpoint do not settle stops conversion; nothing is tried.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.owncode.checkpoint import choose_prefix
from tracebloc.convert.owncode.source_tree import (
    SourceModule,
    SourceTree,
    dotted,
)

#: Bases that make a class a model, by dotted-name prefix.
MODULE_BASE_PREFIXES = ("torch.nn.",)

#: Lightning's module class, which wraps a model and is never shipped.
LIGHTNING_SUFFIX = "LightningModule"
#: Bases that add no attribute a class could be sized by.
PLAIN_BASES = {"torch.nn.Module", "torch.nn.modules.module.Module"}

#: Calls that make the model class at train time from a registry config.
REGISTRY_CALLS = ("build_detector", "build_model", "build_backbone", "build_segmentor")


@dataclass(frozen=True)
class ModelClass:
    module: SourceModule
    node: ast.ClassDef

    @property
    def name(self) -> str:
        return self.node.name

    @property
    def qualified(self) -> str:
        return f"{self.module.name}.{self.node.name}"


def _is_module_base(name: str | None) -> bool:
    if not name:
        return False
    if name.startswith("transformers.") and name.endswith("PreTrainedModel"):
        return True
    return name.startswith(MODULE_BASE_PREFIXES) and not name.endswith(LIGHTNING_SUFFIX)


def _local_class(tree: SourceTree, qualified: str | None) -> str | None:
    """The local class a base or call names, as ``module.Class``."""
    if not qualified or not tree.is_local(qualified):
        return None
    owner, _, name = qualified.rpartition(".")
    found = tree.definition(owner, name)
    if found and isinstance(found[1], ast.ClassDef):
        return f"{found[0].name}.{found[1].name}"
    return None


class ClassIndex:
    """The tree's model classes and Lightning modules."""

    def __init__(self, tree: SourceTree):
        self.tree = tree
        self.classes: dict[str, ModelClass] = {
            f"{m.name}.{n.name}": ModelClass(m, n)
            for m in tree.modules.values()
            for n in m.tree.body
            if isinstance(n, ast.ClassDef)
        }
        self.models: set[str] = set()
        self.lightning: set[str] = set()
        changed = True
        while changed:
            changed = False
            for key, cls in self.classes.items():
                if key in self.models or key in self.lightning:
                    continue
                bases = [tree.qualify(cls.module, b) for b in cls.node.bases]
                bases += [
                    f"{star}.{b.id}"
                    for b in cls.node.bases
                    if isinstance(b, ast.Name) and tree.qualify(cls.module, b) is None
                    for star in tree.library_stars(cls.module)
                ]
                local = [_local_class(tree, b) for b in bases]
                if any(b and b.endswith(LIGHTNING_SUFFIX) for b in bases) or any(
                    b in self.lightning for b in local
                ):
                    self.lightning.add(key)
                    changed = True
                elif any(_is_module_base(b) for b in bases) or any(
                    b in self.models for b in local
                ):
                    self.models.add(key)
                    changed = True

    def local_bases(self, key: str) -> list[str]:
        cls = self.classes[key]
        found = [
            _local_class(self.tree, self.tree.qualify(cls.module, b))
            for b in cls.node.bases
        ]
        return [b for b in found if b]

    def local_base_names(self, key: str) -> set[str]:
        """The last name each local base of ``key`` goes by in its module (an
        alias included); a base the tree cannot read is left out."""
        cls = self.classes[key]
        return {
            name[-1]
            for b in cls.node.bases
            if (name := dotted(b)) and _local_class(self.tree, self.tree.qualify(cls.module, b))
        }

    def foreign_bases(self, key: str) -> bool:
        """Whether ``key`` has a base the tree cannot read: not a class of the tree,
        and not plain ``nn.Module``, ``object`` or a ``LightningModule``. Such a base
        can read or write any attribute, so nothing the class stores is proven."""
        cls = self.classes[key]
        if cls.node.keywords:
            return True
        for base in cls.node.bases:
            qualified = self.tree.qualify(cls.module, base)
            if _local_class(self.tree, qualified):
                continue
            # ``qualify`` leaves the builtin ``object`` unresolved: read the name.
            plain = qualified is None and dotted(base) == ["object"]
            if plain or qualified in PLAIN_BASES or (qualified or "").endswith(LIGHTNING_SUFFIX):
                continue
            return True
        return False

    def uses(self, key: str) -> set[str]:
        """The model classes ``key``'s body names, its bases left out."""
        cls = self.classes[key]
        used: set[str] = set()
        for stmt in cls.node.body:
            for node in ast.walk(stmt):
                if isinstance(node, (ast.Name, ast.Attribute)):
                    target = _local_class(
                        self.tree, self.tree.qualify(cls.module, node)
                    )
                    if target in self.models and target != key:
                        used.add(target)
        return used

    def attributes(self, key: str) -> frozenset[str] | None:
        """The attribute names ``key`` assigns on ``self``; ``None`` if unknowable."""
        cls = self.classes[key]
        names: set[str] = set()
        for base in cls.node.bases:
            qualified = self.tree.qualify(cls.module, base)
            local = _local_class(self.tree, qualified)
            if local in self.models:
                inherited = self.attributes(local)
                if inherited is None:
                    return None
                names |= inherited
            elif qualified not in ("torch.nn.Module", "torch.nn.modules.module.Module"):
                return None
        for node in ast.walk(cls.node):
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
                if isinstance(node.value, ast.Name) and node.value.id == "self":
                    names.add(node.attr)
            elif isinstance(node, ast.Call):
                parts = dotted(node.func)
                if (
                    parts
                    and parts[0] == "self"
                    and parts[-1]
                    in ("register_buffer", "register_parameter", "add_module")
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                ):
                    names.add(str(node.args[0].value))
        return frozenset(names)

    def method(self, key: str, name: str) -> ast.FunctionDef | None:
        """``name`` as ``key`` or its nearest local base defines it."""
        for stmt in self.classes[key].node.body:
            if isinstance(stmt, ast.FunctionDef) and stmt.name == name:
                return stmt
        for base in self.local_bases(key):
            found = self.method(base, name)
            if found is not None:
                return found
        return None

    def held(self) -> dict[str, str]:
        """Model classes a Lightning module holds, to the attribute holding them."""
        held: dict[str, str] = {}
        for key in sorted(self.lightning):
            cls = self.classes[key]
            for node in ast.walk(cls.node):
                targets: list[ast.expr]
                if isinstance(node, ast.AnnAssign):
                    targets = [node.target]
                elif isinstance(node, ast.Assign) and len(node.targets) == 1:
                    targets = node.targets
                else:
                    continue
                if isinstance(node.value, ast.Call):
                    target = dotted(targets[0])
                    built = _local_class(
                        self.tree, self.tree.qualify(cls.module, node.value.func)
                    )
                    if target and len(target) == 2 and target[0] == "self":
                        if built in self.models:
                            held[built] = target[1]
        return held

    def built_by_train(self) -> set[str]:
        """Model classes a ``train.py`` instantiates."""
        built: set[str] = set()
        for module in self.tree.modules.values():
            if module.relative.rsplit("/", 1)[-1] != "train.py":
                continue
            for node in ast.walk(module.tree):
                if isinstance(node, ast.Call):
                    found = _local_class(
                        self.tree, self.tree.qualify(module, node.func)
                    )
                    if found in self.models:
                        built.add(found)
        return built

    def registry_builder(self) -> str | None:
        for module in self.tree.modules.values():
            for node in ast.walk(module.tree):
                if not isinstance(node, ast.Call):
                    continue
                parts = dotted(node.func)
                if parts and parts[-1] in REGISTRY_CALLS:
                    return f"{module.relative}:{node.lineno} `{'.'.join(parts)}`"
        return None


@dataclass(frozen=True)
class Choice:
    model: ModelClass
    prefix: str
    covered: bool
    reason: str


def choose(index: ClassIndex, keys: list[str] | None, label: str) -> Choice:
    """The model class, and the key prefix its checkpoint carries."""
    if not index.models:
        builder = index.registry_builder()
        if builder:
            raise ConversionRefusedError(
                RefusalCause.REGISTRY_BUILDER,
                f"{builder} builds the model from a registry config, so its class "
                "exists only once the registry has run, which is not supported",
            )
        raise ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{label} defines no torch.nn.Module subclass: upload the Python files "
            "that define the model",
        )
    used = set[str]().union(*(index.uses(k) for k in index.models))
    roots = sorted(k for k in index.models if k not in used)
    held = index.held()
    pool = sorted(k for k in held if k in index.models) or roots
    reason = "held by the Lightning module" if held else "used by no other class"
    if keys is not None:
        fits = {}
        for key in pool:
            prefix, _, covered = choose_prefix(
                keys, index.attributes(key), held.get(key)
            )
            fits[key] = (prefix, covered)
        proven = [k for k in pool if fits[k][1]]
        if proven:
            pool, reason = proven, "its attributes cover the checkpoint's weights"
    if len(pool) > 1:
        trained = [k for k in pool if k in index.built_by_train()]
        if trained:
            pool, reason = trained, "train.py builds it"
    if len(pool) != 1:
        names = ", ".join(index.classes[k].name for k in pool)
        raise ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{label} defines several models ({names}) and neither the checkpoint "
            "nor train.py says which one is yours: upload the files of that one",
        )
    key = pool[0]
    prefix, covered = ("", False)
    if keys is not None:
        prefix, _, covered = choose_prefix(keys, index.attributes(key), held.get(key))
    return Choice(index.classes[key], prefix, covered, reason)
