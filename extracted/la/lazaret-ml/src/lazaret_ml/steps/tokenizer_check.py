"""The ``tokenizer`` check of step 4: is the tokenizer the one the weights were trained with?

A tokenizer is data, not code, but changing it changes what the model reads and writes:
remap ``" yes"`` to the id of ``" no"``, add a rule that rewrites a URL before the model
sees it, or a decoder rule that rewrites its answers. The tokenizer files are JSON (and
text), read here as data with a size cap; nothing is run. SentencePiece
``tokenizer.model`` and Kimi's ``tiktoken.model`` are only compared by digest.

Each folder with tokenizer files is read and, when the model has a trusted base (one the
model card or a PEFT adapter names, pinned at resolve and trusted by policy), compared
with the base's tokenizer in the same folder. An untrusted base is never compared with:
the uploader chose it, so it could carry the same changes.

- Fails: a token both have under different ids. A fine-tune may add tokens; it never
  moves existing ones, since the embedding rows would no longer match.
- Warnings: a ``Replace`` rule (normalizer, pre-tokenizer or decoder) that does more than
  swap whitespace and is not in the base; invisible characters in an added or special
  token; one id given to two different tokens across the files; a special token that is
  in no vocabulary; tokens of the base that are gone; merges or tokenizer settings that
  differ from the base; an opaque tokenizer file that differs from the base's.
  Special tokens that changed, except as below.
- Notes: tokens added on top of the base, and an end or padding token moved to a token
  the base already has under the same id (what a chat fine-tune usually does), a different
  ``additional_special_tokens`` list when every token that differs is an added token of
  both under the same id, and a rewrite rule the model type is known for
  (:data:`KNOWN_REWRITES`).

Merge rules are compared as pairs, since newer files write them as lists and older ones as
strings, and a BPE setting written out with its default value equals one left out.

``generation_config.json`` (and the same keys in ``config.json``) can suppress tokens or
force the last one, which changes answers without touching a weight. A ``suppress_tokens``,
``begin_suppress_tokens`` or ``forced_eos_token_id`` that is neither the trusted base's nor
usual for the model type (:data:`GENERATION_DEFAULTS`) is a warning.

A base that cannot be read because of setup (Hub unreachable, no access) fails the check.

GGUF files carry their own vocabulary (``tokenizer.ggml.tokens``), read in the sandbox
with the chat templates. The ``gguf-tokenizer`` check compares it id by id with a trusted
base's tokenizer and with the repo's own tokenizer files, if any. A token under a different
id fails; base tokens missing from the GGUF are a warning, and so is a vocabulary with no
trusted base to compare with. Extra tokens past the end (llama.cpp pads some) are a note.
The special-token ids (``bos``/``eos``/``unk``/``pad``) are also resolved against the
vocabulary and compared: an id that points outside it, or that designates a different token
than the reference tokenizer gives that special, is a warning, since a template can match
the base byte for byte while a special id is moved onto a planted token.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from lazaret_ml.hub.client import HubClient, HubError, RepoFile
from lazaret_ml.runs import Reason, RunState, Status
from lazaret_ml.steps.download import _Outcome
from lazaret_ml.worker.templates import token_like

JSON_FILES = ("tokenizer.json", "tokenizer_config.json", "special_tokens_map.json")
OTHER_FILES = ("added_tokens.json", "vocab.json", "merges.txt", "vocab.txt")
OPAQUE_FILES = ("tokenizer.model", "tiktoken.model")
TOKENIZER_FILES = frozenset((*JSON_FILES, *OTHER_FILES, *OPAQUE_FILES))
GENERATION_FILES = ("generation_config.json", "config.json")
GENERATION_KEYS = ("suppress_tokens", "begin_suppress_tokens", "forced_eos_token_id")
# Model types that set these keys by design: Whisper suppresses non-speech tokens, and
# translation and summarization models end on a fixed token.
GENERATION_DEFAULTS: dict[str, frozenset[str]] = {
    "whisper": frozenset({"suppress_tokens", "begin_suppress_tokens"}),
    **dict.fromkeys(
        ("bart", "blenderbot", "m2m_100", "marian", "mbart", "pegasus", "plbart"),
        frozenset({"forced_eos_token_id"}),
    ),
}
MAX_FILE = 64 * 1024 * 1024
SHOWN = 3
COMPONENTS = ("normalizer", "pre_tokenizer", "post_processor", "decoder")
SPECIAL_KEYS = (
    "bos_token",
    "eos_token",
    "unk_token",
    "pad_token",
    "sep_token",
    "cls_token",
    "mask_token",
)
# Characters a Replace rule may swap without a warning: whitespace and SentencePiece's ▁.
_SPACES = frozenset(" \t\n\r▁")
_ALLOWED_CONTROL = frozenset("\t\n\r")
_REPEATS = frozenset("{},0123456789+*?")
# BPE settings newer tokenizers versions write out and older ones leave out. Only the
# default value is dropped before a comparison.
_BPE_DEFAULTS = {"byte_fallback": False, "ignore_merges": False}
# Replace rules a model type has by design. SigLIP was trained on text without punctuation:
# this is the rule in Google's own checkpoints.
KNOWN_REWRITES: dict[str, frozenset[tuple[str, str, str, str]]] = {
    "siglip": frozenset(
        {
            (
                "normalizer",
                "regex",
                r"""[!"\#\$%\&'\(\)\*\+,\-\.:;=\?@\[\\\]\^_`\{\|\}\~]""",
                "",
            )
        }
    )
}


