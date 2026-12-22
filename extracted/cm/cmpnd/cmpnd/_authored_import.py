"""Isolated import checker for authored deployment bundles."""

from __future__ import annotations

import contextlib
import importlib
import inspect
import json
import sys
import tempfile
import traceback
import zipfile
from dataclasses import asdict
from pathlib import Path
from typing import Any


class BundleCarriesCredential(ValueError):
    """The bundle's import built an LM that holds a provider credential."""


class UnboundLMRefused(ValueError):
    """The eval's import creates a declared LM that the eval never uses.

    Its message names each LM and the module variable that holds it, so the answer
    carries no traceback.
    """


class MetricRefused(ValueError):
    """The optimize file's metric cannot be called as the kernel calls it.

    Its message names the metric and its line, so the answer carries no traceback: the
    frames would all be the SDK's check, not the author's code.
    """


@contextlib.contextmanager
def _built_lms(root: Path):
    """Record every dspy LM built inside the block, with the bundle module that built it.

    The check reads objects the import built and parses no source. It wraps the
    ``__init__`` of ``dspy.BaseLM`` and of every LM class that defines its own, because
    an LM subclass need not call ``BaseLM.__init__``. It names the innermost
    module of the bundle on the stack, so an LM a helper module builds is named by that
    module, and records each LM once, however many of the wrapped constructors it runs.
    """
    from dspy.clients.base_lm import BaseLM  # pyright: ignore[reportMissingTypeStubs]  # dspy re-exports BaseLM untyped

    built: list[tuple[Any, str | None]] = []
    seen: set[int] = set()

    def lm_classes(cls: type) -> list[type]:
        found = [cls]
        for sub in cls.__subclasses__():
            found.extend(lm_classes(sub))
        return found

    def recording(original: Any) -> Any:
        def init(self: Any, *args: Any, **kwargs: Any) -> None:
            original(self, *args, **kwargs)
            if id(self) not in seen:
                seen.add(id(self))
                built.append((self, _bundle_module(root)))

        return init

    originals = {cls: cls.__dict__["__init__"] for cls in lm_classes(BaseLM) if "__init__" in cls.__dict__}
    for cls, original in originals.items():
        cls.__init__ = recording(original)
    try:
        yield built
    finally:
        for cls, original in originals.items():
            cls.__init__ = original


def _bundle_module(root: Path) -> str | None:
    """The name of the innermost module on the stack whose file sits in the staged bundle."""
    frame = sys._getframe(2)  # the caller of the LM's __init__
    prefix = str(root.resolve()) + "/"
    while frame is not None:
        if str(Path(frame.f_code.co_filename).resolve()).startswith(prefix):
            name = frame.f_globals.get("__name__")
            return name if isinstance(name, str) else None
        frame = frame.f_back
    return None


def _refuse_bundled_credentials(built: list[tuple[Any, str | None]], entry: str) -> None:
    """Refuse a bundle whose import built an LM that holds a provider credential.

    The import ran with no environment, so a field set here came from the bundle: a
    literal, or a file it ships, such as a ``.env`` it loads. The platform stores the
    source it deploys, and a key belongs only in a sealed credential. The refusal names
    the module, the model and the field, and never the value.
    """
    from . import helpers

    findings: list[tuple[str, str, str]] = []
    for lm, module in built:
        model = str(getattr(lm, "model", None) or "?")
        for field in helpers.credential_fields(getattr(lm, "kwargs", None)):
            findings.append((module or entry, model, field))
    if not findings:
        return
    lines = [f"  module {module!r} builds an LM for {model!r} with {field} set" for module, model, field in findings]
    module, model, field = findings[0]
    holder, bracket, header = field.partition("[")
    prefix = model.split("/", 1)[0].upper()
    variable = f"{prefix}_API_KEY" if bracket or field == "api_key" else field.upper()
    variable = "".join(char if char.isalnum() else "_" for char in variable)
    if bracket:
        header = header.removesuffix("]")
        value = '"Bearer " + key' if "authorization" in header.lower() else "key"
        advice = (
            "Read the key from the environment instead, and send the header only where it is set, as "
            f'{holder}={{{header}: {value}}} if (key := os.environ.get("{variable}")) else None.'
        )
    else:
        advice = f'Read the key from the environment instead, as {field}=os.environ.get("{variable}").'
    raise BundleCarriesCredential(
        "the source carries a provider credential, and the platform stores the source it deploys:\n"
        + "\n".join(lines)
        + f"\n{advice} This check and the hosted kernel run with no "
        "environment, so it yields None there, and your own runs keep their key. Add the key for "
        "hosted runs with `cmpnd providers add NAME --type PROVIDER`."
    )


