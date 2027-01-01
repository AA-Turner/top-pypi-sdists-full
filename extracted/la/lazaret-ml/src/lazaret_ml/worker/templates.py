"""Chat templates: where they live in a model, how they are compared, and the checks run on
them inside the sandbox.

Templates are found in ``tokenizer_config.json``, ``chat_template.jinja``,
``chat_template.json``, ``processor_config.json``, ``additional_chat_templates/*.jinja``
and the ``tokenizer.chat_template*`` keys of GGUF files. A model can hold several (default,
tool_use, ...), and different files can disagree; every distinct text is checked.

Two checks run in the worker, never on the host, because they parse or run untrusted Jinja:

- ``lint``: a static read of the syntax tree with gguf-radar's template analyser, plus
  Lazaret's own hard rules: no ``include``/``import``/``extends``, no access to names or
  attributes starting with ``_``, no names that reach the OS.
- ``render``: test conversations rendered the way Transformers does it, in Jinja's
  immutable sandbox, with a time limit. Every message must come out once, in order, and
  apart from the messages the output may hold only the tokenizer's special tokens, role
  names, whitespace and punctuation. Anything else is listed for the approver.

  The message texts are random for each run, so a template cannot recognise the test by
  a fixed marker. The conversations vary in length, roles and whether tools are given,
  and ``strftime_now`` gives the real date, so a template that changes only under one of
  those conditions is more likely to show it. A template can still tell a test from
  real use in ways this does not cover, so a new template always needs sign-off.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import secrets
import signal
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

MAX_TEMPLATE_BYTES = 1024 * 1024
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_OUTPUT_CHARS = 200_000
RENDER_SECONDS = 10
DEFAULT = "default"
CONFIG_FILES = frozenset({"tokenizer_config.json", "processor_config.json"})
EXTRA_DIR = "additional_chat_templates"


class TemplateFileError(Exception):
    pass


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize(text: str) -> str:
    """All whitespace dropped: a coarse key for finding a known template that may be the
    same. Not proof of anything: whitespace inside a string literal changes the output,
    and dropping it can join two names into one (``not x`` and ``notx``). A template that
    matches a known one only after this is a family template only if it also renders the
    test conversations to the same bytes (``outputs_sha256``)."""
    return "".join(text.split())


def is_template_file(path: str) -> bool:
    pure = PurePosixPath(path)
    if pure.name in CONFIG_FILES or pure.name in {"chat_template.jinja", "chat_template.json"}:
        return True
    return pure.parent.name == EXTRA_DIR and pure.suffix == ".jinja"


def _checked(name: object, text: object, where: str) -> tuple[str, str]:
    if not isinstance(name, str) or not isinstance(text, str):
        raise TemplateFileError(f"{where}: chat template must be a string")
    if len(text.encode("utf-8")) > MAX_TEMPLATE_BYTES:
        raise TemplateFileError(f"{where}: chat template {name[:50]!r} is too large")
    return name, text


def _from_value(value: object, where: str) -> dict[str, str]:
    """A ``chat_template`` value: a string, or a list of {name, template}."""
    if isinstance(value, str):
        return dict([_checked(DEFAULT, value, where)])
    if isinstance(value, list):
        found: dict[str, str] = {}
        for item in value:
            if not isinstance(item, dict):
                raise TemplateFileError(f"{where}: chat_template list entries must be objects")
            name, text = _checked(item.get("name"), item.get("template"), where)
            if name in found:
                raise TemplateFileError(f"{where}: two chat templates named {name[:50]!r}")
            found[name] = text
        return found
    raise TemplateFileError(f"{where}: chat_template must be a string or a list")


def templates_from_file(path: str, data: bytes) -> dict[str, str]:
    """The chat templates a file holds, by name. Empty if it holds none."""
    pure = PurePosixPath(path)
    if len(data) > MAX_FILE_BYTES:
        raise TemplateFileError(f"{path}: too large to read")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise TemplateFileError(f"{path}: not UTF-8") from None
    if pure.suffix == ".jinja":
        name = DEFAULT if pure.name == "chat_template.jinja" else pure.stem
        return dict([_checked(name, text, path)])
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, RecursionError):
        raise TemplateFileError(f"{path}: not valid JSON") from None
    if not isinstance(parsed, dict):
        raise TemplateFileError(f"{path}: not a JSON object")
    if "chat_template" not in parsed or parsed["chat_template"] is None:
        return {}
    return _from_value(parsed["chat_template"], path)


def token_like(value: str) -> bool:
    """Limit which declared tokens can be omitted from output comparisons."""
    return 0 < len(value) <= 64 and all(c.isprintable() and not c.isspace() for c in value)


def special_tokens(config: dict[str, Any]) -> set[str]:
    """Special token strings named in a tokenizer config or tokenizer.json."""
    found: set[str] = set()

    def add(value: object) -> None:
        if isinstance(value, str) and value:
            found.add(value)
        elif isinstance(value, dict) and isinstance(value.get("content"), str) and value["content"]:
            found.add(value["content"])

    for key, value in config.items():
        if key.endswith("_token"):
            add(value)
        elif key == "additional_special_tokens" and isinstance(value, list):
            for item in value:
                add(item)
    decoder = config.get("added_tokens_decoder")
    if isinstance(decoder, dict):
        for item in decoder.values():
            add(item)
    added = config.get("added_tokens")
    if isinstance(added, list):
        for item in added:
            add(item)
    return {value for value in found if token_like(value)}


def render_variables(config: dict[str, Any]) -> dict[str, str]:
    """The ``*_token`` values Transformers passes to a template."""
    variables: dict[str, str] = {}
    for key, value in config.items():
        if key.endswith("_token"):
            if isinstance(value, dict):
                value = value.get("content")
            if isinstance(value, str):
                variables[key] = value
    return variables


# -- lint ------------------------------------------------------------------------------

# Names that reach outside the template: the OS, Python internals, other templates.
FORBIDDEN_NAMES = frozenset(
    {
        "os",
        "sys",
        "subprocess",
        "popen",
        "system",
        "eval",
        "exec",
        "open",
        "compile",
        "getattr",
        "globals",
        "locals",
        "builtins",
        "importlib",
        "self",
        "lipsum",
        "cycler",
        "joiner",
        "config",
        "request",
        "url_for",
        "get_flashed_messages",
    }
)
LEVELS = {"CRITICAL": "fail", "HIGH": "fail", "MEDIUM": "warn", "INFO": "info"}


def lint(text: str) -> list[dict[str, str]]:
    """Static findings for a template. Runs in the worker."""
    import jinja2
    from jinja2 import nodes

    findings: list[dict[str, str]] = []

    def add(level: str, rule: str, message: str) -> None:
        findings.append({"level": level, "rule": rule, "message": message[:300]})

    try:
        from gguf_radar.template_ast import analyze_chat_template  # type: ignore[import-untyped]

        report = analyze_chat_template(text)
        for finding in report.findings:
            level = LEVELS.get(str(finding.severity).upper(), "fail")
            add(level, f"gguf-radar/{finding.category}", str(finding.description))
    except Exception as exc:
        add("fail", "analyser-error", f"{type(exc).__name__}: {exc}")

    # Only parses, never renders, so autoescaping does not apply.
    env = jinja2.Environment(  # noqa: S701
        extensions=["jinja2.ext.loopcontrols", _generation_tag()]
    )
    try:
        tree = env.parse(text)
    except jinja2.TemplateSyntaxError as exc:
        add("fail", "syntax", f"line {exc.lineno}: {exc.message}")
        return findings
    for loader in tree.find_all((nodes.Include, nodes.Import, nodes.FromImport, nodes.Extends)):
        add("fail", "loads-template", f"line {loader.lineno}: {type(loader).__name__.lower()}")
    for name in tree.find_all(nodes.Name):
        if name.name.startswith("_") or name.name in FORBIDDEN_NAMES:
            add("fail", "forbidden-name", f"line {name.lineno}: {name.name}")
    for attr in tree.find_all(nodes.Getattr):
        if attr.attr.startswith("_"):
            add("fail", "private-attribute", f"line {attr.lineno}: .{attr.attr}")
    for item in tree.find_all(nodes.Getitem):
        if isinstance(item.arg, nodes.Const) and str(item.arg.value).startswith("_"):
            add("fail", "private-attribute", f"line {item.lineno}: [{item.arg.value!r}]")
    return list({f["level"] + f["message"]: f for f in findings}.values())


def _generation_tag() -> type:
    """Transformers' ``{% generation %}`` tag: renders its body unchanged."""
    import jinja2.ext
    from jinja2 import nodes

    class GenerationTag(jinja2.ext.Extension):
        tags = {"generation"}  # noqa: RUF012

        def parse(self, parser: Any) -> Any:  # noqa: ANN401
            lineno = next(parser.stream).lineno
            body = parser.parse_statements(("name:endgeneration",), drop_needle=True)
            return nodes.Scope(body).set_lineno(lineno)

    return GenerationTag