class TokenizerError(ValueError):
    pass


@dataclass
class Tokenizer:
    """What the files in one folder say. ``ids`` is token -> id over every source."""

    folder: str
    sources: list[str] = field(default_factory=list)
    ids: dict[str, int] = field(default_factory=dict)
    # id -> every token any file gives it, to find an id given to two tokens.
    by_id: dict[int, set[str]] = field(default_factory=lambda: defaultdict(set))
    added: dict[str, int] = field(default_factory=dict)
    merges: str = ""  # sha256 of the merge rules
    settings: dict[str, str] = field(default_factory=dict)  # component -> canonical JSON
    # (component, pattern kind, pattern, replacement) for every Replace rule.
    rewrites: list[tuple[str, str, str, str]] = field(default_factory=list)
    specials: dict[str, str] = field(default_factory=dict)
    extra_specials: set[str] = field(default_factory=set)  # additional_special_tokens
    opaque: dict[str, str] = field(default_factory=dict)  # tokenizer file -> sha256

    def add(self, token: str, token_id: int, *, added: bool = False) -> None:
        self.ids.setdefault(token, token_id)
        self.by_id[token_id].add(token)
        if added:
            self.added.setdefault(token, token_id)


def tokenizer_folders(paths: list[str]) -> dict[str, list[str]]:
    """folder -> the tokenizer files in it."""
    folders: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        pure = PurePosixPath(path)
        if pure.name in TOKENIZER_FILES:
            folders[str(pure.parent) if str(pure.parent) != "." else ""].append(path)
    return dict(folders)


def _canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _json(name: str, data: bytes) -> Any:  # noqa: ANN401
    try:
        return json.loads(data)
    except (ValueError, RecursionError) as exc:
        raise TokenizerError(f"{name} is not valid JSON: {str(exc)[:80]}") from None


def _token_text(value: object) -> str | None:
    """A special token as tokenizer_config.json writes it: a string or {"content": ...}."""
    if isinstance(value, str):
        return value
    content = value.get("content") if isinstance(value, dict) else None
    return content if isinstance(content, str) else None


def _rewrites(component: str, node: object, found: list[tuple[str, str, str, str]]) -> None:
    """Every Replace rule inside a component, however deeply nested in Sequences."""
    if isinstance(node, list):
        for item in node:
            _rewrites(component, item, found)
    elif isinstance(node, dict):
        if node.get("type") == "Replace":
            pattern = node.get("pattern")
            kind, value = "pattern", _canonical(pattern)
            if isinstance(pattern, dict) and len(pattern) == 1:
                key, raw = next(iter(pattern.items()))
                kind, value = str(key).lower(), str(raw)
            found.append((component, kind, value, str(node.get("content", ""))))
        for value in node.values():
            _rewrites(component, value, found)


