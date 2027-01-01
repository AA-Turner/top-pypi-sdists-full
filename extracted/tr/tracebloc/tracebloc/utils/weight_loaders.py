"""Flexible-in pretrained-weight loaders (#315, RFC 0004 §11).

Accept the pretrained-weight formats users actually have and reduce each to the
canonical in-memory form the upload path validates and re-emits as SafeTensors.
Kept out of ``model_upload.py`` so that module stays under its size budget.
"""
import ast
import logging
import os
import pickle
import shutil
from collections.abc import Iterable, Mapping
from typing import Any, cast

from tracebloc.exceptions import ModelValidationError
from tracebloc.utils.constants import (
    LIFELINES_FRAMEWORK,
    PYTORCH_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
    SKLEARN_FRAMEWORK,
)
from tracebloc.utils.pickled_weights import load_fitted_weights
from tracebloc.utils.torch_safe_globals import allowed_names, safe_globals

# Pickle-based frameworks whose weights stay pickle (Phase 2) but may arrive as
# joblib — the recommended sklearn-family serializer. ``scope_weights_path_to_
# framework`` offers ``.joblib`` to all of these, so staging must convert all of
# them (a byte-copy of a compressed joblib blob would break the sim's pickle.load).
_PICKLE_FRAMEWORKS = (
    SKLEARN_FRAMEWORK,
    LIFELINES_FRAMEWORK,
    SCIKIT_SURVIVAL_FRAMEWORK,
)
from tracebloc.utils.safetensors_io import (
    FORMAT_SAFETENSORS,
    detect_format,
    load_torch_safetensors,
    refuse_complex,
    tied_names,
)

# The upload/ logger name: a user's logging config and caplog tests filter on it.
logger = logging.getLogger("tracebloc.upload.weight_loaders")

#: The user's ``torch.nn.Module``: typed only by its model file.
UserModel = Any
#: The upload ``Model`` whose seed is checked: the attributes read are optional.
Uploader = Any
#: A weights file's path, as the callers hold it.
WeightsPath = str | os.PathLike[str]

# Checkpoint keys that wrap the real weights in a training-checkpoint dict
# (PyTorch Lightning, HF Trainer, custom loops).
_TORCH_STATE_DICT_KEYS = ("state_dict", "model_state_dict", "model")
# Prefixes a wrapped/parallel module prepends to every parameter name; stripped
# so the state_dict keys line up with a bare ``nn.Module``.
_TORCH_KEY_PREFIXES = ("model.", "module.")


def torch_load_any(path: WeightsPath) -> Any:
    """``torch.load`` a weights file as data only (``weights_only=True``).

    Beside tensors and plain values, only the classes in the shared allowlist
    (:func:`~tracebloc.utils.torch_safe_globals.safe_globals`) are rebuilt.

    A file the safe load refuses is refused, never re-read with a full unpickle:
    unpickling runs whatever code the file names. A damaged file raises torch's
    own error.

    Raises:
        ModelValidationError: The file pickles Python objects besides tensors
            and plain values, or is a TorchScript archive.
    """
    import torch

    try:
        with torch.serialization.safe_globals(safe_globals()):
            return torch.load(path, map_location="cpu", weights_only=True)
    except pickle.UnpicklingError as error:
        unsafe = _unsafe_globals(path)
        if not unsafe:
            raise  # damaged, not refused: the caller reports a failed load
        raise _refused(path, f"pickles Python objects ({unsafe[0]})") from error
    except RuntimeError as error:
        if "TorchScript" not in str(error):
            raise
        raise _refused(path, "is a TorchScript archive") from error


def _unsafe_globals(path: WeightsPath) -> list[str]:
    """The classes in ``path`` the safe load may not rebuild; ``[]`` if unknown."""
    from torch.serialization import get_unsafe_globals_in_checkpoint

    allowed = allowed_names()
    try:
        return [g for g in get_unsafe_globals_in_checkpoint(path) if g not in allowed]
    except Exception:  # noqa: BLE001 - an unreadable file is a damaged one, not a refused one
        return []


def _refused(path: WeightsPath, why: str) -> ModelValidationError:
    return ModelValidationError(
        f"{os.path.basename(os.fspath(path))} {why}, and tracebloc loads weights "
        "only, never unpickling code. Save the weights again with "
        "torch.save(model.state_dict(), path) or as SafeTensors."
    )