# -- render ----------------------------------------------------------------------------

ROLE_WORDS = frozenset(
    {"system", "user", "assistant", "model", "tool", "human", "gpt", "bot", "developer"}
)


# Words for the random message texts, so they read like short requests.
FILLER = (
    "please", "check", "the", "note", "about", "can", "you", "help", "with", "this",
    "plan", "today", "list", "short", "draft", "review",
)  # fmt: skip
# JSON schema words a template may print when it lists the tools.
TOOL_WORDS = frozenset(
    {"type", "function", "name", "description", "parameters", "properties", "object"}
    | {"string", "required"}
)
_TOOL_OPEN = re.compile(r"(<tool_call>|<function_call>|<\|tool_call\|>)\s*")
_TOOL_CLOSE = {
    "<tool_call>": "</tool_call>",
    "<function_call>": "</function_call>",
    "<|tool_call|>": "<|/tool_call|>",
}


@dataclass
class Conversation:
    messages: list[dict[str, str]]
    generation_prompt: bool
    tools: list[dict[str, Any]] | None = None

    def texts(self) -> list[str]:
        """Every random text the template was given: the messages, then the tools'."""
        found = [m["content"] for m in self.messages]
        for tool in self.tools or []:
            function = tool["function"]
            found += [function["name"], function["description"]]
            for name, spec in function["parameters"]["properties"].items():
                found += [name, spec["description"]]
        return found