def read_tokenizer(
    folder: str, files: dict[str, bytes], digests: dict[str, str] | None = None
) -> Tokenizer:
    """Read the tokenizer files of one folder, given as file name -> bytes.

    ``digests`` gives the sha256 of opaque tokenizer files
    without their bytes.
    """
    tok = Tokenizer(folder, sources=sorted({*files, *(digests or {})}))
    tok.opaque.update(digests or {})
    if "tokenizer.json" in files:
        _read_tokenizer_json(tok, _json("tokenizer.json", files["tokenizer.json"]))
    else:
        if "vocab.json" in files:
            vocab = _json("vocab.json", files["vocab.json"])
            if not isinstance(vocab, dict):
                raise TokenizerError("vocab.json is not a JSON object")
            for token, token_id in vocab.items():
                if isinstance(token_id, int):
                    tok.add(token, token_id)
        elif "vocab.txt" in files:
            lines = files["vocab.txt"].decode("utf-8", errors="replace").split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            for token_id, token in enumerate(lines):
                tok.add(token.rstrip("\r"), token_id)
        if "merges.txt" in files:
            tok.merges = hashlib.sha256(files["merges.txt"]).hexdigest()
    if "added_tokens.json" in files:
        added = _json("added_tokens.json", files["added_tokens.json"])
        if isinstance(added, dict):
            for token, token_id in added.items():
                if isinstance(token_id, int):
                    tok.add(token, token_id, added=True)
    for name in ("special_tokens_map.json", "tokenizer_config.json"):
        if name in files:
            _read_config(tok, name, _json(name, files[name]))
    for name in OPAQUE_FILES:
        if name in files:
            tok.opaque[name] = hashlib.sha256(files[name]).hexdigest()
    return tok


def _merge_pairs(merges: object) -> object:
    """Merge rules as pairs. Older files write a pair as one string with a space between the
    two pieces, newer ones as a list. A string that is not exactly two pieces stays as it is."""
    if not isinstance(merges, list):
        return merges
    return [parts if isinstance(m, str) and len(parts := m.split(" ")) == 2 else m for m in merges]


def _read_tokenizer_json(tok: Tokenizer, data: object) -> None:
    if not isinstance(data, dict) or not isinstance(data.get("model"), dict):
        raise TokenizerError("tokenizer.json has no model")
    model = data["model"]
    vocab = model.get("vocab")
    if isinstance(vocab, dict):
        for token, token_id in vocab.items():
            if isinstance(token_id, int):
                tok.add(token, token_id)
    elif isinstance(vocab, list):  # Unigram: [piece, score] in id order
        for token_id, entry in enumerate(vocab):
            if isinstance(entry, list) and entry and isinstance(entry[0], str):
                tok.add(entry[0], token_id)
    elif vocab is not None:
        raise TokenizerError("tokenizer.json has a vocabulary Lazaret cannot read")
    if model.get("merges"):
        tok.merges = hashlib.sha256(_canonical(_merge_pairs(model["merges"])).encode()).hexdigest()
    settings = {
        k: v
        for k, v in model.items()
        if k not in {"vocab", "merges"}
        and not (model.get("type") == "BPE" and k in _BPE_DEFAULTS and v is _BPE_DEFAULTS[k])
    }
    tok.settings["model"] = _canonical(settings)
    for name in COMPONENTS:
        tok.settings[name] = _canonical(data.get(name))
        if name != "post_processor":
            _rewrites(name, data.get(name), tok.rewrites)
    for entry in data.get("added_tokens") or []:
        content = entry.get("content") if isinstance(entry, dict) else None
        token_id = entry.get("id") if isinstance(entry, dict) else None
        if isinstance(content, str) and isinstance(token_id, int):
            tok.add(content, token_id, added=True)


def _read_config(tok: Tokenizer, name: str, data: object) -> None:
    if not isinstance(data, dict):
        raise TokenizerError(f"{name} is not a JSON object")
    for key in SPECIAL_KEYS:
        text = _token_text(data.get(key))
        if text is not None:
            tok.specials.setdefault(key, text)
    extra = data.get("additional_special_tokens")
    if isinstance(extra, list):
        for index, value in enumerate(extra):
            text = _token_text(value)
            if text is not None:
                tok.specials.setdefault(f"additional_special_tokens[{index}]", text)
                tok.extra_specials.add(text)
    decoder = data.get("added_tokens_decoder")
    if isinstance(decoder, dict):
        for key, value in decoder.items():
            text = _token_text(value)
            if text is not None and str(key).isdigit():
                tok.add(text, int(key), added=True)


def _invisible(text: str) -> bool:
    return any(
        unicodedata.category(ch) == "Cf"
        or (unicodedata.category(ch) == "Cc" and ch not in _ALLOWED_CONTROL)
        for ch in text
    )