def extract_torch_state_dict(
    obj: Any, reference_keys: Iterable[str] | None = None, strip_prefix: bool = True
) -> Any:
    """Reduce whatever ``torch.load`` returned to a bare parameter state_dict.

    Accepts a bare ``state_dict`` (returned as-is) or a training checkpoint that
    nests it under ``state_dict`` / ``model_state_dict`` / ``model``, then strips
    a uniform ``model.`` / ``module.`` prefix so the keys match a plain
    ``nn.Module``.

    ``reference_keys`` — the target model's ``state_dict`` keys, when known. A
    uniform prefix is stripped ONLY when the target model does not itself carry
    that prefix. This protects a valid model whose top submodule is literally
    named ``model`` (``self.model = timm.create_model(...)`` → every key is
    ``model.<...>``): its prefix is real, not a wrapper artifact, so stripping it
    would leave the keys unable to match the model — ``load_state_dict`` raises
    (a false upload rejection) or the edge silently drops the weights. Without
    ``reference_keys`` the legacy unconditional strip is kept.

    ``strip_prefix=False`` unwraps a nested checkpoint but keeps the key names
    verbatim. Staging uses this because it runs before the target model exists
    (so ``reference_keys`` is unavailable); the reference-aware strip is deferred
    to the load site (``get_model_parameters``), which has the loaded model.
    """
    if isinstance(obj, dict):
        for key in _TORCH_STATE_DICT_KEYS:
            inner: Any = cast("dict[str, Any]", obj).get(key)
            # Only unwrap when the nested value is a mapping of tensors — a bare
            # state_dict can legitimately contain a param literally named "model"
            # (a tensor), which must NOT be treated as the wrapper.
            if isinstance(inner, dict) and inner:
                obj = cast("dict[str, Any]", inner)
                break
    if isinstance(obj, dict) and obj and strip_prefix:
        state = cast("dict[str, Any]", obj)
        reference = set(reference_keys) if reference_keys is not None else None
        for prefix in _TORCH_KEY_PREFIXES:
            if not all(k.startswith(prefix) for k in state):
                continue
            # If the keys already match the target as-is, stripping would break
            # the match — the model legitimately carries this prefix (a real
            # ``self.model`` submodule). Otherwise the shared prefix is a wrapper
            # artifact (including a double ``model.model.`` over a ``self.model``
            # target) and stripping one level moves the keys toward the target.
            if reference is not None and all(k in reference for k in state):
                break
            obj = {k[len(prefix):]: v for k, v in state.items()}
            break
    return obj  # pyright: ignore[reportUnknownVariableType] - whatever torch.load returned


def load_torch_state_dict(
    path: WeightsPath, reference_keys: Iterable[str] | None = None, strip_prefix: bool = True
) -> Any:
    """Load any accepted PyTorch input into a bare, prefix-normalized state_dict.

    ``reference_keys`` / ``strip_prefix`` are forwarded to
    :func:`extract_torch_state_dict` — ``reference_keys`` keeps a prefix the
    target model legitimately carries; ``strip_prefix=False`` unwraps only.
    """
    return extract_torch_state_dict(
        torch_load_any(path),
        reference_keys=reference_keys,
        strip_prefix=strip_prefix,
    )


