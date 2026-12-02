"""The peer's own model code: the converter's last step, after every family.

It is not a family and is not discovered: the converter's gate asks
:func:`own_code_family` for it once every family has declined. It takes the
same two steps a family does. ``recognise`` reads the peer's files without
running them (or captures a live object): it returns ``None`` when the input
holds no ``torch.nn.Module`` at all, and refuses with one message a model it
cannot convert. ``build`` writes the package for the use case's task.
:func:`build_original` builds the peer's own model for the check to compare
against.

The inputs it takes, in the order they are told apart:

* a live ``torch.nn.Module`` (``upload_model(model)``);
* a Hugging Face folder whose ``config.json`` has an ``auto_map``: the model
  ships its own code, which is vendored rather than trusted at runtime;
* a folder, a ``.zip`` or a ``.py`` holding the peer's model class, with or
  without a checkpoint beside it.
"""

from __future__ import annotations

import importlib
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

from tracebloc.convert.interfaces import (
    OWN_CODE_FAMILY,
    ComparedOutput,
    ConversionInput,
    GeneratedPackage,
    Proof,
    Recognition,
    UseCaseTask,
)


class OwnCode:
    """What runs when no family recognises the input."""

    name = OWN_CODE_FAMILY

    def recognise(self, source: ConversionInput) -> Recognition | None:
        from tracebloc.convert.owncode import layer0, live, remote, repo

        if source.live_object is not None:
            return live.recognise(source)
        if layer0.owned_by_layer0(Path(source.path)):  # type: ignore[arg-type]
            return None
        path = repo.unpack(Path(source.path))  # type: ignore[arg-type]
        if path.is_dir() and repo.is_remote_code(path):
            return remote.recognise(source, path)
        return repo.recognise(source, path)

    def build(
        self, recognition: Recognition, task: UseCaseTask, workdir: Path
    ) -> GeneratedPackage:
        from tracebloc.convert.owncode import assemble, remote

        if recognition.state.get("remote"):
            return remote.build(recognition, task, workdir)
        return assemble.build(recognition, task, workdir)


#: The one own-code converter.
OWN_CODE = OwnCode()


def own_code_family() -> OwnCode:
    """The own-code converter, as the gate's hook loads it."""
    return OWN_CODE


def recognise(source: ConversionInput) -> Recognition | None:
    """:meth:`OwnCode.recognise` on :data:`OWN_CODE`."""
    return OWN_CODE.recognise(source)


def build(
    recognition: Recognition, task: UseCaseTask, workdir: Path
) -> GeneratedPackage:
    """:meth:`OwnCode.build` on :data:`OWN_CODE`."""
    return OWN_CODE.build(recognition, task, workdir)


def _under(module: Any, root: Path) -> bool:
    file = getattr(module, "__file__", None)
    if not file:
        return False
    return Path(file).resolve().is_relative_to(root.resolve())


@contextmanager
def peer_imports(root: Path, tops: frozenset[str]) -> Generator[None, None, None]:
    """Import the peer's modules from ``root`` and forget them afterwards.

    Modules already loaded under the peer's top-level names are set aside, so
    ``models`` means this peer's ``models``; every module loaded from ``root``
    is dropped on the way out, so the next conversion imports its own.
    """
    shadowed = {
        name: sys.modules.pop(name)
        for name in list(sys.modules)
        if name.split(".")[0] in tops
    }
    before = set(sys.modules)
    sys.path.insert(0, str(root))
    try:
        yield
    finally:
        sys.path.remove(str(root))
        for name in set(sys.modules) - before:
            if _under(sys.modules[name], root):
                del sys.modules[name]
        for name in [n for n in shadowed if n not in sys.modules]:
            sys.modules[name] = shadowed[name]


def build_original(recognition: Recognition, package: GeneratedPackage) -> Any:
    """The peer's own model, built as they have it, for the exact comparison.

    The live object itself; or their class imported from their files with the
    constructor values found and their weights strictly loaded; or a remote-code
    model through ``trust_remote_code``. ``None`` for a shape-only proof, whose
    original cannot be built here. This runs the peer's code, as the check
    must; recognition and build never do.
    """
    state = recognition.state
    if "live_object" in state:
        return state["live_object"]
    if package.proof is Proof.SHAPE_ONLY:
        return None
    root = str(state["tree"].root)
    if state.get("remote"):
        import transformers

        entry = package.values["entry_point"].value
        auto = "AutoModel"
        if package.compared_output is ComparedOutput.MODEL:
            auto = next(
                k for k, (_, name) in state["auto_map"].items() if name == entry
            )
        loader = getattr(transformers, auto)  # a lazy module: not in its vars yet
        return loader.from_pretrained(
            root, trust_remote_code=True, local_files_only=True
        )
    arguments = {name: value.value for name, value in state["arguments"].items()}
    with peer_imports(Path(root), state["tree"].local_tops):
        module = importlib.import_module(state["module"])
        model = vars(module)[state["class_name"]](**arguments)
        if state.get("weights"):
            model.load_state_dict(state["weights"], strict=True)
    return model.eval()


__all__ = [
    "OWN_CODE",
    "OwnCode",
    "build",
    "build_original",
    "own_code_family",
    "recognise",
]
