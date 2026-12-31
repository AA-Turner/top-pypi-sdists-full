"""Loading a user's model file, the HF-download and torch cache patches applied
before it, temp-file cleanup and source encoding for upload."""

import base64
import importlib
import importlib.util
import inspect
import logging
import os
import shutil
import sys
from functools import wraps
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import ModuleType
from typing import Any

from tracebloc.utils.entry_point import missing_entry_point_message
from tracebloc.utils.errors import format_exception
from tracebloc.utils.staging import remove_staging_dir

logger = logging.getLogger(__name__)

#: torch's ``CacheArtifactFactory``: an internal class, found by name at run time.
ArtifactFactory = Any
#: The user's model, built by their model file's ``MyModel()``.
UserModel = Any


def _bound_hf_download_timeouts(default_seconds: str = "60") -> None:
    """Put a ceiling on Hugging Face Hub network reads so a *stalled* download
    fails fast instead of hanging the upload forever.

    Models that pull pretrained weights in ``MyModel()`` (e.g.
    ``AutoModel.from_pretrained(...)``) can block indefinitely if the socket
    stalls — there is no overall deadline on the call, so ``upload_model``
    appears to freeze with no error. These two env vars bound the per-request
    read and metadata (ETag) timeouts that ``huggingface_hub`` honours.

    This is a *read* timeout, not a total one: a slow-but-progressing download
    keeps running (each chunk just has to arrive within the window), so large
    models on slow connections are unaffected — only a genuinely stuck socket
    is interrupted. ``setdefault`` means an explicit user/CI value always wins.

    Scope: covers ``huggingface_hub`` downloads (transformers / timm / peft).
    It does NOT bound ``torch.hub`` weight downloads or arbitrary ``requests``
    calls a model file might make — those remain the model author's
    responsibility.
    """
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", default_seconds)
    os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", default_seconds)


def _patch_torch_mega_cache_registry() -> None:
    """Make torch's mega-cache artifact registry tolerate duplicate keys (#198).

    On ``torch>=2.11`` the ``transformers`` eager import chain
    (``modeling_utils -> integrations.finegrained_fp8 ->
    quantizers.quantizer_torchao -> torch._dynamo``) registers a
    ``CacheArtifact`` whose ``type() == "precompile"`` a second time. Torch's
    ``CacheArtifactFactory.register`` asserts the type key is *not* already
    present, so the second registration raises::

        Artifact of type=precompile already registered in mega-cache artifact factory

    That import-time crash surfaces (via ``load_model`` executing an MLM model
    file, or the SDK's own ``transformers`` import) as a ``model_func_checks``
    rejection and blocks *every* NLP model upload. It is an upstream torch
    regression we cannot fix from here, but we can neutralise its only visible
    effect: we wrap ``register`` so a duplicate type key becomes idempotent
    (first registration wins) instead of asserting.

    Best-effort and version-tolerant by design: if torch is absent (e.g. a
    non-PyTorch install) or its internals have moved, this is a no-op —
    logged at DEBUG so a future torch relocation is diagnosable rather than
    silent. It is also idempotent — the wrapper is installed at most once.

    Current torch re-exports one ``CacheArtifactFactory`` object under both
    ``torch.compiler._cache`` and ``torch._dynamo.package``, so a single wrap
    already covers the factory transformers/torch register into. We still scan
    both paths and wrap every *distinct* factory object, so the guard keeps
    holding if a future torch splits them into separate classes.
    """
    factories: list[ArtifactFactory] = []
    for module_name in ("torch.compiler._cache", "torch._dynamo.package"):
        try:
            module = importlib.import_module(module_name)
        except ImportError:  # torch missing, or submodule renamed — skip.
            continue
        factory = getattr(module, "CacheArtifactFactory", None)
        if (
            factory is not None
            and hasattr(factory, "register")
            and not any(factory is seen for seen in factories)
        ):
            factories.append(factory)
    if not factories:
        # Torch absent or its internals moved: nothing to guard. Log the
        # degrade so a future relocation of CacheArtifactFactory is
        # diagnosable — this guard is all that keeps the import crash from
        # blocking every NLP upload, so it must not fail silently.
        logger.debug(
            "torch mega-cache guard: CacheArtifactFactory not found "
            "under torch.compiler._cache or torch._dynamo.package; skipping "
            "(torch absent or its internals moved)."
        )
        return
    for factory in factories:
        _wrap_cache_artifact_register(factory)


def _wrap_cache_artifact_register(factory: ArtifactFactory) -> None:
    """Install the idempotent duplicate-key guard on one factory (#198).

    Extracted so each factory gets its own ``original_register`` closure —
    binding it in the caller's loop would capture the last iteration's value.
    """
    # Idempotent: only wrap once, even across repeated uploads.
    if getattr(factory.register, "_tracebloc_dedup", False):
        return
    original_register: Any = factory.register

    @wraps(original_register)
    def register(artifact_cls: Any) -> Any:
        try:
            registry: Any = factory._artifact_types
            key: Any = artifact_cls.type()
        except (AttributeError, TypeError, RuntimeError):
            # Unexpected internal shape — defer to torch's own behaviour.
            return original_register(artifact_cls)
        if key in registry:
            # Duplicate registration: keep torch's originally-registered class
            # (first write wins) and no-op, instead of swapping in the second
            # deserializer. Neutralises torch's assert without changing which
            # class the factory hands back.
            logger.debug(
                "torch mega-cache guard: duplicate registration for "
                "type=%r ignored; keeping the first-registered artifact class.",
                key,
            )
            return registry[key]
        return original_register(artifact_cls)

    register._tracebloc_dedup = True  # pyright: ignore[reportAttributeAccessIssue] - a marker on the wrapper
    try:
        factory.register = staticmethod(register)
    except Exception:
        # Read-only attribute (e.g. a metaclass forbidding reassignment) or
        # similar — leave torch untouched. Log the degrade so it is
        # diagnosable rather than a silent, unprotected upload path.
        logger.debug(
            "torch mega-cache guard: could not reassign "
            "CacheArtifactFactory.register; leaving torch untouched.",
            exc_info=True,
        )