def stage_pretrained_weights(weights_path: str, destination_path: str, framework: str) -> None:
    """Write the user's pretrained weights to ``destination_path`` in the
    canonical artifact the local averaging simulation loads (#315).

    The sim reads the staged file with ``torch.load`` / ``pickle.load``, so every
    accepted input is reduced to a bare state_dict ``.pth`` (PyTorch) or a pickled
    object (sklearn):
      * SafeTensors input (SEC-03 Phase 1) -> converted back to the legacy form;
      * new flexible-in formats (``.bin``/``.ckpt``, ``.joblib``) -> loaded and
        re-serialized;
      * a pickled object, or a file torch cannot load -> byte-copied.
    """
    weights_ext = os.path.splitext(weights_path)[1].lower()
    with open(weights_path, "rb") as f:
        is_safetensors = detect_format(f.read(9)) == FORMAT_SAFETENSORS

    if not is_safetensors and framework == PYTORCH_FRAMEWORK:
        # Normalize ANY torch input (bare state_dict, training checkpoint nesting
        # it under state_dict/model./module., or .bin) to a bare-state_dict .pth
        # the sim torch.loads directly — a byte-copy would leave a nested
        # checkpoint that load_state_dict rejects. Fall back to a byte-copy when
        # the file isn't torch-loadable, preserving the legacy behavior for
        # already-canonical / opaque inputs.
        import torch

        try:
            # Unwrap nested checkpoints but keep key names verbatim: staging runs
            # before the model is loaded, so the reference-aware prefix strip is
            # deferred to get_model_parameters (which has the loaded model).
            torch.save(
                load_torch_state_dict(weights_path, strip_prefix=False),
                destination_path,
            )
        except ModelValidationError:
            raise  # refused as unsafe: a byte-copy would only defer the unpickle
        except Exception:  # noqa: BLE001 - a file torch cannot read at all stays a byte-copy
            shutil.copy2(weights_path, destination_path)
    elif not is_safetensors and framework in _PICKLE_FRAMEWORKS and (
        weights_ext == ".joblib"
    ):
        fitted = load_fitted_weights(weights_path)  # may be compressed; re-dump as plain pickle
        with open(destination_path, "wb") as f:
            pickle.dump(fitted, f)
    elif not is_safetensors:
        shutil.copy2(weights_path, destination_path)  # canonical legacy artifact
    elif framework == PYTORCH_FRAMEWORK:
        import torch

        torch.save(load_torch_safetensors(weights_path), destination_path)  # bf16 kept
    else:
        # SafeTensors is a tensor format; only PyTorch stages it here. Any other
        # framework reaching this point means SafeTensors input on a framework
        # that can't consume it — fail loudly rather than silently staging
        # nothing.
        raise ValueError(
            f"SafeTensors pretrained weights are not supported for framework "
            f"'{framework}'. Upload the weights in the framework's native "
            f"format, or use framework='pytorch'."
        )


# ---------------------------------------------------------------------------
# The backbone-seed contract
#
# A pretrained seed used to be required to carry EVERY key the model has, so one
# dump could only ever serve the class count it was built with. The platform
# requires ``output_classes`` to match the linked dataset, so five of eleven
# categories in the 2026-08-28 acceptance run were rejected on a
# head-shape mismatch against our OWN dev datasets — not customer ones.
#
# A seed may therefore carry the backbone alone and leave the head to fresh
# init, but ONLY where the model file says so. The rule is three lines and it is
# identical in all three gates that see a seed (model-zoo prep tooling, this
# upload check, the engine's cycle-0 load), which is why model-zoo ships
# ``tools/verify_backbone_seeds.py::check`` as the reference implementation and
# this is a port of it rather than a second opinion:
#
#   * an unexpected key  -> reject. The dump does not belong to this model.
#   * a missing key      -> reject UNLESS the model file declared it via
#                           ``SEED_EXCLUDED_PREFIXES``, or the model ties it to
#                           a key the seed carries. Anything else missing is
#                           a silent drop: a layer that keeps its random init
#                           while the log says "weights loaded".
#   * a shape mismatch   -> reject. torch raises regardless of ``strict``.
#
# BACK-COMPATIBLE BY CONSTRUCTION: a model file that declares no prefixes gets
# an empty tuple, every missing key is undeclared, and the check is exactly the
# ``strict=True`` it replaces. Only a template that opts in is relaxed, and only
# over the keys it named.
# ---------------------------------------------------------------------------

#: The module-level constant a model file uses to declare its head.
SEED_EXCLUDED_CONSTANT = "SEED_EXCLUDED_PREFIXES"


def _warn_unreadable_declaration(model_path: object, reason: str) -> None:
    """Say that ``model_path``'s prefixes fell back to "declares nothing".

    The fallback is strict, so it is safe, but silent it surfaced only as an
    unexplained "N key(s) missing from the weights file" much later (#898)."""
    logger.warning(
        "Could not read %s from %s (%s); treating the model as declaring no "
        "excluded prefixes, so every seed key must be present.",
        SEED_EXCLUDED_CONSTANT,
        model_path,
        reason,
    )