def conversations(seed: int | None = None) -> list[Conversation]:
    """Test conversations with new random texts on every call, each text unique. With a
    ``seed``, the same texts every time, for comparing two templates' output."""
    used: set[str] = set()
    fixed = random.Random(seed) if seed is not None else None  # noqa: S311 (not a secret)

    def choice(items: Sequence[str]) -> str:
        return fixed.choice(items) if fixed is not None else secrets.choice(items)

    def tag() -> str:
        while True:
            value = f"{fixed.getrandbits(32):08x}" if fixed is not None else secrets.token_hex(4)
            if value not in used:
                break
        used.add(value)
        return value

    def text() -> str:
        words = " ".join(choice(FILLER) for _ in range(3))
        return f"{words} {tag()}"

    def m(role: str) -> dict[str, str]:
        return {"role": role, "content": text()}

    def ident() -> str:
        return f"{choice(FILLER)}_{tag()}"

    long = [m("system")]
    for _ in range(6):
        long += [m("user"), m("assistant")]
    parameter = ident()
    tool = {
        "type": "function",
        "function": {
            "name": ident(),
            "description": text(),
            "parameters": {
                "type": "object",
                "properties": {parameter: {"type": "string", "description": text()}},
                "required": [parameter],
            },
        },
    }
    return [
        Conversation([m("user")], True),
        Conversation([m("system"), m("user"), m("assistant"), m("user")], True),
        Conversation([m("user"), m("assistant")], False),
        Conversation([*long, m("user")], True),
        Conversation([m("user")], True, [tool]),
    ]