def _program(module: Any, entrypoint: str) -> tuple[Any, str]:
    import dspy

    if not hasattr(module, entrypoint):
        raise ValueError(f"entrypoint {entrypoint!r} is not defined by the authored program")
    value = getattr(module, entrypoint)
    if isinstance(value, dspy.Module):
        return value, "instance"
    if inspect.isclass(value) and issubclass(value, dspy.Module):
        _require_zero_arguments(value, f"entrypoint class {entrypoint!r}")
        return value(), "class"
    if callable(value):
        _require_zero_arguments(value, f"entrypoint factory {entrypoint!r}")
        built = value()
        if isinstance(built, dspy.Module):
            return built, "factory"
    raise ValueError(
        f"entrypoint {entrypoint!r} must be a dspy.Module instance, a dspy.Module class, or a zero-argument factory"
    )


def _require_zero_arguments(value: Any, label: str) -> None:
    """Refuse required parameters without mislabelling errors inside the call."""
    try:
        signature = inspect.signature(value)
    except (TypeError, ValueError):
        return
    try:
        signature.bind()
    except TypeError as exc:
        raise ValueError(f"{label} must accept no arguments: {exc}") from exc


def _configured(request: dict[str, Any]) -> dict[str, int | None]:
    """Give the check its own platform configuration, and watch what the file asks for.

    The child has no environment, so an authored ``cmpnd.configure(max_input_size=…)``
    would otherwise have nothing to configure against. The wrapper keeps the check's own
    transport while letting the file change the settings it owns, and records the two
    trace limits the create call carries.
    """
    from . import configuration, lm_configuration

    lm_configuration.begin_authored()

    original_configure = configuration.configure
    authored_limits: dict[str, int | None] = {"max_input_size": None, "max_output_size": None}
    if not request.get("api_key"):
        return authored_limits
    original_configure(api_key=request["api_key"], endpoint=request.get("endpoint"))

    def source_configure(api_key=None, endpoint=None, *args, **kwargs):
        for name in authored_limits:
            value = kwargs.get(name)
            authored_limits[name] = value if isinstance(value, int) else None
        return original_configure(
            api_key=api_key or request["api_key"],
            endpoint=endpoint or request.get("endpoint"),
            *args,
            **kwargs,
        )

    # The check has its own platform configuration but exposes no secret in the child
    # environment. Serve resolves any tool binding again on create, so nothing the file
    # configures here decides what the run may reach.
    configuration.configure = source_configure
    setattr(sys.modules["cmpnd"], "configure", source_configure)
    return authored_limits


@contextlib.contextmanager
def _staged(request: dict[str, Any]):
    """Extract the exact staged ZIP and put its root first on ``sys.path``.

    The root stays on the path for the whole block rather than only for the first
    import: an authored file's sibling may be imported lazily inside a function the
    checks below call, and a path removed at the end of the entry import would make that
    fail here and work in the kernel, which mounts the whole tree for the run's life.
    """
    with tempfile.TemporaryDirectory(prefix="cmpnd-authored-") as directory:
        root = Path(directory)
        with zipfile.ZipFile(request["bundle"]) as archive:
            archive.extractall(root)
        sys.path.insert(0, str(root))
        try:
            yield root
        finally:
            if str(root) in sys.path:
                sys.path.remove(str(root))