def read_seed_excluded_prefixes(model_path: WeightsPath | None) -> tuple[str, ...]:
    """The head prefixes ``model_path`` declares, or ``()`` if it declares none.

    Read with ``ast`` rather than by importing the module. The model file has
    already been executed once to build ``self.model``, and executing it again
    to read one tuple would build a second copy of a possibly multi-GB model.
    Parsing also cannot run a template as a side effect of asking it a question.

    Any failure to read returns ``()``, which means "declares nothing" and so
    keeps the strict behaviour. Failing open here would let an unreadable file
    relax the check it exists to apply.
    """
    try:
        # ``utf-8-sig``: Windows PowerShell 5.1 ``Set-Content -Encoding UTF8``
        # writes a BOM, which plain ``utf-8`` keeps as U+FEFF and ``ast.parse``
        # rejects -- the declared prefixes were then dropped without a word and
        # the upload failed later on "N key(s) missing" (#898).
        with open(model_path, encoding="utf-8-sig") as handle:  # pyright: ignore[reportArgumentType] - None raises TypeError
            tree = ast.parse(handle.read(), filename=str(model_path))
    except (OSError, SyntaxError, TypeError, ValueError) as error:
        # TypeError covers an absent path. Every failure lands on "declares
        # nothing" -> strict, so a path problem can never relax the check, and
        # it can never surface as an AttributeError dressed up as a bad
        # weights file either. It is logged, though: a file that does declare
        # prefixes but cannot be read must not lose them silently.
        if model_path:
            _warn_unreadable_declaration(
                model_path, f"{type(error).__name__}: {error}"
            )
        return ()
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            # A bare annotation (no value) binds nothing, so it declares nothing.
            continue
        for target in targets:
            if isinstance(target, ast.Name) and target.id == SEED_EXCLUDED_CONSTANT:
                try:
                    declared = ast.literal_eval(value)
                except (ValueError, TypeError, MemoryError, RecursionError):
                    # The engine's four (``core/cycle/seed_contract.py``): a
                    # well-formed literal that cannot be built, such as
                    # ``{[1]: 2}``, is a TypeError.
                    _warn_unreadable_declaration(model_path, "not a literal")
                    return ()
                if isinstance(declared, str):
                    declared = [declared]
                if not isinstance(declared, (list, tuple)):
                    _warn_unreadable_declaration(
                        model_path, "not a string, list or tuple"
                    )
                    return ()
                # DROP EMPTY PREFIXES (Bugbot). `key.startswith("")` is true for
                # EVERY name, so a stray `SEED_EXCLUDED_PREFIXES = ""` or `("",)`
                # would declare the whole model as head and skip the missing-key
                # refusal entirely — the same silent-accept hole the bare-string
                # handling above exists to close, one character further along.
                items = cast("list[Any] | tuple[Any, ...]", declared)
                return tuple(str(item) for item in items if str(item))
    return ()


def load_seed_state_dict(
    model: UserModel, state: Mapping[str, Any], prefixes: str | Iterable[str] = ()
) -> None:
    """Load a pretrained seed under the backbone-seed contract.

    Replaces a bare ``model.load_state_dict(state)`` (implicitly
    ``strict=True``). Raises ``ValueError`` with the offending keys named;
    ``check_weights`` wraps that into the user-facing ``ModelValidationError``.

    Takes the DECLARED PREFIXES, not a file path. Resolving the declaration is
    a separate job with its own failure modes (a zip upload, a deleted temp
    dir), and mixing the two put a file-path bug inside the contract itself
    (Bugbot). ``seed_excluded_prefixes_for`` owns that resolution.

    A missing key the model ties to a loaded one is not a drop: loading the one
    filled both, so a file saved without the duplicate is complete.
    """
    if isinstance(state, Mapping):  # pyright: ignore[reportUnnecessaryIsInstance] - a file may hold anything; torch names what it is not
        refuse_complex(state)
    try:
        result: Any = model.load_state_dict(state, strict=False)
    except TypeError:
        # A model file may override ``load_state_dict`` without the kwarg. Its
        # own signature wins; there is then nothing to inspect and the model's
        # own strictness is what applies.
        model.load_state_dict(state)
        return

    unexpected = list(getattr(result, "unexpected_keys", None) or ())
    if unexpected:
        raise ValueError(
            f"{len(unexpected)} unexpected key(s) in the weights file, e.g. "
            f"{unexpected[:3]} — these weights do not belong to this model."
        )

    missing = list(getattr(result, "missing_keys", None) or ())
    if not missing:
        return

    if isinstance(prefixes, str):
        # `tuple("fc.")` is `("f", "c", ".")`, which matches almost every key —
        # the same char-splat hole the reader guards on the declaration side.
        prefixes = (prefixes,)
    undeclared = [key for key in missing if not key.startswith(tuple(prefixes))]
    if undeclared:
        model_state = model.state_dict()
        tied = tied_names(model_state, model_state.keys() - set(missing))
        undeclared = [key for key in undeclared if key not in tied]
    if undeclared:
        raise ValueError(
            f"{len(undeclared)} key(s) missing from the weights file, e.g. "
            f"{undeclared[:3]} — these layers would silently keep their random "
            f"initialisation. Provide weights for them, or declare them in your "
            f"model file as {SEED_EXCLUDED_CONSTANT} if they are output-head "
            f"layers whose shape depends on the dataset's class count."
        )