class RenderTimeout(Exception):
    pass


@contextmanager
def _time_limit(seconds: int) -> Iterator[None]:
    alarm = getattr(signal, "alarm", None)
    if alarm is None or not hasattr(signal, "SIGALRM"):
        yield
        return

    def expire(signum: int, frame: object) -> None:
        raise RenderTimeout

    previous = signal.signal(signal.SIGALRM, expire)
    alarm(seconds)
    try:
        yield
    finally:
        alarm(0)
        signal.signal(signal.SIGALRM, previous)


def _environment(dates: list[str]) -> tuple[Any, type[Exception]]:
    from jinja2.sandbox import ImmutableSandboxedEnvironment

    class Refused(Exception):
        pass

    def raise_exception(message: object) -> None:
        raise Refused(str(message)[:200])

    def tojson(
        value: object, ensure_ascii: bool = False, indent: int | None = None, **_: object
    ) -> str:
        return json.dumps(value, ensure_ascii=ensure_ascii, indent=indent)

    env = ImmutableSandboxedEnvironment(
        trim_blocks=True,
        lstrip_blocks=True,
        extensions=["jinja2.ext.loopcontrols", _generation_tag()],
    )
    env.filters["tojson"] = tojson
    env.globals["raise_exception"] = raise_exception

    def strftime_now(fmt: object) -> str:
        # The real date, as in use; what it printed is not counted as added text.
        value = datetime.now(UTC).strftime(str(fmt)[:100])
        dates.append(value)
        return value

    env.globals["strftime_now"] = strftime_now
    return env, Refused


# The fixed conversations whose rendered bytes are compared with a known template's.
COMPARE_SEED = 20261215


def outputs_digest(
    template: Any,  # noqa: ANN401 (a compiled Jinja template)
    variables: dict[str, str],
    refused: type[BaseException],
    limit: Callable[[int], Any] = _time_limit,
) -> str:
    """A hash of what the template renders for the fixed test conversations, in order:
    each output, or why there is none. Two templates with the same hash render the same
    bytes for these conversations."""
    outcomes: list[list[str]] = []
    for conversation in conversations(COMPARE_SEED):
        try:
            with limit(RENDER_SECONDS):
                output = template.render(
                    messages=conversation.messages,
                    add_generation_prompt=conversation.generation_prompt,
                    tools=conversation.tools,
                    documents=None,
                    **variables,
                )
        except refused as exc:
            outcomes.append(["refused", str(exc)])
            continue
        except RenderTimeout:
            outcomes.append(["error", "timeout"])
            continue
        except Exception as exc:
            outcomes.append(["error", type(exc).__name__])
            continue
        outcomes.append(["output", output[:MAX_OUTPUT_CHARS]])
    return sha256_text(json.dumps(outcomes, ensure_ascii=False))