def _import_member(member: str) -> Any:
    """Import one archive member as the module the kernel will import it as."""
    return importlib.import_module(str(member).removesuffix(".py").replace("/", "."))


def _program_facts(
    program: Any,
    kind: str,
    authored_limits: dict[str, int | None],
) -> dict[str, Any]:
    """Everything the deployment create call reads off the imported program."""

    from . import _http, configuration, deployment, field_types, mcp_servers, packaging
    from .authored import ProgramFacts

    references = deployment._mcp_tool_references(program)
    pinned: dict[tuple[str, str], Any] = {}
    if references:
        config = configuration.require_config()
        with _http.new_client(timeout=30) as client:
            pinned = deployment._resolve_mcp_tool_references(client, config, references)
    tool_references = [
        {
            # The child already checked an explicit credential name against the
            # registered server binding. Serve resolves that binding again and
            # never accepts a client-selected credential name in this declaration.
            "server_url": item.server_url,
            "tool": item.tool_name,
            "schema_hash": item.schema_hash,
            "parameters": mcp_servers.synthesized_signature(item).parameter_names,
        }
        for item in pinned.values()
    ]
    tool_declarations = [
        {
            "server_url": item.server_url,
            "name": item.tool_name,
            "schema_hash": item.schema_hash,
            "input_schema": item.input_schema,
            "description": item.description,
            "parameters": mcp_servers.synthesized_signature(item).parameter_names,
        }
        for item in pinned.values()
    ]

    signature = packaging._get_module_signature(program)
    fields: dict[str, Any] = {}
    if signature is not None:
        described = field_types.describe_signature(signature)
        fields = {
            "signature_name": packaging._signature_to_string(signature),
            "input_fields": list(signature.input_fields),
            "output_fields": list(signature.output_fields),
            "input_field_types": [field.annotation for field in described.inputs],
            "output_field_types": [field.annotation for field in described.outputs],
        }
    from . import lm_configuration

    lm = packaging._extract_lm_object(program)
    facts = ProgramFacts(
        entrypoint_kind=kind,
        module_class=type(program).__name__,
        lm=lm_configuration.lm_binding(lm, "the program's LM", sampling_keys=lm_configuration.DEPLOYMENT_SAMPLING_KEYS)
        if getattr(lm, "model", None)
        else None,
        max_input_size=authored_limits["max_input_size"],
        max_output_size=authored_limits["max_output_size"],
        tool_references=tool_references,
        tool_declarations=tool_declarations,
        lm_capabilities=lm_configuration.resolve({"default-lm": lm} if lm is not None else {}, require_all=False),
        **fields,
    )
    return asdict(facts)


def _check(request: dict[str, Any]) -> dict[str, Any]:
    """The program bundle's answer: one import, the entrypoint's facts."""
    from . import lm_configuration, named_programs, packaging

    authored_limits = _configured(request)
    with _staged(request) as root, _built_lms(root) as built:
        manifest = json.loads((root / "manifest.json").read_text())
        module = _import_member(str(manifest["program"]))
        program, kind = _program(module, str(manifest["entrypoint"]))
        _refuse_bundled_credentials(built, module.__name__)
        facts = _program_facts(program, kind, authored_limits)
        routes = (
            program.routes if isinstance(program, named_programs.Program) else getattr(program, "_cmpnd_routes", ())
        )
        facts["routes"] = [route._manifest() for route in routes]
        bindings = dict(getattr(module, "lms", None) or {})
        default_lm = packaging._extract_lm_object(program)
        if default_lm is not None:
            bindings["default-lm"] = default_lm
        facts["lm_capabilities"] = lm_configuration.resolve(bindings)
        return {"facts": facts}