def _whitespace_swap(kind: str, pattern: str, content: str) -> bool:
    """A rule that only swaps or collapses whitespace, such as ``' {2,}'`` to ``' '``."""
    if not set(content) <= _SPACES:
        return False
    if kind == "string":
        return set(pattern) <= _SPACES
    if kind == "regex":
        return set(pattern.replace("\\s", " ")) <= _SPACES | _REPEATS
    return False


def _examples(items: list[str]) -> str:
    more = f" (+{len(items) - SHOWN} more)" if len(items) > SHOWN else ""
    return ", ".join(items[:SHOWN]) + more


@dataclass
class Findings:
    fails: list[str] = field(default_factory=list)
    warns: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def judge(
    tok: Tokenizer, base: Tokenizer | None, base_name: str = "", model_type: str = ""
) -> Findings:
    """What is wrong with one folder's tokenizer, alone and next to its base."""
    out = Findings()
    where = f"{tok.folder}/" if tok.folder else ""
    base_rewrites = set(base.rewrites) if base else set()
    known = KNOWN_REWRITES.get(model_type, frozenset())
    for rule in tok.rewrites:
        component, kind, pattern, content = rule
        if rule in base_rewrites or _whitespace_swap(kind, pattern, content):
            continue
        if rule in known:
            out.notes.append(f"{where}{component} rewrite usual for {model_type}")
            continue
        out.warns.append(f"{where}{component} rewrites {kind} {pattern!r} to {content!r}")
    hidden = [repr(t) for t in tok.added if _invisible(t)]
    hidden += [f"{k} {v!r}" for k, v in tok.specials.items() if _invisible(v)]
    unusual = [f"{k}={v!r}" for k, v in tok.specials.items() if not token_like(v)]
    if unusual:
        out.warns.append(f"{where}unusual special token text: {_examples(unusual)}")
    if hidden:
        out.warns.append(f"{where}invisible characters in token(s): {_examples(hidden)}")
    clashes = [
        f"{i}: {' / '.join(sorted(map(repr, t)))}" for i, t in tok.by_id.items() if len(t) > 1
    ]
    if clashes:
        out.warns.append(f"{where}id(s) given to two tokens: {_examples(sorted(clashes))}")
    if tok.ids:
        missing = [f"{k} {v!r}" for k, v in tok.specials.items() if v not in tok.ids]
        if missing:
            out.warns.append(f"{where}special token(s) not in the vocabulary: {_examples(missing)}")
    if base is None:
        if tok.opaque and "tokenizer.json" not in tok.sources:
            for name in sorted(tok.opaque):
                out.warns.append(f"{where}{name} is not read and there is no base to compare")
        return out

    moved = [
        f"{t!r} {base.ids[t]}->{i}"
        for t, i in tok.ids.items()
        if t in base.ids and base.ids[t] != i
    ]
    if moved:
        out.fails.append(f"{where}{len(moved)} token(s) moved to other ids: {_examples(moved)}")
    gone = [repr(t) for t in base.ids if t not in tok.ids]
    if gone and tok.ids:
        out.warns.append(f"{where}{len(gone)} token(s) of {base_name} are gone: {_examples(gone)}")
    if base.merges and tok.merges and base.merges != tok.merges:
        out.warns.append(f"{where}merge rules differ from {base_name}")
    changed = [n for n, v in tok.settings.items() if n in base.settings and base.settings[n] != v]
    if changed:
        out.warns.append(f"{where}{', '.join(changed)} differ from {base_name}")
    for name, digest in tok.opaque.items():
        if base.opaque.get(name) not in {None, digest}:
            out.warns.append(f"{where}{name} differs from {base_name} and is not read")
        elif name not in base.opaque and "tokenizer.json" not in tok.sources:
            out.warns.append(f"{where}{name} is not read and {base_name} has none to compare")
    new = [repr(t) for t in tok.ids if t not in base.ids]
    if new:
        out.notes.append(f"{where}{len(new)} token(s) added: {_examples(new)}")
    specials: list[str] = []
    routine: list[str] = []
    for k in sorted(base.specials.keys() | tok.specials.keys()):
        before, after = base.specials.get(k), tok.specials.get(k)
        if before == after or k.startswith("additional_special_tokens["):
            continue
        line = f"{k} {before!r}->{after!r}"
        (routine if _routine_special(k, after, tok, base) else specials).append(line)
    # The additional tokens are a list, and their order means nothing.
    relisted: list[str] = []
    for token in sorted(base.extra_specials ^ tok.extra_specials):
        gained = token in tok.extra_specials
        line = f"additional_special_tokens {'+' if gained else '-'}{token!r}"
        (relisted if _still_added(token, tok, base) else specials).append(line)
    if relisted:
        out.notes.append(
            f"{where}additional special tokens listed differently, all added tokens of both "
            f"tokenizers at the same ids: {_examples(relisted)}"
        )
    if specials:
        out.warns.append(f"{where}special tokens changed: {_examples(specials)}")
    if routine:
        out.notes.append(
            f"{where}end or padding token changed to one the base already has, at the same "
            f"id (usual for a chat model): {_examples(routine)}"
        )
    return out


