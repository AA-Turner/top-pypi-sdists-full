"""The parts of the acceptance check, each one finding.

:func:`tracebloc.convert.gate.check_acceptance` runs them on a written
package: the header and upload checks, building ``MyModel``, the strict load
of the shipped weights, the output comparison with the original, and the
token ids. Each returns a :class:`CheckFinding` and never raises for what it
finds; a defect in the converter itself still raises.

Stdlib and ``tracebloc`` core at import; the frameworks are imported by the
functions that use them.
"""

from __future__ import annotations

import contextlib
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Generator, Sequence, cast

from tracebloc.convert import module_settings, outputs, training_versions
from tracebloc.convert.interfaces import (
    OWN_CODE_FAMILY,
    CheckFinding,
    ConverterWiringError,
    Family,
    GeneratedPackage,
    Proof,
    Recognition,
)
from tracebloc.convert.outputs import _one_line  # pyright: ignore[reportPrivateUsage]
from tracebloc.convert import package as package_module
from tracebloc.convert.package import WrittenPackage, load_entry_module
from tracebloc.utils.constants import MODEL_PARAMS_LIMIT, PYTORCH_FRAMEWORK
from tracebloc.validation.header_rules import required_values

MIB = 1024**2

#: The backend's check-model caps (``CHECK_MODEL_MAX_*`` in its
#: ``xraybackend/settings/common.py``), which it enforces with a 413. It
#: publishes them in no contract, so they are restated: a drift is a refusal
#: at upload, never a package the backend takes and the check did not.
MAX_PY_BYTES = 1 * MIB
MAX_TOKENIZER_BYTES = 64 * MIB
MAX_ZIP_BYTES = 17 * MIB
MAX_ZIP_UNCOMPRESSED_BYTES = 16 * MIB
MAX_ZIP_MEMBERS = 64


def _finding(check: str, problems: Sequence[str], passed: str) -> CheckFinding:
    if problems:
        return CheckFinding(check, False, "; ".join(problems))
    return CheckFinding(check, True, passed)


def _plain(value: Any) -> Any:
    """A header value as the rewriter reads it back: an empty string is undeclared."""
    value = getattr(value, "value", value)
    if isinstance(value, (list, tuple)):
        return tuple(_plain(item) for item in cast("Sequence[Any]", value))
    return None if value == "" else value


def header_check(package: GeneratedPackage, written: WrittenPackage) -> CheckFinding:
    """Today's header check passes, and reads back every value the package declares."""
    from tracebloc.convert.gate import header_refusal
    from tracebloc.convert.package import read_header

    refusal = header_refusal(written.model_file)
    if refusal is not None:
        return CheckFinding("header", False, refusal)
    read = read_header(written.model_file)
    problems = [
        f"{name} reads back as {read[name]!r}, not {sourced.value!r}"
        for name, sourced in package.header.items()
        if name in read and _plain(read[name]) != _plain(sourced.value)
    ]
    framework, category = str(read["framework"]), str(read["category"])
    problems += [
        f"{name} is not declared"
        for name in required_values(framework, category)
        if _plain(read.get(name)) is None
    ]
    names = ", ".join(sorted(package.header))
    return _finding("header", problems, f"today's header check reads {names}")


def _size_problem(path: Path | None, cap: int, what: str) -> list[str]:
    if path is None or path.stat().st_size <= cap:
        return []
    return [
        f"{what} {path.name} is {path.stat().st_size} bytes, over the {cap}-byte cap"
    ]