def _refuse_gepa_batch_samplers(module: Any) -> None:
    """Refuse a module-level ``dspy.GEPA`` whose ``gepa_kwargs`` name a batch sampler of its own.

    A file ported from a local run may still build the ``dspy.GEPA`` it ran. The hosted
    run reads none of that object, and draws its minibatches with GEPA's default sampler,
    so a sampler there would be dropped without a word.
    """
    import dspy

    from . import optimization

    for value in vars(module).values():
        if isinstance(value, dspy.GEPA):
            kwargs = getattr(value, "gepa_kwargs", None) or {}
            if "batch_sampler" in kwargs:
                optimization.check_batch_sampler(kwargs["batch_sampler"])


def _check_optimize(request: dict[str, Any]) -> dict[str, Any]:
    """The optimize file's answer: one import, every entrypoint the run needs.

    One import for all of it, rather than one per callable: the file is one module, and
    importing it three times would run its module scope three times — which is neither
    what the author's own script does nor what the kernel does.
    """
    from . import lm_configuration, optimization, packaging

    ask = request["optimize"]
    optimizer = ask["optimizer"]
    authored_limits = _configured(request)
    with _staged(request) as root, _built_lms(root) as built:
        module = _import_member(str(ask["entry"]))
        if optimizer != "gepa":
            for key in ("checkset", "dataset_metric"):
                if hasattr(module, key):
                    raise ValueError(f"{optimizer} does not support {key}")
        else:
            _refuse_gepa_batch_samplers(module)
        declared_lms: dict[str, Any] | None = None
        if hasattr(module, "lms"):
            lms_config: dict[str, Any] = {}
            optimization._lms_config(lms_config, getattr(module, "lms"))
            declared_lms = lms_config.get("lms", {})
        metric_entrypoint = str(ask["metric_entrypoint"])
        metric = getattr(module, metric_entrypoint, None)
        if metric is None:
            raise ValueError(
                f"the optimize file binds no {metric_entrypoint!r}. An optimization scores every rollout "
                f"with it, so define `def {metric_entrypoint}(gold, pred, trace, pred_name, pred_trace)` "
                "returning dspy.Prediction(score=, feedback=)."
            )
        if not callable(metric):
            raise ValueError(
                f"{metric_entrypoint!r} in the optimize file is a {type(metric).__name__}, not a callable, "
                "so nothing can score a rollout with it."
            )
        try:
            optimization._check_metric_call(metric, root=root, optimizer=optimizer)
        except (TypeError, ValueError) as refused:
            raise MetricRefused(str(refused)) from None

        program_entrypoint = str(ask["program_entrypoint"])
        declared_program = getattr(module, program_entrypoint, None)
        facts: dict[str, Any] | None = None
        found_program: str | None = None
        if declared_program is not None and not ask["program_allowed"]:
            raise ValueError(
                f"the optimize file binds {program_entrypoint!r} and a deployment id was given as well. "
                "Those are two answers to which program this run optimizes, so neither is taken: remove "
                f"the deployment id to optimize the file's own {program_entrypoint!r}, or remove "
                f"{program_entrypoint!r} to optimize the deployment."
            )
        if declared_program is None and ask["program_allowed"]:
            raise ValueError(
                f"the optimize file binds no {program_entrypoint!r}, and no deployment id names one. "
                f"Bind `{program_entrypoint} = ...` to optimize the file's own program, or pass an "
                "existing deployment id to optimize that."
            )
        program = None
        if declared_program is not None:
            program, kind = _program(module, program_entrypoint)
            facts = _program_facts(program, kind, authored_limits)
            found_program = program_entrypoint
        _refuse_bundled_credentials(built, module.__name__)

        proposer_entrypoint = str(ask["proposer_entrypoint"])
        declared_proposer = getattr(module, proposer_entrypoint, None)
        if optimizer == "reanchor" and declared_proposer is not None:
            raise ValueError("reanchor does not use a proposer")
        found_proposer: str | None = None
        # A DSPy InstructionProposer travels as its settings, not as an entrypoint: the
        # kernel builds its own from them, so the manifest names no proposer.
        proposer_settings = optimization.instruction_proposer_settings(declared_proposer)
        if optimizer == "side_questions" and proposer_settings is not None:
            raise ValueError("side_questions does not support GEPA's InstructionProposer")
        if declared_proposer is not None and proposer_settings is None:
            optimization._check_proposer_call(declared_proposer, optimizer=optimizer)
            found_proposer = proposer_entrypoint

        bindings = dict(getattr(module, "lms", None) or {})
        if program is not None:
            default_lm = packaging._extract_lm_object(program)
            if default_lm is not None:
                bindings["default-lm"] = default_lm
        declarations = lm_configuration.resolve(bindings)

        work = Path(request["work_dir"])
        trainset = _rows(module, "trainset")
        valset = [] if optimizer != "gepa" and getattr(module, "valset", None) is None else _rows(module, "valset")
        (work / "trainset.ndjson").write_text(_ndjson(trainset, "trainset"))
        (work / "valset.ndjson").write_text(_ndjson(valset, "valset"))
        if proposer_settings is not None:
            (work / optimization.INSTRUCTION_PROPOSER_MEMBER).write_text(json.dumps(proposer_settings))

    answer: dict[str, Any] = {
        "optimize": {
            "metric_entrypoint": metric_entrypoint,
            "program_entrypoint": found_program,
            "proposer_entrypoint": found_proposer,
            "lms": declared_lms,
            "lm_capabilities": declarations,
            "trainset_rows": len(trainset),
            "valset_rows": len(valset),
        }
    }
    if facts is not None:
        answer["facts"] = facts
    return answer