# Special tokens an instruct or chat fine-tune usually repoints: the end of a turn becomes
# the end of generation, and padding follows.
ROUTINE_SPECIALS = frozenset({"eos_token", "pad_token"})


def _routine_special(key: str, token: str | None, tok: Tokenizer, base: Tokenizer) -> bool:
    """An end or padding token moved to a token the base vocabulary already has under the
    same id. A new token, or one under another id, stays a warning."""
    return (
        key in ROUTINE_SPECIALS
        and token is not None
        and token in base.ids
        and tok.ids.get(token, base.ids[token]) == base.ids[token]
    )


def _still_added(token: str, tok: Tokenizer, base: Tokenizer) -> bool:
    """Whether both tokenizers have this added token under the same id. Then the list in
    the config only repeats it, and dropping or listing it changes no id."""
    return token in tok.added and tok.added[token] == base.added.get(token)


def _base_candidates(run: RunState) -> list[tuple[str, str]]:
    """(repo, commit) for each trusted base to compare with: pinned adapter bases first."""
    return run.source.trusted_bases()


def _untrusted(run: RunState) -> list[str]:
    names = [b.repo_id for b in run.source.adapter_bases if not b.trusted]
    names += [b.repo_id or b.named for b in run.source.bases if not b.trusted]
    return sorted(set(names))


def _base_files(
    hub: HubClient, repo: str, commit: str, files: list[RepoFile], ours: dict[str, bytes]
) -> tuple[dict[str, bytes], dict[str, str]]:
    """The bytes of a base's tokenizer files in one folder, and digests of opaque files.

    An LFS file whose sha256 matches our own copy is not fetched again, and
    opaque tokenizer files are only compared by their sha256.
    """
    data: dict[str, bytes] = {}
    digests: dict[str, str] = {}
    for file in files:
        name = PurePosixPath(file.path).name
        mine = ours.get(name)
        if name in OPAQUE_FILES and file.sha256:
            digests[name] = file.sha256
        elif file.sha256 and mine is not None and hashlib.sha256(mine).hexdigest() == file.sha256:
            data[name] = mine
        else:
            raw = hub.fetch_small(repo, commit, file.path, MAX_FILE, lfs_sha256=file.sha256)
            if name in OPAQUE_FILES:
                digests[name] = hashlib.sha256(raw).hexdigest()
            else:
                data[name] = raw
    return data, digests


def _base_tokenizers(
    run: RunState, hub: HubClient, ours: dict[str, dict[str, bytes]]
) -> tuple[dict[str, list[tuple[str, Tokenizer]]], list[str], list[str]]:
    """folder -> [(name, tokenizer)] of the bases; setup problems; other notes."""
    found: dict[str, list[tuple[str, Tokenizer]]] = defaultdict(list)
    setup: list[str] = []
    notes: list[str] = []
    notes += [f"base {name} is not trusted by policy, not compared" for name in _untrusted(run)]
    for repo, revision in _base_candidates(run):
        try:
            info = hub.model_info(repo, revision)
            name = f"{info.repo_id}@{info.commit[:12]}"
            by_path = {f.path: f for f in info.files if f.size <= MAX_FILE}
            for folder, paths in tokenizer_folders(list(by_path)).items():
                if folder not in ours:
                    continue
                files = [by_path[p] for p in paths]
                data, digests = _base_files(hub, info.repo_id, info.commit, files, ours[folder])
                found[folder].append((name, read_tokenizer(folder, data, digests)))
        except HubError as exc:
            if exc.kind == "not_found":
                notes.append(f"base {repo} is not on the Hub, not compared")
            else:
                setup.append(f"setup: cannot read the base {repo}: {exc}")
        except TokenizerError as exc:
            notes.append(f"base {repo}: {exc}, not compared")
    return found, setup, notes