def upload_check(package: GeneratedPackage, written: WrittenPackage) -> CheckFinding:
    """The backend takes it: root-level ``.py`` members within its caps, the weights
    and tokenizer within theirs, and an upload handler for the pair."""
    from tracebloc.utils.registry import legal_pairs

    model_file, problems = written.model_file, list[str]()
    if model_file.suffix == ".zip":
        problems += _size_problem(model_file, MAX_ZIP_BYTES, "the archive")
        with zipfile.ZipFile(model_file) as archive:
            members = archive.infolist()
        if len(members) > MAX_ZIP_MEMBERS:
            problems.append(f"{len(members)} members, over {MAX_ZIP_MEMBERS}")
        if sum(member.file_size for member in members) > MAX_ZIP_UNCOMPRESSED_BYTES:
            problems.append(f"over {MAX_ZIP_UNCOMPRESSED_BYTES} bytes unpacked")
        for member in members:
            if "/" in member.filename or not member.filename.endswith(".py"):
                problems.append(f"{member.filename} is not a root-level .py")
            elif member.file_size > MAX_PY_BYTES:
                problems.append(f"{member.filename} is over {MAX_PY_BYTES} bytes")
    else:
        problems += _size_problem(model_file, MAX_PY_BYTES, "the model file")
    problems += _size_problem(
        written.weights, package_module.weights_in_parts_cap(), "the weights"
    )
    problems += _size_problem(written.tokenizer, MAX_TOKENIZER_BYTES, "the tokenizer")
    pair = (
        str(package.header["category"].value),
        str(package.header["framework"].value),
    )
    if pair not in legal_pairs():
        problems.append(f"no upload handler takes {pair[0]} with {pair[1]}")
    return _finding("upload", problems, "within the backend's caps, with a handler")


def build_model(
    written: WrittenPackage, workdir: Path, own_code: bool = False
) -> tuple[Any, CheckFinding]:
    """``MyModel()`` from the written package, seeded; ``None`` when it cannot be built.

    The peer's ``own_code`` raising is its refusal, :func:`package.code_failure`.
    """
    try:
        module = load_entry_module(written, workdir)
        if not callable(getattr(module, "MyModel", None)):
            return None, CheckFinding(
                "build", False, f"{written.entry_file} has no MyModel"
            )
        with _seeded():
            model = module.MyModel()
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        if own_code and not isinstance(error, ConverterWiringError):
            raise package_module.code_failure(written, error) from error
        return None, CheckFinding(
            "build", False, f"MyModel() raised {_one_line(error)}"
        )
    if model is None:
        return None, CheckFinding("build", False, "MyModel() returned None")
    if hasattr(model, "eval") and callable(model.eval):
        model.eval()
    return model, CheckFinding(
        "build", True, f"MyModel() builds a {type(model).__name__}"
    )


@contextlib.contextmanager
def _seeded() -> Generator[None, None, None]:
    """Fix torch's generator for a build, and leave the caller's as it was."""
    if "torch" not in sys.modules:
        yield
        return
    import torch

    # torch leaves these two partly untyped.
    with torch.random.fork_rng(devices=[]):  # pyright: ignore[reportUnknownMemberType]
        torch.manual_seed(0)  # pyright: ignore[reportUnknownMemberType]
        yield


def parameter_check(model: Any) -> CheckFinding:
    """At most :data:`MODEL_PARAMS_LIMIT` trainable parameters."""
    count = sum(p.numel() for p in model.parameters() if p.requires_grad)
    if count > MODEL_PARAMS_LIMIT:
        detail = f"{count} trainable parameters, over {MODEL_PARAMS_LIMIT}"
        return CheckFinding("parameters", False, detail)
    return CheckFinding("parameters", True, f"{count} trainable parameters")


def read_torch_weights(path: Path, reference: Any) -> dict[str, Any]:
    """The shipped PyTorch weights as tensors, bf16 kept as bf16."""
    from tracebloc.utils.safetensors_io import FORMAT_SAFETENSORS, detect_format
    from tracebloc.utils.weight_loaders import load_torch_state_dict

    with open(path, "rb") as handle:
        head = handle.read(9)
    if detect_format(head) == FORMAT_SAFETENSORS:
        from safetensors.torch import load_file  # pyright: ignore[reportUnknownVariableType]

        return load_file(str(path))
    return cast("dict[str, Any]", load_torch_state_dict(str(path), reference_keys=reference))