def _check_eval(request: dict[str, Any]) -> dict[str, Any]:
    """The eval file's answer: its one ``dspy.Evaluate`` checked, its devset and its judges.

    The file's own bytes ship, so the metric must be a module-level name the worker can
    read from the file. The devset leaves this child as ``devset.ndjson``.
    """
    import dspy

    from . import lm_configuration, program_evals

    # The kernel imports the eval file in authored scope, so the check records the same
    # LM declarations a run will.
    lm_configuration.begin_authored()
    ask = request["eval"]
    with _staged(request) as root, _built_lms(root) as built:
        module = _import_member(str(ask["entry"]))
        found: dict[int, Any] = {}
        for value in vars(module).values():
            if isinstance(value, dspy.Evaluate):
                found[id(value)] = value
        if len(found) != 1:
            raise ValueError(
                f"the eval file binds {len(found)} module-level dspy.Evaluate objects. "
                "Bind exactly one, such as `evaluate = dspy.Evaluate(devset=..., metric=...)`."
            )
        checked = program_evals.check_evaluate(next(iter(found.values())))
        entrypoint = checked.metric.__name__
        if getattr(module, entrypoint, None) is not checked.metric:
            raise ValueError(
                f"the metric {entrypoint!r} is not a module-level name of the eval file, so a worker "
                "cannot read it from the file. Define it, or import it by its own name, at module level."
            )
        declared = getattr(module, "lms", None)
        if declared is not None and not isinstance(declared, dict):
            raise ValueError(f"`lms` in the eval file is a {type(declared).__name__}, not a dict of named LMs")
        judges = program_evals.judges_of(checked.metric, declared)
        _refuse_unbound_lms(root, module, declared or {})
        _refuse_bundled_credentials(built, module.__name__)
        (Path(request["work_dir"]) / "devset.ndjson").write_text(
            "\n".join(json.dumps(row) for row in checked.rows) + "\n"
        )
    return {
        "eval": {
            "metric_entrypoint": entrypoint,
            "input_fields": checked.input_fields,
            "label_fields": checked.label_fields,
            "example_count": len(checked.rows),
            "judges": judges,
            "failure_score": checked.failure_score,
        }
    }