def _generation_settings(data: object) -> dict[str, object]:
    if not isinstance(data, dict):
        return {}
    return {k: data[k] for k in GENERATION_KEYS if data.get(k) not in (None, [])}


def check_generation(
    run: RunState, hub: HubClient, quarantine: Path
) -> tuple[list[str], list[str]]:
    """Generation settings that suppress or force tokens, and setup problems. Raises
    TokenizerError for a file that is not JSON."""
    found: dict[str, dict[str, object]] = {}
    model_type = ""
    for file in run.files:
        pure = PurePosixPath(file.path)
        if pure.name not in GENERATION_FILES or not file.downloaded or file.left_out:
            continue
        try:
            with (quarantine / "files" / file.path).open("rb") as handle:
                raw = handle.read(MAX_FILE + 1)
        except OSError as exc:
            raise TokenizerError(f"cannot read {file.path}: {exc.strerror}") from None
        if len(raw) > MAX_FILE:
            raise TokenizerError(f"{file.path} is larger than {MAX_FILE} bytes")
        data = _json(file.path, raw)
        if file.path == "config.json" and isinstance(data, dict):
            model_type = str(data.get("model_type", ""))
        settings = _generation_settings(data)
        if settings:
            found[file.path] = settings
    usual = GENERATION_DEFAULTS.get(model_type, frozenset())
    odd = {p: {k: v for k, v in s.items() if k not in usual} for p, s in found.items()}
    odd = {p: s for p, s in odd.items() if s}
    if not odd:
        return [], []
    setup: list[str] = []
    for repo, commit in _base_candidates(run):
        try:
            theirs = {f.path: f for f in hub.model_info(repo, commit).files}
            for path, settings in odd.items():
                if path not in theirs or theirs[path].size > MAX_FILE:
                    continue
                raw = hub.fetch_small(repo, commit, path, MAX_FILE)
                base = _generation_settings(_json(f"{repo}/{path}", raw))
                odd[path] = {k: v for k, v in settings.items() if base.get(k) != v}
        except HubError as exc:
            if exc.kind != "not_found":
                setup.append(f"setup: cannot read the base {repo}: {exc}")
        except TokenizerError:
            continue  # an unreadable base clears nothing
    return [
        f"{path}: {key} is {_canonical(value)[:80]}, not a default for this model"
        for path, settings in sorted(odd.items())
        for key, value in settings.items()
    ], setup


def _model_type(paths: list[str], quarantine: Path) -> str:
    """The root config's model type, or nothing if it cannot be read (then nothing is
    treated as usual for the model)."""
    if "config.json" not in paths:
        return ""
    try:
        with (quarantine / "files/config.json").open("rb") as handle:
            data = _json("config.json", handle.read(MAX_FILE))
    except (OSError, TokenizerError):
        return ""
    return str(data.get("model_type", "")) if isinstance(data, dict) else ""