def seed_prefixes(written: WrittenPackage) -> tuple[str, ...]:
    """The head the written entry file declares, read as the upload and engine read it."""
    from tracebloc.convert.package import python_sources
    from tracebloc.utils.weight_loaders import read_seed_excluded_prefixes

    with scratch() as raw:
        for source in python_sources(written.model_file, raw):
            if written.model_file.suffix == ".py" or source.name == written.entry_file:
                return tuple(read_seed_excluded_prefixes(str(source)))
    raise ConverterWiringError(f"{written.model_file.name} has no {written.entry_file}")


def torch_strict_load(model: Any, written: WrittenPackage) -> CheckFinding:
    """The shipped weights load into ``model`` under the engine's seed contract.

    Every key the model has must be in the weights, except under the head the
    file declares in ``SEED_EXCLUDED_PREFIXES``; no key may be extra and no
    shape may differ. That is the engine's cycle-0 load.
    """
    from tracebloc.utils.weight_loaders import load_seed_state_dict

    if written.weights is None:
        return CheckFinding(
            "strict_load", True, "no weights shipped: the model trains from scratch"
        )
    prefixes = seed_prefixes(written)
    try:
        state = read_torch_weights(written.weights, model.state_dict().keys())
        load_seed_state_dict(model, state, prefixes)
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        return CheckFinding("strict_load", False, _one_line(error))
    fresh = f", the head {', '.join(prefixes)} may start fresh" if prefixes else ""
    dtypes = sorted(
        {str(tensor.dtype).replace("torch.", "") for tensor in state.values()}
    )
    detail = f"{len(state)} tensors ({', '.join(dtypes)}) load strictly{fresh}"
    return CheckFinding("strict_load", True, detail)


def pickle_strict_load(model: Any, written: WrittenPackage) -> tuple[Any, CheckFinding]:
    """The shipped fitted model unpickles to the class ``MyModel()`` builds."""
    from tracebloc.raw_mode.fitted_model import load_beside

    if written.weights is None:
        return None, CheckFinding(
            "strict_load", True, "no fitted model shipped: training fits it"
        )
    try:
        fitted = load_beside(str(written.model_file))(str(written.weights))
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        return None, CheckFinding("strict_load", False, _one_line(error))
    if type(fitted) is not type(model):
        detail = f"the weights hold a {type(fitted).__name__}, MyModel() builds a {type(model).__name__}"
        return None, CheckFinding("strict_load", False, detail)
    return fitted, CheckFinding(
        "strict_load", True, f"unpickles to the {type(model).__name__} MyModel() builds"
    )


def _original(
    builder: Any, recognition: Recognition, package: GeneratedPackage
) -> tuple[Any, CheckFinding | None]:
    """The family's original, or the failed finding when building it raises."""
    if builder is None:
        return None, None
    try:
        return builder(recognition, package), None
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        detail = f"building the original raised {_one_line(error)}"
        return None, CheckFinding("output", False, detail)


def model_findings(
    recognition: Recognition,
    package: GeneratedPackage,
    written: WrittenPackage,
    model: Any,
    family: Family | None,
) -> list[CheckFinding]:
    """The parameter count, the strict load and the output comparison."""
    builder = outputs.original_builder(family)
    if str(package.header["framework"].value) != PYTORCH_FRAMEWORK:
        fitted, loaded = pickle_strict_load(model, written)
        if fitted is None or package.proof is Proof.SHAPE_ONLY or builder is None:
            why = (
                "no fitted model to compare"
                if fitted is None
                else "no original to compare"
            )
            return [loaded, outputs.shape_only(why)]
        original, failed = _original(builder, recognition, package)
        if failed is not None:
            return [loaded, failed]
        if original is None:
            why = f"family {package.family!r} builds no original to compare against"
            return [loaded, outputs.shape_only(why)]
        return [loaded, outputs.pickle_output_check(fitted, original, package)]
    import torch

    if not isinstance(model, torch.nn.Module):
        detail = f"MyModel() builds a {type(model).__name__}, not a torch.nn.Module"
        return [CheckFinding("build", False, detail)]
    findings = [parameter_check(model)]
    loaded = torch_strict_load(model, written)
    findings.append(loaded)
    if not loaded.passed:
        return findings
    if package.proof is Proof.SHAPE_ONLY:
        return [*findings, outputs.shape_only("the original cannot be built here")]
    original, failed = _original(builder, recognition, package)
    if failed is not None:
        return [*findings, failed]
    if original is None:
        why = f"family {package.family!r} builds no original to compare against"
        return [*findings, outputs.shape_only(why)]
    with _in_eval_mode(original):
        if written.weights is None:
            findings.append(outputs.same_parameters(model, original, package))
        else:
            precision = outputs.weights_precision(written)
            findings.append(outputs.torch_output_check(model, original, package, precision))
        return [*findings, *_settings(recognition, package, model, original)]