def _lm_label(lm: Any) -> str:
    """How an LM reads in a refusal: a cmpnd wrapper's own repr, else its class and model."""
    from . import lm_configuration

    if isinstance(lm, (lm_configuration.SystemOne, lm_configuration.HostedLM)):
        return repr(lm)
    return f"{type(lm).__name__}({getattr(lm, 'model', None)!r})"


def _holders(root: Path, lm: Any) -> list[str]:
    """Where the staged modules hold ``lm`` at module level, as ``module.name`` or ``module.name['key']``."""
    import dspy

    found: list[str] = []
    for name, loaded in sorted(sys.modules.items()):
        origin = getattr(loaded, "__file__", None)
        if not origin or not Path(origin).resolve().is_relative_to(root.resolve()):
            continue
        for attr, value in vars(loaded).items():
            if value is lm:
                found.append(f"{name}.{attr}")
            elif isinstance(value, dict):
                found.extend(f"{name}.{attr}[{key!r}]" for key, item in value.items() if item is lm)
    if dspy.settings.lm is lm:
        found.append("dspy.settings.lm")
    return found


def _refuse_unbound_lms(root: Path, module: Any, declared: dict[str, Any]) -> None:
    """Refuse an eval whose import creates a declared LM that the eval never uses.

    The platform connects the LMs in the eval file's own ``lms`` dict to providers, and
    the kernel stops a call that holds any other declared LM. Every
    ``cmpnd.SystemOne(...)`` and every LM passed to ``cmpnd.configure_lm(...)`` is its own
    declaration, so an identical judge an imported module creates is a second one. A
    declaration on the default LM, the eval's ``judge-lm``, is refused with its own message.
    """
    import dspy

    from . import lm_configuration, program_evals

    # The objects the run matches by identity, as the kernel's `resolve_call` does.
    bound = [lm_configuration.unwrap(lm) for lm in declared.values()]
    unbound = [obj for obj in lm_configuration._objects if not any(obj is lm for lm in bound)]
    if not unbound:
        return
    file = Path(module.__file__).resolve().relative_to(root.resolve()).as_posix()

    def located(lm: Any) -> str:
        holders = [holder for holder in _holders(root, lm) if holder != "dspy.settings.lm"]
        return f"{_lm_label(lm)} in {holders[0]}" if holders else _lm_label(lm)

    lines: list[str] = []
    # The default LM is the eval's `judge-lm`, so it is used, and the kernel binds no
    # declared object to that binding.
    default = dspy.settings.lm
    if any(obj is default for obj in unbound):
        unbound = [obj for obj in unbound if obj is not default]
        lines += [
            f"{file} declares capabilities for its default judge {located(default)}, "
            f"which dspy.settings.lm holds as {program_evals.DEFAULT_JUDGE}.",
            "Evals don't support a capability declaration on the default judge yet.",
            f"Name the judge in the `lms` dict of {file} instead, and have the metric take `lms=None` "
            "and select the judge by its name.",
        ]
    if unbound:
        found = [located(lm) for lm in unbound]
        noun, pronoun = ("an LM", "it") if len(unbound) == 1 else ("LMs", "them")
        lines += [
            f"{file} creates {noun} it doesn't use: {', and '.join(found)}.",
            "Evals don't support LMs outside the eval file's `lms` dict yet, even unused ones.",
            f"Remove {pronoun}, or add {pronoun} to the `lms` dict of {file}.",
        ]
    raise UnboundLMRefused("\n".join(lines))


def _rows(module: Any, name: str) -> list[Any]:
    """One example set the file built, refused here rather than at the first rollout."""
    rows = getattr(module, name, None)
    if rows is None:
        raise ValueError(
            f"the optimize file binds no {name!r}. An optimization needs both `trainset` and `valset` "
            "as lists of dspy.Example."
        )
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError(
            f"{name!r} in the optimize file is {type(rows).__name__} and must be a non-empty list of "
            "dspy.Example — an empty one leaves the search nothing to score."
        )
    return list(rows)