#: The staging folders whose modules may still be in ``sys.modules``: the last
#: load's. They are dropped when the next load starts, not when their own ends,
#: because the smoke training pickles the model, which looks its class up there.
_staged_folders: set[str] = set()


def _is_staged(module: ModuleType) -> bool:
    # ``vars``, not ``getattr``: some libraries' modules raise on a name they lack.
    file = getattr(module, "__dict__", {}).get("__file__")
    return isinstance(file, str) and any(
        os.path.abspath(file).startswith(folder + os.sep) for folder in _staged_folders
    )


def _forget_staged_modules() -> None:
    """Drop every module an earlier load took from its staging folder, so the next
    model file and its helpers are read from disk, not answered by the last ones."""
    staged = [name for name, module in list(sys.modules.items()) if _is_staged(module)]
    for name in staged:
        del sys.modules[name]
    # A folder without ``__init__.py`` has no file to go by: it goes with its last module.
    for name in staged:
        while name := name.rpartition(".")[0]:
            package = sys.modules.get(name)
            if package is None or getattr(package, "__file__", None):
                continue
            if not any(other.startswith(f"{name}.") for other in sys.modules):
                del sys.modules[name]
    _staged_folders.clear()


def _load_fresh(name: str, path: str, folder: str) -> ModuleType:
    """The model file at ``path`` as a new module ``name``: nothing an earlier load
    defined, imported or compiled from a staging folder is reused."""
    _forget_staged_modules()
    _staged_folders.add(os.path.abspath(folder))
    # Python keeps compiled code for a source of the same size and second.
    for compiled in list(Path(folder).rglob("__pycache__")):
        shutil.rmtree(compiled, ignore_errors=True)
    importlib.invalidate_caches()
    spec = importlib.util.spec_from_file_location(
        name, path, loader=SourceFileLoader(name, path)
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create import spec for {path}.")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return sys.modules[name]


def load_model(
    filename: str = "", update_progress_bar: bool = False, **kwargs: Any
) -> UserModel:
    tmp_model_file_path: str = kwargs["tmp_model_file_path"]
    tmp_dir_path: str = kwargs["tmp_dir_path"]
    progress_bar: Any = None
    if update_progress_bar:
        progress_bar = kwargs["progress_bar"]
    # Bound HF Hub network reads before executing the model file so a stalled
    # pretrained-weight download fails fast rather than hanging the upload.
    _bound_hf_download_timeouts()
    # Neutralise the torch>=2.11 mega-cache double-registration crash before the
    # model file (or the SDK) triggers the transformers import chain (#198).
    _patch_torch_mega_cache_registry()
    # Append (not insert at 0) so a user file named after an installed
    # package — e.g. catboost.py — does not shadow the real package and
    # cause a circular import when MyModel does `from catboost import …`.
    # See #136.
    sys.path.append(tmp_dir_path)
    try:
        # Named after the file for a caller that passes no name.
        loaded_model = _load_fresh(
            filename or os.path.basename(tmp_model_file_path),
            tmp_model_file_path,
            tmp_dir_path,
        )
        if not hasattr(loaded_model, "MyModel"):
            raise AttributeError(
                missing_entry_point_message(tmp_model_file_path, filename)
            )
        model = loaded_model.MyModel()
        if update_progress_bar:
            progress_bar.update(1)
        return model
    except Exception:
        _forget_staged_modules()
        raise
    finally:
        try:
            sys.path.remove(tmp_dir_path)
        except ValueError:
            pass


def remove_tmp_file(
    tmp_dir_path: str, update_progress_bar: bool = False, progress_bar: Any = None
) -> None:
    """
    remove the model's staging folder; any other folder is left alone
    """
    remove_staging_dir(tmp_dir_path)
    if update_progress_bar:
        progress_bar.update(1)


def encode_method(code: Any) -> str:
    """
    Encode a Python method/function as base64 string.
    Can accept either a function object or a file path.

    Args:
        code: Either a function object or a file path string

    Returns:
        str: Base64 encoded string of the function code

    Raises:
        ValueError: If input is not a valid Python method or file
    """
    try:
        # Check if input is a file path
        if isinstance(code, str) and os.path.isfile(code):
            with open(code, "r", encoding="utf-8-sig") as f:
                serialized_data = f.read()
        else:
            # Input is a function object
            # A str that names no file raises TypeError here: the ValueError below.
            serialized_data = inspect.getsource(code)  # pyright: ignore[reportArgumentType]

        # Encode the data as base64
        encoded_data = base64.b64encode(serialized_data.encode("utf-8")).decode("utf-8")
        return encoded_data

    except Exception as e:
        raise ValueError(f"Failed to encode method: {format_exception(e)}") from e
