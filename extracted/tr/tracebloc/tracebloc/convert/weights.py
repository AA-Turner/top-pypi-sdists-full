"""One weights file, converted to the SafeTensors file the platform takes.

:func:`convert_weights` is for weights brought beside a model file that is
already chosen; :func:`tracebloc.convert.convert` converts a whole model. The
file is read as data only: a pickle in it never runs code.
"""

from __future__ import annotations

import json
import os
import pickle
from pathlib import Path

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.package import as_path
from tracebloc.exceptions import FrameworkNotInstalledError, ModelValidationError
from tracebloc.utils import fresh_process
from tracebloc.utils.errors import format_exception

#: The PyTorch files :func:`convert_weights` reads.
TORCH_SUFFIXES = (".pt", ".pth", ".ckpt", ".bin")

#: How to save the weights so that they convert.
SAVE_AGAIN = "Save the weights again with torch.save(model.state_dict(), path)."


def convert_weights(
    path: str | os.PathLike[str], *, out_dir: str | os.PathLike[str] | None = None
) -> Path:
    """Write the weights in ``path`` as ``<name>.safetensors`` and return that file.

    ``path`` is a ``.pt``, ``.pth``, ``.ckpt`` or ``.bin`` file: a model's
    ``state_dict()``, or a training checkpoint that holds one. Only the weights
    are kept, under their own names. ``out_dir`` defaults to the file's folder.
    The file is read in a new Python process, which frees its memory at the end.

    Raises:
        ConversionRefusedError: the file cannot be converted; ``message`` is one
            line that says why and what to do.
        FrameworkNotInstalledError: PyTorch is not installed.
        FileNotFoundError: there is no file at ``path``.
        FileExistsError: the SafeTensors file is there already.
    """
    source = as_path(path, "weights file")
    if not source.is_file():
        raise FileNotFoundError(f"Weights file not found: {source}")
    if source.suffix.lower() not in TORCH_SUFFIXES:
        raise _refusal(
            f"{source.name} is not a PyTorch weights file. Choose a "
            f"{', '.join(TORCH_SUFFIXES[:-1])} or {TORCH_SUFFIXES[-1]} file."
        )
    folder = source.parent if out_dir is None else as_path(out_dir, "output directory (out_dir)")
    target = folder / f"{source.stem}.safetensors"
    if target.exists():
        raise FileExistsError(f"{target} is there already. Move it, or pass another out_dir.")
    folder.mkdir(parents=True, exist_ok=True)
    arguments = {"source": str(source), "target": str(target)}
    try:
        answered = json.loads(fresh_process.call(f"{__name__}:answer", arguments))
    except fresh_process.ProcessFailedError as error:
        raise ModelValidationError(
            f"The conversion itself failed, not your weights file: {error}. Run it again."
        ) from error
    if answered["missing"] is not None:
        raise FrameworkNotInstalledError(answered["missing"])
    if answered["refused"] is not None:
        raise _refusal(answered["refused"])
    return target


def answer(source: str, target: str) -> bytes:
    """The conversion's own process: write ``target``, or give the refusal."""
    refused = missing = None
    try:
        _write(Path(source), Path(target))
    except ConversionRefusedError as error:
        refused = error.message
    except FrameworkNotInstalledError as error:
        missing = str(error)
    return json.dumps({"refused": refused, "missing": missing}).encode()


def _refusal(message: str) -> ConversionRefusedError:
    return ConversionRefusedError(RefusalCause.NO_SOURCE, message)


def _write(source: Path, target: Path) -> None:
    from tracebloc.compat.frameworks import require_module
    from tracebloc.convert.owncode import checkpoint
    from tracebloc.utils.weight_loaders import torch_load_any

    require_module("torch", purpose="reading a PyTorch weights file")
    if checkpoint.is_torchscript(source):
        raise _refusal(f"{source.name} is a TorchScript archive, not weights. {SAVE_AGAIN}")
    try:
        loaded = torch_load_any(source)
    except pickle.UnpicklingError as error:
        classes = checkpoint.unsafe_classes(source)
        if not classes:
            raise _damaged(source, error) from error
        raise _refusal(
            f"{source.name} pickles Python objects ({classes[0]}), and tracebloc "
            f"never runs code from a weights file. {SAVE_AGAIN}"
        ) from error
    except ModelValidationError as error:
        raise _refusal(str(error)) from error
    except Exception as error:  # noqa: BLE001 - torch reads a file that is no checkpoint with any error
        raise _damaged(source, error) from error
    weights = checkpoint.weights_in(loaded)
    if not weights:
        raise _refusal(f"{source.name} holds no weights. {SAVE_AGAIN}")
    staged = target.with_name(f".{target.name}.part")
    try:
        checkpoint.save(weights, staged)
        os.replace(staged, target)
    except Exception as error:  # noqa: BLE001 - a tensor type SafeTensors has no name for, or a full disk
        raise _refusal(
            f"The weights in {source.name} could not be saved as SafeTensors "
            f"({_short(error)})."
        ) from error
    finally:
        staged.unlink(missing_ok=True)


def _damaged(source: Path, error: BaseException) -> ConversionRefusedError:
    return _refusal(
        f"{source.name} cannot be read as PyTorch weights ({_short(error)}). It may be "
        f"damaged or cut short. {SAVE_AGAIN}"
    )


def _short(error: BaseException) -> str:
    return " ".join(format_exception(error).split())[:120]