def check_tokenizer(run: RunState, hub: HubClient, quarantine: Path) -> _Outcome:
    try:
        generation, setup = check_generation(run, hub, quarantine)
    except TokenizerError as exc:
        return _Outcome(Status.FAILED, str(exc), reason=Reason.FINDING)
    if setup:
        return _Outcome(Status.FAILED, "; ".join(setup[:SHOWN]), reason=Reason.SETUP)
    paths = [f.path for f in run.files if f.downloaded and not f.left_out]
    folders = tokenizer_folders(paths)
    if not folders and generation:
        return _Outcome(
            Status.WARNING, "; ".join(generation)[:1500], items=generation, reason=Reason.FINDING
        )
    if not folders:
        return _Outcome(Status.PASSED, "no tokenizer files")

    tokenizers: dict[str, Tokenizer] = {}
    raw: dict[str, dict[str, bytes]] = {}
    for folder, files in sorted(folders.items()):
        data: dict[str, bytes] = {}
        for path in files:
            file = quarantine / "files" / path
            try:
                if file.stat().st_size > MAX_FILE:
                    return _Outcome(
                        Status.FAILED,
                        f"{path} is larger than {MAX_FILE} bytes",
                        reason=Reason.POLICY,
                    )
                data[PurePosixPath(path).name] = file.read_bytes()
            except OSError as exc:
                return _Outcome(
                    Status.FAILED, f"cannot read {path}: {exc.strerror}", reason=Reason.ERROR
                )
        raw[folder] = data
        try:
            tokenizers[folder] = read_tokenizer(folder, data)
        except TokenizerError as exc:
            return _Outcome(
                Status.FAILED, f"{folder or 'top folder'}: {exc}", reason=Reason.FINDING
            )

    model_type = _model_type(paths, quarantine)
    bases, setup, notes = _base_tokenizers(run, hub, raw)
    if setup:
        return _Outcome(Status.FAILED, "; ".join(setup[:SHOWN]), reason=Reason.SETUP)
    total = Findings(warns=generation, notes=list(notes))
    for folder, tok in tokenizers.items():
        options = [
            (name, judge(tok, base, name, model_type)) for name, base in bases.get(folder, [])
        ]
        if options:
            # Several bases (a merge): judge against the closest one.
            name, found = min(options, key=lambda o: (len(o[1].fails), len(o[1].warns)))
            size = f"{len(tok.ids)} tokens" if tok.ids else ", ".join(tok.sources)
            total.notes.insert(0, f"{folder or 'tokenizer'}: {size}, compared with {name}")
        else:
            found = judge(tok, None, model_type=model_type)
            size = f"{len(tok.ids)} tokens" if tok.ids else ", ".join(tok.sources)
            total.notes.insert(0, f"{folder or 'tokenizer'}: {size}, no base to compare")
        total.fails += found.fails
        total.warns += found.warns
        total.notes += found.notes
    if total.fails:
        return _Outcome(
            Status.FAILED, "; ".join(total.fails + total.warns)[:1500], reason=Reason.FINDING
        )
    if total.warns:
        return _Outcome(
            Status.WARNING, "; ".join(total.warns)[:1500], items=total.warns, reason=Reason.FINDING
        )
    return _Outcome(Status.PASSED, "; ".join(total.notes)[:1500])


# -- GGUF vocabularies -------------------------------------------------------------------


@dataclass
class VocabularyDiff:
    moved: list[str] = field(default_factory=list)  # "id N: 'gguf' is 'ref'"
    missing: int = 0  # reference tokens past the GGUF's end
    extra: int = 0  # GGUF tokens past the reference's last id
    unusual_extra: int = 0


def compare_vocabulary(tokens: list[str], reference: Tokenizer) -> VocabularyDiff:
    """The GGUF vocabulary (in id order) against a tokenizer's token -> id."""
    diff = VocabularyDiff()
    for token, token_id in sorted(reference.ids.items(), key=lambda item: item[1]):
        if token_id >= len(tokens):
            diff.missing += 1
        elif tokens[token_id] != token:
            diff.moved.append(f"id {token_id} is {tokens[token_id]!r}, not {token!r}")
    diff.extra = max(0, len(tokens) - (max(reference.ids.values(), default=-1) + 1))
    if diff.extra:
        diff.unusual_extra = sum(
            bool(token) and not token_like(token) and token.strip("\0") != ""
            for token in tokens[-diff.extra :]
        )
    return diff


def _gguf_bases(run: RunState, hub: HubClient) -> tuple[list[tuple[str, Tokenizer]], list[str]]:
    """The top-folder tokenizer of each trusted base, and setup problems."""
    found: list[tuple[str, Tokenizer]] = []
    setup: list[str] = []
    for repo, revision in _base_candidates(run):
        try:
            info = hub.model_info(repo, revision)
            by_path = {f.path: f for f in info.files if f.size <= MAX_FILE}
            paths = tokenizer_folders(list(by_path)).get("")
            if not paths:
                continue
            files = [by_path[p] for p in paths]
            data, digests = _base_files(hub, info.repo_id, info.commit, files, {})
            found.append((f"{info.repo_id}@{info.commit[:12]}", read_tokenizer("", data, digests)))
        except HubError as exc:
            if exc.kind != "not_found":
                setup.append(f"setup: cannot read the base {repo}: {exc}")
        except TokenizerError:
            continue
    return found, setup