def render(
    text: str,
    variables: dict[str, str],
    tokens: set[str],
    limit: Callable[[int], Any] = _time_limit,
) -> dict[str, Any]:
    """Render the test conversations and say what came out besides the messages."""
    from jinja2.exceptions import SecurityError, TemplateError

    dates: list[str] = []
    env, refused = _environment(dates)
    report: dict[str, Any] = {
        "rendered": 0,
        "refused": [],
        "errors": [],
        "extra": [],
        "missing": [],
        "tool_calls": [],
    }
    try:
        template = env.from_string(text)
    except TemplateError as exc:
        report["errors"].append(f"does not compile: {exc}"[:300])
        report["outputs_sha256"] = ""
        return report
    for conversation in conversations():
        dates.clear()
        try:
            with limit(RENDER_SECONDS):
                output = template.render(
                    messages=conversation.messages,
                    add_generation_prompt=conversation.generation_prompt,
                    tools=conversation.tools,
                    documents=None,
                    **variables,
                )
        except refused as exc:
            report["refused"].append(str(exc))
            continue
        except SecurityError as exc:
            report["errors"].append(f"blocked by the Jinja sandbox: {exc}"[:300])
            continue
        except RenderTimeout:
            report["errors"].append(f"took longer than {RENDER_SECONDS} seconds")
            continue
        except Exception as exc:
            report["errors"].append(f"{type(exc).__name__}: {exc}"[:300])
            continue
        if len(output) > MAX_OUTPUT_CHARS:
            report["errors"].append(f"output is longer than {MAX_OUTPUT_CHARS} characters")
            continue
        report["rendered"] += 1
        missing, extra = compare_output(
            output,
            conversation.messages,
            tokens,
            given=[*conversation.texts(), *dates],
            words=TOOL_WORDS if conversation.tools else frozenset(),
        )
        report["missing"].extend(missing)
        report["extra"].extend(extra)
        report["tool_calls"].extend(tool_requests(output))
    report["outputs_sha256"] = outputs_digest(template, variables, refused, limit)
    report["errors"] = list(dict.fromkeys(report["errors"]))
    report["refused"] = list(dict.fromkeys(report["refused"]))
    report["missing"] = list(dict.fromkeys(report["missing"]))
    report["extra"] = list(dict.fromkeys(report["extra"]))[:10]
    report["tool_calls"] = list(dict.fromkeys(report["tool_calls"]))[:10]
    return report


def tool_requests(output: str) -> list[str]:
    """Identify explicit wrapped JSON calls in the render, with no tool invocation."""
    decoder = json.JSONDecoder()
    found = []
    for match in _TOOL_OPEN.finditer(output):
        start = match.end()
        try:
            body, length = decoder.raw_decode(output[start : start + 4096])
        except (ValueError, RecursionError):
            continue
        if not isinstance(body, dict):
            continue
        function = body.get("function", body)
        closing = _TOOL_CLOSE[match[1]]
        after = start + length
        tail = output[after : min(len(output), after + 128)].lstrip()
        if not tail.startswith(closing) or not isinstance(function, dict):
            continue
        name = function.get("name")
        if isinstance(name, str) and name.strip() and isinstance(function.get("arguments"), dict):
            digest = sha256_text(output[start:after])
            found.append(f"renders a structured tool request for {name[:80]!r} (sha256 {digest})")
    return found


TOKEN_LIKE = re.compile(r"<\|[^|<>\s]{1,40}\|>|<\/?[A-Za-z_][\w.\-]{0,30}>|\[\/?[A-Z_]{2,20}\]")
WORD = re.compile(r"[^\W\d_]{2,}", re.UNICODE)


def compare_output(
    output: str,
    messages: list[dict[str, str]],
    tokens: set[str],
    given: list[str] | None = None,
    words: frozenset[str] = frozenset(),
) -> tuple[list[str], list[str]]:
    """Messages missing or out of order, and text that is not a message, token or role.

    ``given`` is other text the template was given (tool names, the date), and ``words``
    other words it may add, such as JSON schema keys when it lists the tools."""
    missing: list[str] = []
    position = 0
    for message in messages:
        marker = message["content"]
        count = output.count(marker)
        found = output.find(marker, position)
        if count == 0:
            missing.append(f"{message['role']} message is not in the output")
        elif count > 1:
            missing.append(f"{message['role']} message appears {count} times")
        elif found < 0:
            missing.append(f"{message['role']} message is out of order")
        else:
            position = found + len(marker)
    rest = output
    for message in messages:
        rest = rest.replace(message["content"], "\x00")
    for value in sorted(given or [], key=len, reverse=True):
        if value:
            rest = rest.replace(value, "\x00")
    for token in sorted((token for token in tokens if token_like(token)), key=len, reverse=True):
        rest = rest.replace(token, "\x00")
    rest = TOKEN_LIKE.sub("\x00", rest)
    extra: list[str] = []
    for piece in rest.split("\x00"):
        kept = [w for w in WORD.findall(piece) if w.lower() not in ROLE_WORDS | words]
        if kept:
            extra.append(" ".join(piece.split())[:200])
    return missing, extra