def load_staged_seed(
    model: UserModel, staged_path: str, prefixes: str | Iterable[str] = ()
) -> None:
    """Load the STAGED pretrained seed under the backbone-seed contract.

    THIS GATE SEES THE SAME ARTIFACT AS ``check_weights`` AND RUNS FIRST
    (Bugbot). ``Model._stage_pretrained_weights`` ->
    ``get_model_parameters(preweights=True)`` strict-loaded the staged seed
    inside ``model_func_checks``, which happens BEFORE ``upload_model`` calls
    ``check_weights`` — so relaxing only ``check_weights`` left a real
    ``upload_model(..., weights=True)`` aborting one step earlier, on the same
    missing head keys, with the relaxation never reached.

    That is the exact "two gates, one artifact, different rules" failure this
    package and the engine had already hit once before — reintroduced by the
    change meant to reference it. Both seed loads now call the one contract,
    so there is no third rule to drift.
    """
    staged = torch_load_any(staged_path)
    state = extract_torch_state_dict(
        staged, reference_keys=model.state_dict().keys()
    )
    load_seed_state_dict(model, state, prefixes)


#: How ``Model`` name-mangles its private model-file path.
_UPLOADER_MODEL_PATH = "_Model__model_path"
#: Where the resolved declaration is memoised on the uploader.
_UPLOADER_PREFIX_CACHE = "_seed_excluded_prefixes_cache"


def _declaration_source(uploader: Uploader) -> str | None:
    """The Python file whose ``SEED_EXCLUDED_PREFIXES`` governs this seed.

    NOT ``model_path``: ``get_paths`` accepts a ``.zip`` as well as a ``.py``,
    and for a zip upload ``model_path`` IS the archive. Parsing an archive as
    UTF-8 source fails, the reader returns "declares nothing", and every
    backbone-only seed is refused for zip uploads — including the categories
    this contract exists to unblock (Bugbot). Fail-closed, so not unsafe, but
    the feature simply would not work for those users.

    ``tmp_model_file_path`` is the extracted (or copied) ``.py`` that was
    actually executed to build ``self.model``, which is the file whose
    declaration is the relevant one whether the upload was a ``.py`` or a zip.
    ``model_path`` remains the fallback, and only when it really is a ``.py``.
    """
    tmp = getattr(uploader, "tmp_model_file_path", None)
    if tmp and str(tmp).endswith(".py") and os.path.isfile(str(tmp)):
        return tmp
    path = getattr(uploader, _UPLOADER_MODEL_PATH, None)
    if path and str(path).endswith(".py") and os.path.isfile(str(path)):
        return path
    return None


def seed_excluded_prefixes_for(uploader: Uploader) -> tuple[str, ...]:
    """The uploader's declared head prefixes, resolved ONCE and memoised.

    RESOLVED ONCE BECAUSE THE SOURCE FILE OUTLIVES NEITHER GATE. The two seed
    loads run either side of a deletion:

        copy_weights_if_enabled()          # stages the user's seed
        model_func_checks()                #   -> _stage_pretrained_weights: GATE 1
        load_model(...)
        remove_tmp_file(tmp_dir_path=...)  # <-- the extracted .py is DELETED here
        upload_model()                     #   -> check_weights: GATE 2

    So reading the declaration at each gate independently would give gate 2
    nothing to read on a zip upload, and the two gates would disagree about one
    artifact — the failure this whole contract exists to stop. Gate 1 runs while
    the file is alive and caches; gate 2 reads the cache.

    An unresolvable declaration is ``()`` — "declares nothing" — which
    ``load_seed_state_dict`` treats as the strict load. That is the fail-closed
    direction and the behaviour that predates this contract.
    """
    cached = getattr(uploader, _UPLOADER_PREFIX_CACHE, None)
    if cached is not None:
        return cached
    prefixes = read_seed_excluded_prefixes(_declaration_source(uploader))
    try:
        setattr(uploader, _UPLOADER_PREFIX_CACHE, prefixes)
    except AttributeError:
        # A slotted or read-only object cannot memoise; re-resolving is correct,
        # just repeated.
        pass
    return prefixes