def _ndjson(rows: list[Any], name: str) -> str:
    """The dataset as the optimizer reads it: one split row per line.

    Serialized HERE, in the process that imported the file, because that is the only
    process that ever holds the Python objects. Authored source is for code the kernel
    imports; a dataset is data the optimizer reads, and this is the shape it reads. An
    authored file states each row's split with ``with_inputs``, as it would for DSPy.
    """
    from . import optimization

    split = optimization._split_rows(rows, name, None, argument=False)
    return "\n".join(json.dumps(row) for row in split) + "\n"


def main() -> int:
    try:
        request = json.loads(sys.stdin.read())
        with contextlib.redirect_stdout(sys.stderr):
            # Anything the imported file prints goes to stderr: this process answers one
            # JSON document on stdout, and a module-scope `print` would otherwise be read
            # as part of it.
            if request.get("eval"):
                answer = _check_eval(request)
            elif request.get("optimize"):
                answer = _check_optimize(request)
            else:
                answer = _check(request)
        print(json.dumps(answer))
        return 0
    except (BundleCarriesCredential, MetricRefused, UnboundLMRefused) as exc:
        print(json.dumps({"error": str(exc)}))
    except ModuleNotFoundError as exc:
        print(
            json.dumps(
                {
                    "error": (
                        f"the authored source imports {exc.name!r}, which the local import check cannot find. "
                        "If it is a sibling module, add its file or directory with --include; otherwise install "
                        "the dependency locally and ensure the worker supports it."
                    )
                }
            )
        )
    except KeyError as exc:
        from . import helpers

        mismatch = _state_mismatch(exc)
        if mismatch is not None:
            print(json.dumps({"error": mismatch}))
            return 1

        variable = helpers.environment_variable_missing(exc)
        advice = (
            helpers.environment_read_advice(variable)
            if variable is not None
            else 'Read a key with os.environ.get("VARIABLE"), which yields None here.'
        )
        print(
            json.dumps(
                {
                    "error": (
                        f"authored source import failed with KeyError: {exc}. The check runs without your "
                        "environment because the worker has none. Do not read provider or MCP credentials at "
                        f"module scope. {advice} Use cmpnd.mcp_tools(url) for a registered server.\n"
                        + _concise_traceback()
                    )
                }
            )
        )
    except BaseException as exc:
        print(
            json.dumps(
                {"error": (f"authored source import failed with {type(exc).__name__}: {exc}\n" + _concise_traceback())}
            )
        )
    return 1


def _state_mismatch(exc: KeyError) -> str | None:
    """The refusal for a ``KeyError`` DSPy raised loading a saved state into other predictors.

    ``load_state`` indexes the saved state by each predictor of the program it loads
    into, so a program rebuilt with a predictor the state lacks raises ``KeyError`` there.
    The outermost ``load_state`` frame holds the program and the state, which name both
    sides.
    """
    import dspy

    from . import packaging

    traceback_ = exc.__traceback__
    while traceback_ is not None:
        frame = traceback_.tb_frame
        program = frame.f_locals.get("self")
        state = frame.f_locals.get("state")
        if (
            frame.f_code.co_name == "load_state"
            and isinstance(program, dspy.Module)
            and isinstance(state, dict)
            and "dspy" in Path(frame.f_code.co_filename).parts
        ):
            rebuilt = [name for name, _ in program.named_parameters()]
            saved = [str(name) for name in state if name != "metadata"]
            return packaging.predictor_mismatch(rebuilt, saved)
        traceback_ = traceback_.tb_next
    return None


def _concise_traceback() -> str:
    return "".join(traceback.format_exc(limit=6)).strip()


if __name__ == "__main__":
    raise SystemExit(main())