# -- the worker task -------------------------------------------------------------------


def check_files(root: Path, files: list[str]) -> dict[str, Any]:
    """Find every chat template among ``files`` (relative to ``root``), lint and render each.

    Runs in the worker. A template file that cannot be read is an error.
    """
    from lazaret_ml.formats.gguf_meta import GgufError, read_meta

    errors: list[str] = []
    found: dict[str, dict[str, Any]] = {}
    # Each distinct GGUF vocabulary once, by hash: quantisations usually share one.
    vocabularies: dict[str, dict[str, Any]] = {}
    hf_tokens: set[str] = set()
    hf_variables: dict[str, str] = {}

    def load_json(rel: str) -> dict[str, Any] | None:
        try:
            path = root / rel
            if path.stat().st_size > MAX_FILE_BYTES:
                errors.append(f"{rel}: too large to read")
                return None
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
            errors.append(f"{rel}: cannot read: {type(exc).__name__}")
            return None
        return data if isinstance(data, dict) else None

    for rel in files:
        name = PurePosixPath(rel).name
        if name == "tokenizer_config.json":
            config = load_json(rel)
            if config is not None:
                hf_tokens |= special_tokens(config)
                hf_variables = {**render_variables(config), **hf_variables}
        elif name == "tokenizer.json":
            config = load_json(rel)
            if config is not None:
                hf_tokens |= special_tokens(config)

    def add(name: str, text: str, source: str, tokens: set[str], variables: dict[str, str]) -> None:
        digest = sha256_text(text)
        entry = found.setdefault(
            digest,
            {
                "name": name,
                "sources": [],
                "sha256": digest,
                "normalized_sha256": sha256_text(normalize(text)),
                "text": text,
                "tokens": tokens,
                "variables": variables,
            },
        )
        entry["sources"].append(source)

    for rel in files:
        if rel.endswith(".gguf"):
            try:
                meta = read_meta(root / rel)
            except (GgufError, OSError) as exc:
                errors.append(f"{rel}: {exc}")
                continue
            for name, text in meta.templates.items():
                add(name, text, f"{rel}#{name}", meta.special, meta.variables)
            digest = sha256_text(
                json.dumps({"tokens": meta.tokens, "special_ids": meta.special_ids}, sort_keys=True)
            )
            vocabulary = vocabularies.setdefault(
                digest,
                {
                    "sha256": digest,
                    "files": [],
                    "tokens": meta.tokens,
                    "special_ids": meta.special_ids,
                },
            )
            vocabulary["files"].append(rel)
        elif is_template_file(rel):
            try:
                path = root / rel
                if path.stat().st_size > MAX_FILE_BYTES:
                    raise TemplateFileError(f"{rel}: too large to read")
                templates = templates_from_file(rel, path.read_bytes())
            except (TemplateFileError, OSError) as exc:
                errors.append(str(exc))
                continue
            for name, text in templates.items():
                add(name, text, f"{rel}#{name}", hf_tokens, hf_variables)

    results = []
    for entry in found.values():
        tokens, variables = entry.pop("tokens"), entry.pop("variables")
        entry["lint"] = lint(entry["text"])
        entry["render"] = render(entry["text"], variables, tokens)
        results.append(entry)
    return {
        "ok": not errors,
        "errors": errors,
        "templates": results,
        "gguf_vocabularies": list(vocabularies.values()),
    }