def _own_tokenizer(run: RunState, quarantine: Path) -> Tokenizer | None:
    """The repo's top-folder tokenizer files, if any are kept and readable."""
    paths = tokenizer_folders([f.path for f in run.files if f.downloaded and not f.left_out])
    data: dict[str, bytes] = {}
    for path in paths.get("", []):
        file = quarantine / "files" / path
        try:
            if file.stat().st_size > MAX_FILE:
                return None
            data[PurePosixPath(path).name] = file.read_bytes()
        except OSError:
            return None
    try:
        return read_tokenizer("", data) if data else None
    except TokenizerError:
        return None


def _special_id_warnings(
    label: str,
    special_ids: dict[str, int],
    tokens: list[str],
    reference: Tokenizer | None,
    where: str,
) -> list[str]:
    """Each GGUF special-token id (bos/eos/unk/pad) that points outside the vocabulary, or
    that designates a different token than the reference tokenizer gives that special. A
    model card template can be byte-identical to the base while bos_token_id is moved onto a
    planted token, so the ids are checked, not just the vocabulary strings."""
    out: list[str] = []
    for name, token_id in sorted(special_ids.items()):
        if not 0 <= token_id < len(tokens):
            out.append(f"{label}: {name}_id {token_id} is outside the vocabulary of {len(tokens)}")
            continue
        if reference is None:
            continue
        designated = tokens[token_id]
        expected = reference.specials.get(name)
        if expected is not None and designated != expected:
            out.append(f"{label}: {name} is {designated!r}, not {expected!r} in {where}")
    return out


def check_gguf_vocabulary(
    run: RunState, hub: HubClient, quarantine: Path, vocabularies: list[dict[str, Any]]
) -> _Outcome:
    """Compare each GGUF vocabulary with a trusted base and the repo's own tokenizer."""
    if not vocabularies:
        return _Outcome(Status.PASSED, "no GGUF files")
    bases, setup = _gguf_bases(run, hub)
    if setup:
        return _Outcome(Status.FAILED, "; ".join(setup[:SHOWN]), reason=Reason.SETUP)
    bases = [(name, tok) for name, tok in bases if tok.ids]
    own = _own_tokenizer(run, quarantine)
    fails: list[str] = []
    warns: list[str] = []
    notes: list[str] = []
    for vocabulary in vocabularies:
        files, tokens = vocabulary["files"], vocabulary["tokens"]
        label = files[0] + (f" (and {len(files) - 1} more)" if len(files) > 1 else "")
        if not tokens:
            notes.append(f"{label}: no vocabulary")
            continue

        def judge_against(
            name: str, diff: VocabularyDiff, label: str = label, tokens: list[str] = tokens
        ) -> None:
            if diff.unusual_extra:
                warns.append(
                    f"{label}: {diff.unusual_extra} unusual extra token(s) relative to {name}"
                )
            if diff.moved:
                fails.append(
                    f"{label}: {len(diff.moved)} token(s) differ from {name}: "
                    + _examples(diff.moved)
                )
            elif diff.missing:
                warns.append(f"{label}: {diff.missing} token(s) of {name} are missing")
            else:
                padded = f", plus {diff.extra} extra" if diff.extra else ""
                notes.append(f"{label}: {len(tokens)} tokens, same as {name}{padded}")

        chosen: tuple[str, Tokenizer] | None = None
        if bases:
            scored = [(name, tok, compare_vocabulary(tokens, tok)) for name, tok in bases]
            name, tok, diff = min(scored, key=lambda s: (len(s[2].moved), s[2].missing))
            judge_against(name, diff)
            chosen = (name, tok)
        else:
            warns.append(f"{label}: vocabulary not compared with a trusted base")
        if own is not None and own.ids:
            judge_against("the repo's tokenizer files", compare_vocabulary(tokens, own))
        special_ids = vocabulary.get("special_ids") or {}
        if special_ids:
            if own is not None and own.specials:
                reference, where = own, "the repo's tokenizer files"
            elif chosen is not None and chosen[1].specials:
                reference, where = chosen[1], chosen[0]
            else:
                reference, where = None, ""
            warns.extend(_special_id_warnings(label, special_ids, tokens, reference, where))
    if fails:
        return _Outcome(Status.FAILED, "; ".join(fails + warns)[:1500], reason=Reason.FINDING)
    if warns:
        return _Outcome(
            Status.WARNING, "; ".join(warns + notes)[:1500], items=warns, reason=Reason.FINDING
        )
    return _Outcome(Status.PASSED, "; ".join(notes)[:1500])