@contextlib.contextmanager
def _in_eval_mode(original: Any) -> Generator[None, None, None]:
    """``original`` in eval mode, then every module back in the mode it had.

    A live original is the user's own object, which they may go on training:
    a model left in eval mode trains without dropout. Each module has its own
    mode, so a layer they froze in eval mode stays frozen.
    """
    import torch

    if not isinstance(original, torch.nn.Module):
        yield
        return
    training = original.training
    modes = [(module, module.training) for module in original.modules()]
    original.eval()
    try:
        yield
    finally:
        original.train(training)  # a module's own ``train`` may do more than set the flag
        for module, mode in modes:
            module.training = mode


def _settings(
    recognition: Recognition, package: GeneratedPackage, model: Any, original: Any
) -> list[CheckFinding]:
    """The settings the comparison in eval mode cannot see. Remote code is built
    from its whole config, so it has none to miss."""
    if package.family != OWN_CODE_FAMILY or recognition.state.get("remote"):
        return []
    return module_settings.differences(model, original, package)


def tokenizer_original(recognition: Recognition) -> Path | None:
    """The peer's tokenizer: the family's ``tokenizer_original``, else its folder."""
    for key in ("tokenizer_original", "folder"):
        value = recognition.state.get(key)
        if isinstance(value, (str, Path)) and Path(value).exists():
            return Path(value)
    path = recognition.source.path
    return path if path is not None and path.is_dir() else None


def token_id_check(recognition: Recognition, written: WrittenPackage) -> CheckFinding:
    """The package's ``tokenizer.json`` gives the peer's tokenizer's ids."""
    from tracebloc.convert.interfaces import TOKEN_ID_HOOK

    hook = TOKEN_ID_HOOK.load()
    if hook is None:
        return CheckFinding("token_ids", False, "the token-id check is not installed")
    original = tokenizer_original(recognition)
    if original is None:
        return CheckFinding(
            "token_ids", False, "the peer's own tokenizer cannot be found to compare"
        )
    finding = hook(original, written.tokenizer)
    if not isinstance(finding, CheckFinding):
        raise ConverterWiringError(
            f"the token-id hook returned {type(finding).__name__}"
        )
    return finding


def scratch() -> tempfile.TemporaryDirectory[str]:
    return tempfile.TemporaryDirectory(prefix="tracebloc_accept_")


def findings(
    recognition: Recognition,
    package: GeneratedPackage,
    written: WrittenPackage,
    family: Family | None,
) -> tuple[CheckFinding, ...]:
    """Every finding of the acceptance check on a written package.

    Refuses first, before anything is built, when a training library the
    package imports is installed here at another version than the training
    images pin; it refuses the peer's own code, too, when ``MyModel()`` raises.
    Then: today's header check, the backend's upload checks,
    ``MyModel()`` built, its parameter count, the shipped weights' strict load,
    the output against the original that ``family``'s ``build_original``
    builds (shape-only when it builds none), and the token ids for a package
    with a tokenizer.
    """
    found = [
        training_versions.refuse_other_versions(f.source for f in package.files),
        header_check(package, written),
        upload_check(package, written),
    ]
    with scratch() as raw:
        own_code = package.family == OWN_CODE_FAMILY
        model, built = build_model(written, Path(raw), own_code)
        found.append(built)
        if model is not None:
            found += model_findings(recognition, package, written, model, family)
    if written.tokenizer is not None:
        found.append(token_id_check(recognition, written))
    return tuple(found)
