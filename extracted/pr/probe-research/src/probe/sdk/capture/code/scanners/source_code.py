"""The credential rules a captured file is judged by: the shared rules read through SecretScanner, then code context --
placeholders, code-shaped values, UTF-16 views, notebook cells."""

from __future__ import annotations
import bisect
import json
import re
import time
from collections import Counter
from typing import Any

from ..scanner import ScanDepth, count_character_classes, decode_escapes, get_scanner, is_token_shaped
from .python_tokens import PythonFile

#: Source files, where `name = <expression>` is ordinary code. The scanner's
#: key-name tier (``anchored-secret``) exists for transcripts, where a false
#: positive costs a mangled string; here it costs the whole file. So in these
#: files that ONE rule's hit is dropped when its value is unquoted AND its first
#: word is code (see ``_code_shaped``) -- `token = tokens[0]`, `getpass.getpass()`,
#: `contextvars.Token` -- while `# api_key: a8f5...` in a comment still counts.
#: Notebooks are NOT here: `%env KEY=...` lines and printed outputs are data.
_SOURCE_SUFFIXES = (
    ".py", ".pyi", ".pyx", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
    ".go", ".rs", ".java", ".kt", ".scala", ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp",
    ".cu", ".cuh", ".swift", ".rb", ".php", ".lua", ".jl", ".r", ".cs",
)
#: A withheld entry names at most this many lines a credential was found on (never the values, D4).
WITHHELD_LINES_MAX = 20
#: The shared rules, picked once: every rule with decoding, or the quick check past FULL_SCAN_MAX_BYTES.
_FULL_SCANNER = get_scanner(ScanDepth.FULL)
_QUICK_SCANNER = get_scanner(ScanDepth.QUICK)
#: The vendor shapes alone: the output sweep (T51 R2-A).
_VENDOR_SCANNER = get_scanner(ScanDepth.VENDOR)
#: Words after a credential word that make the KEY name something else (#2000): a header's name,
#: a namespace, an env var's name, a count. Only when the value names that word too
#: (`CREDENTIAL_NAMESPACE = "credential-v1"`); `API_KEY_HEADER = "<hex>"` still counts.
_NOT_SECRET_SUFFIX = re.compile(
    r"(?i)(?P<word>secret|passw(?:or)?d|pwd|token|credential|key)s?[_\-]?"
    r"(?:namespace|header|name|names|usage|findings|count|type|kind|env|var|field|label|hint|prefix)$"
)
#: A quoted type annotation, not a value: `token: "str | None" = None` (every word a `_TYPE_NAMES` one).
_TYPE_EXPRESSION = re.compile(r"[\w.\s|,\[\]]+")
#: `scheme://user:password@`, both parts: a password equal to its user is a dev default (`postgres:postgres@`).
_URI_USERINFO = re.compile(r"://(?P<user>[^/@\s:]+):(?P<pw>[^/@\s]+)@")
_HEADER_RULES = frozenset({"bearer-token", "basic-auth"})
_INTERPOLATION = re.compile(r"\{[^{}]*\}")
_KEY_NAME_RULE = "anchored-secret"
#: A field name that marks its value as a credential, matched anywhere in the
#: KEY of a `key = value` / `key: value` pair (camelCase included). The scanner
#: finds the hit; this decides whether the separator in front of it really
#: belongs to such a key, or to another one on the same line (`help=`, `noqa:`).
_ANCHOR_WORD = re.compile(
    r"(?i)secret|passw(?:or)?d|pwd|api[_ \-]?key|access[_ \-]?key|private[_ \-]?key"
    r"|token|credential|bearer|encryption[_ \-]?key|signing[_ \-]?key|(?-i:[A-Z0-9]_KEY)(?![A-Za-z0-9])"
    # The scanner's vendor-owned key names (`azure_openai_key`, `openaiKey`); it
    # has already checked that the name says who issued the key.
    r"|(?-i:[a-z0-9]_key|[A-Za-z0-9]Key)(?![A-Za-z0-9])"
)
#: `key` then `:`/`=` (and an opening quote) at the end of the text before a
#: value. A `<`, `>`, `!` or `=` in front of the `=` makes it a comparison.
_SEPARATOR_TAIL = re.compile(r"(?P<op>[<>!=]?)(?P<sep>[:=])\s*[\"']?\s*$")
_KEY_SPLIT = re.compile(r"[,;(){}\[\]\"'`#?&<>|]")
#: A value that is a template slot, not a value: `{user}` (f-string, JSX),
#: `${VAR}`, `$2::uuid` (SQL bind), `$db_password` (a lower-case variable, in
#: letters and `_` only, like the scanner's `_SLOT`), `%s`, `%(name)s`,
#: `<TOKEN>`, `***`, `...`.
_PLACEHOLDER = re.compile(
    r"\{[^{}]*\}|\$\{[^{}]*\}|\$\d+(?:::\w+)?|\$[A-Z_][A-Z0-9_]*|\$[a-z_][A-Za-z_]*|%s|%\(\w+\)s"
    r"|<[^<>]*>|\*{3,}|\.{3}|:[A-Za-z_]\w*"
)
#: The password part of `scheme://user:PASSWORD@` when it is a slot or a word
#: that names what goes there (`https://user:password@host` in a docstring).
_USERINFO_PLACEHOLDER = re.compile(
    r"(?i)" + _PLACEHOLDER.pattern + r"|pass(?:word)?|passwd|pwd|secret|token|changeme|example|x{3,}"
)
_CREDENTIAL_URI_PASSWORD = re.compile(r"://[^/@\s:]*:(?P<pw>[^/@\s]+)@")
_TYPE_NAMES = frozenset({
    "str", "int", "float", "bool", "bytes", "None", "Any", "Optional", "Union", "Final",
    "ClassVar", "SecretStr", "SecretBytes", "dict", "list", "tuple", "set", "Dict", "List",
    "Tuple", "Set", "Sequence", "Mapping", "object", "type", "Literal",
})
_NAME_ATTR = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+(?:\(.*)?")
_CALL_OR_INDEX = re.compile(r"[A-Za-z_][\w.]*[(\[]")
_IDENTIFIER = re.compile(r"[A-Za-z_]\w*")
_HEXISH = re.compile(r"[0-9a-fA-F]{16,}")
#: ` = "literal"` (an assignment, spaced) or `default="literal"` on the rest of
#: a line -- not `==`, and not another keyword argument (`description="..."`).
_DEFAULT_LITERAL = re.compile(r"(?:(?<=\s)=(?!=)|\bdefault\s*=)\s*[rbuRBU]?([\"'])(?P<lit>[^\"'\n]+)\1")
_UTF16_BOMS = (b"\xff\xfe", b"\xfe\xff")
#: Punctuation that ends a value without being part of it (a closing quote or
#: bracket, a sentence's period). Not `=`: that is base64 padding.
_TRAILING = ".,;:)]}\"'`"
#: How far past (``_VERDICT_REACH``) and before (``_VERDICT_LOOKBACK``) one
#: key-name hit `_anchored_verdict` and the re-reads in `_counted_rules` look.
#: The scanner puts a key within 24 characters of its separator and a typed
#: field's literal within ~40 more, so these hold all a verdict reads. Reading
#: the whole line made a one-line file quadratic: a 150 KB minified JSON of
#: `"password": ...` rows took 17 s, a 1 MB line of `azure_openai_key=...`
#: 550 s. A line cut at the reach reads as going on; a key cut at the lookback
#: still ends in its anchor word.
_VERDICT_REACH = 1024
#: The `=` of `token: "SomeType" = "..."`, right after the type's closing quote.
_TYPED_VALUE = re.compile(r"\s*=(?!=)")
#: What carries a value on past its closing quote: an operator, a method call, a second literal, or a comment about it
#: (`"Token " + "..."`, `"dev" if DEBUG else "..."`, `"dev"  # prod: ...`). Not `,` or `;`: the next argument or
#: statement is another value.
_VALUE_GOES_ON = re.compile(
    r"\s*(?:=(?!=)|[+|&?%*.\[]|(?:if|or|and|as)\b)|\s+[A-Za-z]{0,2}[\"']|[,;]?\s*(?:#|//|/\*)"
)
_VERDICT_LOOKBACK = 256
_FIRST_WORD = re.compile(r"\s*(\S*)")
_WORD_RUN = re.compile(r"\w+")
#: A line break as Python reads one: `\r\n`, `\r` or `\n`.
_NEWLINE = re.compile(r"\r\n?|\n")
#: Either character of a line break: a line ends at the first one and starts after the last one.
_LINE_BREAK = re.compile(r"[\r\n]")
#: Anchors in a key besides the bare `token` (with `_ANCHOR_WORD`): any of them keeps the hit (D3).
_OTHER_TOKEN_ANCHOR = re.compile(r"(?i)auth[_ \-]?token|access[_ \-]?token|refresh[_ \-]?token|bearer")
#: A name in a key or on a `default=` line: `--token-alphabet`, `token_seq`, the `Final` of `TOKEN: Final`.
_DECLARED_NAME = re.compile(r"[A-Za-z_][\w\-]*")
#: Encodings spelled with digits, kept whole by `_KEY_WORDS` (`TOKEN_BASE64URL`, `token_b32`).
_DIGIT_ENCODINGS = ("base64url", "b64url", "base64", "base32", "b64", "b32")
#: A key's words: `snake_case`, `camelCase`, `HTTPToken`, digits apart except in `_DIGIT_ENCODINGS`. An encoding
#: ends before any letter of its own case: `b64url`/`B64URL` read alike, `base64Token` is two words.
_KEY_WORDS = re.compile(
    r"(?:" + "|".join(word.upper() for word in _DIGIT_ENCODINGS) + r")(?![A-Za-z])"
    # `Base64`, `Base32`, `Base64url` (camelCase); `B64` is upper case, read above.
    r"|(?:" + "|".join(_DIGIT_ENCODINGS + tuple(w.capitalize() for w in _DIGIT_ENCODINGS if w[1].isalpha()))
    + r")(?![a-z])"
    r"|[A-Z]+(?=[A-Z][a-z]|\b|[^A-Za-z])|[A-Z]?[a-z]+|[A-Z]+|\d+"
)
#: Last words that say how a value is held, skipped to reach the head word: `GITHUB_TOKEN_B64` is a token,
#: `token_mask_b64` a mask. Only encodings ML data uses: any other last word is the head word (D3 rev 3).
_ENCODING_WORDS = frozenset({"hex", *_DIGIT_ENCODINGS})
#: Last words that say how a value is written down, skipped the same way (never let off on their own):
#: `token_ids_json` is ids, `TOKEN_ALPHABET_STR` an alphabet, `TOKEN_STR` a token that keeps its value test.
_HOLDER_WORDS = frozenset({"str", "string", "text", "json", "value", "val", "raw"})
#: Last words that say which version, also skipped: `TOKEN_V2`, `BOT_TOKEN_2`, `token_ids_sha1`.
_VERSION_WORD = re.compile(r"\d+|v\d*")
#: Head words that name an ML or data quantity (D3 rev 3, fail closed): a name whose only anchor is the bare
#: `token` is let off only when its head word is one of these (`token_emb`, `PROTEIN_TOKEN_ALPHABET`,
#: `expected_token_hash`). Any other head word may name a secret (`TOKEN_AUTH`, `TOKEN_HF`) and keeps the hit.
#: Never add a credential word: `test_scanner.py` pins that.
_ML_QUANTITY_WORDS = frozenset({
    # Identity and lookup.
    "id", "ids", "idx", "idxs", "index", "indices", "hash", "hashes", "sha", "map", "mapping", "table", "list",
    "dict", "vocab", "vocabulary", "alphabet", "order", "chars", "letters", "symbols", "pattern", "regex",
    # Representations.
    "emb", "embs", "embed", "embeds", "embedding", "embeddings", "feat", "feats", "feature", "features", "vec",
    "vector", "vectors", "tensor", "tensors", "logit", "logits", "prob", "probs", "logprob", "logprobs", "weight",
    "weights", "mask", "masks", "bias", "norm", "attn", "attention", "head", "heads", "layer", "layers", "signal",
    # Sequences and structure (Anthrogen: `bonds.py`, `sequence_conditioning.py`, `na_geom_utils.py`).
    "seq", "seqs", "sequence", "sequences", "passage", "passages", "span", "spans", "window", "atom", "atoms",
    "bond", "bonds", "frame", "frames", "center", "centre", "coord", "coords", "residue", "residues", "chain",
    "chains", "type", "types", "label", "labels", "target", "targets", "dropout", "noise",
    # Sizes and statistics.
    "dim", "dims", "len", "length", "lengths", "count", "counts", "num", "size", "sizes", "shape", "pos",
    "position", "positions", "offset", "offsets", "rate", "ratio", "budget", "limit", "usage", "cost", "costs",
    "freq", "freqs", "frequency", "frequencies", "sigma", "scale", "score", "scores", "loss", "losses", "dist",
})


class _ScanOutOfTime(Exception):
    """A file's content scan ran past its time budget (see FILE_SCAN_BUDGET_SEC)."""


def _check_deadline(deadline: float | None) -> None:
    if deadline is not None and time.monotonic() > deadline:
        raise _ScanOutOfTime


def _is_placeholder(first: str) -> bool:
    """A template slot, with or without the punctuation that closes it
    (`{counter}`, `{counter}}`, `$2::uuid"`)."""
    # `$2::text[]` is an SQL bind slot with its array type.
    for candidate in (first, first.rstrip(_TRAILING), first.rstrip(_TRAILING) + "}", first.rstrip(_TRAILING + "[")):
        if _PLACEHOLDER.fullmatch(candidate.strip("\"'`")):
            return True
    return False


def _code_shaped(first: str, text: str, uses: Any = None) -> bool:
    """Whether the first word of an unquoted value is code, not a literal:
    `name.attr`, `name(`, `name[`, a type name, a lone `#` (a comment follows),
    or a plain identifier that is used elsewhere in the same file. Only the
    FIRST word counts -- the rest of the line (`(rotate monthly)`, `. Ask ops`)
    says nothing about the value -- and a trailing `=` is base64 padding.
    ``uses(word)`` counts a word's whole-word uses in ``text`` (`_counted_rules`
    counts every word once instead of searching the file once per hit)."""
    if first == "#":
        return True
    # A parenthesised expression is read by its first word: `(env.get(NAME) or "")` is code.
    word = (first.lstrip("(") or first).rstrip(_TRAILING)
    if not word:
        return True
    if word in _TYPE_NAMES or _NAME_ATTR.fullmatch(word) or _CALL_OR_INDEX.match(word):
        return True
    if _IDENTIFIER.fullmatch(word) and not _HEXISH.fullmatch(word):
        if uses is not None:
            return uses(word) >= 2
        return len(re.findall(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text)) >= 2
    return False


def _line_end(text: str, at: int) -> int:
    """The end of ``at``'s line, or ``at + _VERDICT_REACH`` if that comes first."""
    reach = min(len(text), at + _VERDICT_REACH)
    newline = _LINE_BREAK.search(text, at, reach)
    return reach if newline is None else newline.start()


def _anchored_verdict(text: str, f: Any, source: bool, uses: Any = None) -> tuple[bool, str | None]:
    """``(counts, key)`` for one key-name hit. ``key`` is set when the hit is
    dropped as CODE under a credential key, so the caller can look further along
    the line (a typed field: `password: str = "..."`). Reads `_VERDICT_LOOKBACK`
    before the hit and `_VERDICT_REACH` after it, never the whole line."""
    floor = max(0, f.start - _VERDICT_LOOKBACK)
    newline = max(text.rfind("\n", floor, f.start), text.rfind("\r", floor, f.start))
    line_start = floor if newline < 0 else newline + 1
    line_end = _line_end(text, f.start)
    before = text[line_start:f.start]
    if not before.strip() and (newline >= 0 or floor == 0):
        return False, None  # the value is on the NEXT line (YAML `token:` then a block)
    # The separator and what follows it end `before`: 64 characters hold them
    # (more whitespace than that and the hit counts, below).
    tail = _SEPARATOR_TAIL.search(before, max(0, len(before) - 64))
    if tail is None:
        return True, None  # cannot tell what it belongs to: count it
    if tail.group("op"):
        return False, None  # `<=`, `>=`, `!=`, `==`: a comparison
    key = _KEY_SPLIT.split(before[: tail.start()].rstrip(" \t\"'`]"))[-1].strip()
    if not _ANCHOR_WORD.search(key):
        # A `default=` belongs to whatever the line declares: an option
        # (`add_argument("--api-key", default=...)`), a lookup
        # (`os.getenv("WANDB_API_KEY", default=...)`) or a typed field
        # (`api_key: str = Field(default=...)`).
        if key.lower() != "default" or not _ANCHOR_WORD.search(before[: tail.start()]):
            return False, None  # the separator belongs to another key (`help=`, `noqa:`)
    first = _FIRST_WORD.match(text, f.start, line_end).group(1)
    if source and _is_label(text, f.start, line_end, key, first):
        return False, None  # the key names something else: `CREDENTIAL_NAMESPACE = "credential-v1"`
    if _is_placeholder(first):
        return False, None
    if f.start > 0 and text[f.start - 1] in "\"'":
        if source and tail.group("sep") == ":" and _is_type_annotation(text, f.start, line_end):
            return False, key  # `password: "str" = "..."`: the caller reads the literal after it
        # A quoted literal is never code.
    elif source and _code_shaped(first, text, uses):
        return False, key
    declared = before[: tail.start()] if key.lower() == "default" else key
    if source and _is_token_vocabulary(declared, text[f.start:f.end], _get_context(text, f.start, line_end)):
        # `PROTEIN_TOKEN_ALPHABET = "ACDE..."`: ML vocabulary, not a key. A quoted value before `=` is a type
        # (`token: "ApiTok1" = "..."`): the caller reads the value after it.
        literal = _get_value(text, f.start, line_end, "")
        is_type = literal and tail.group("sep") == ":" and _TYPED_VALUE.match(text, f.start + len(literal) + 1)
        return False, key if is_type else None
    return True, None


def _is_token_vocabulary(declaration: str, span: str, context: str) -> bool:
    """Whether every credential-named name in ``declaration`` uses the bare `token` as ML vocabulary (D3): the
    key (`TOKEN: Final` reads `TOKEN`), or for a `default=` everything the line names before it
    (`add_argument("--token-alphabet", default=...)`). One name that is a key keeps the hit, unless neither the
    hit's ``span`` nor its ``context`` (the whole literal, or the rest of the line) can hold a key
    (B7: `ANSWER_TOKEN = "FinalAnswer"`, `token: (N_atom,) LongTensor`)."""
    if _OTHER_TOKEN_ANCHOR.search(declaration) or _has_other_anchor(declaration):
        return False
    names = [name for name in _DECLARED_NAME.findall(declaration) if _ANCHOR_WORD.search(name)]
    if not names:
        return False
    return not _can_hold_key(span, context) or all(_is_vocabulary_name(name, span) for name in names)


def _can_hold_key(span: str, context: str) -> bool:
    """Whether a bare-`token` value could be a key: token-shaped, or text that sets another credential
    (`"user password=..."`, `"access_token=..."`)."""
    if is_token_shaped(span) or is_token_shaped(context):
        return True
    text = decode_escapes(span)
    end = max(text.rfind(":"), text.rfind("=")) + 1
    return bool(_OTHER_TOKEN_ANCHOR.search(text, 0, end)) or any(
        m.group().lower() != "token" for m in _ANCHOR_WORD.finditer(text, 0, end)
    )


def _has_other_anchor(declaration: str) -> bool:
    """Whether an anchor besides the bare `token` starts anywhere in ``declaration``: `secret_token`,
    `TOKEN_KEY`, a spaced `"api key token"`. Every start, not `finditer`: `TOKEN` must not hide the `N_KEY` of
    `JWT_TOKEN_KEY`."""
    anchors = (_ANCHOR_WORD.match(declaration, at) for at in range(len(declaration)))
    return any(m.group().lower() != "token" for m in anchors if m)


def _is_vocabulary_name(name: str, value: str) -> bool:
    """Whether a name whose only anchor is the bare `token` names another thing (D3 rev 3, fail closed): its head
    word is in `_ML_QUANTITY_WORDS` (`token_emb`, `expected_token_hash`), or it is `token`/`tokens` and the value is
    one-case letters or digits only (a protein sequence). Encoding, holder and version words are skipped first."""
    if "token" not in name.lower():
        return False
    words = [w.lower() for w in _KEY_WORDS.findall(name)]
    while words and (words[-1] in _ENCODING_WORDS or words[-1] in _HOLDER_WORDS or _VERSION_WORD.fullmatch(words[-1])):
        words.pop()
    if not words:
        return False
    if words[-1] in ("token", "tokens"):
        return count_character_classes(value) < 2
    return words[-1] in _ML_QUANTITY_WORDS


def _get_value(text: str, start: int, line_end: int, first: str) -> str:
    """The value at ``start``: a quoted literal up to its closing quote, else its first word."""
    if start > 0 and text[start - 1] in "\"'":
        close = text.find(text[start - 1], start, line_end)
        return text[start:close] if close >= 0 else ""
    return first


def _get_context(text: str, start: int, line_end: int) -> str:
    """All of the value at ``start`` that can hold a key: its literal, or the rest of the line when it is unquoted
    (`token: ApiTok1 = Field("a8Kd...")`) or goes on past its closing quote."""
    literal = _get_value(text, start, line_end, "")
    is_whole = literal and not _VALUE_GOES_ON.match(text, start + len(literal) + 1, line_end)
    return literal if is_whole else text[start:line_end]


def _is_label(text: str, start: int, line_end: int, key: str, first: str) -> bool:
    """A key like `CREDENTIAL_NAMESPACE` whose value names its credential word again (`"credential-v1"`)."""
    suffix = _NOT_SECRET_SUFFIX.search(key)
    return bool(suffix) and suffix.group("word").lower() in _get_value(text, start, line_end, first).lower()


def _is_type_annotation(text: str, start: int, line_end: int) -> bool:
    """Whether the quoted literal opening at ``start`` is a type (`"str | None"`), not a value."""
    literal = _get_value(text, start, line_end, "")
    words = _WORD_RUN.findall(literal)
    return bool(words) and _TYPE_EXPRESSION.fullmatch(literal) is not None and all(w in _TYPE_NAMES for w in words)


def _is_code_example(text: str, finding: Any) -> bool:
    """In source files, a shape a docstring shows rather than holds (#2000): an Authorization
    header cut short (`Bearer probe_machine_credential_...`) or running onto the next line; a URI whose password
    is its user on a local host (`postgres:postgres@localhost`, `app:app@db`); an env default that
    is an f-string template (`os.environ.get(K) or f"a-{uuid4().hex}"`). The caller still reads a
    dropped span for vendor shapes."""
    span = text[finding.start:finding.end]
    if finding.rule in _HEADER_RULES:
        return "\n" in span or span.endswith("...") or text.startswith("\u2026", finding.end)
    if finding.rule == "credential-uri":
        userinfo = _URI_USERINFO.search(span)
        host = text[finding.end:finding.end + 256].split("/", 1)[0].split(":", 1)[0]
        is_local = "." not in host or host.startswith("127.")
        return bool(userinfo and userinfo.group("user") == userinfo.group("pw") and is_local)
    if finding.rule == "env-default":
        literal = _INTERPOLATION.sub("", span)  # what is left of the f-string once its slots are out
        return text[max(0, finding.start - 2):finding.start].lower() in ('f"', "f'") and len(literal) < 8
    return False


def _vendor_rules(text: str) -> set[str]:
    """Every rule but the key-name one, over ``text`` with the decoding layer. The vendor shapes are read on their
    own too: the full scan names overlapping hits once, so `?token=hf_...` can come back as the key-name rule."""
    findings = [*_FULL_SCANNER.scan(text), *_VENDOR_SCANNER.scan(text)]
    return {g.rule for g in findings if g.rule != _KEY_NAME_RULE and not _placeholder_uri(text, g)}


def _placeholder_uri(text: str, f: Any) -> bool:
    if f.rule != "credential-uri":
        return False
    m = _CREDENTIAL_URI_PASSWORD.search(text[f.start:f.end])
    return bool(m and _USERINFO_PLACEHOLDER.fullmatch(m.group("pw")))


def _counted_rules(
    text: str, findings: list, source: bool, deadline: float | None = None, lines: set[int] | None = None,
    *, reach: set[int] | None = None, python: PythonFile | None = None,
) -> set[str]:
    """The rules that keep a file out, after the false-positive rules below.

    - A `scheme://user:PASSWORD@` whose password is a slot (`{password}`,
      `<TOKEN>`, `$PW`) or a placeholder word is a template, not a credential.
    - A key-name hit counts unless: its value starts on the next line; its
      separator is a comparison or belongs to a non-credential key on the same
      line (`add_argument("--token", help=...)`, `# noqa:`); its value is a slot
      (`{counter}`, `$2::uuid`); or, in source files, the value's FIRST word is
      code (see ``_code_shaped``). A quoted literal counts, but under a bare `token` key any value must
      be able to be a key (``_can_hold_key``, B7). ``python``, the whole `.py` file, drops one whose statement
      holds no text (`mask[token] = token==gap_id`).
    - A dropped span is scanned again with the full rules and decoding, so a
      vendor token the scanner merged into it (it keeps one name for
      overlapping hits) still counts; and a dropped typed field
      (`password: str = "..."`, `password: str = field(default="...")`) is
      re-read as `key = "<the literal later on the line>"`.

    Each hit's work is bounded (`_VERDICT_REACH`), and past ``deadline`` (a
    `time.monotonic()` value) it raises `_ScanOutOfTime`. ``lines``, when
    given, gets the 1-based line of each hit that counts (D4), and ``reach`` every line such a hit is on.
    """
    rules: set[str] = set()
    newlines: list[int] | None = None

    def note_lines(hit: Any) -> None:
        nonlocal newlines
        if lines is None and reach is None:
            return
        if newlines is None:
            newlines = [m.start() for m in _NEWLINE.finditer(text)]
        first = bisect.bisect_left(newlines, hit.start) + 1  # newlines before it, plus one
        if lines is not None:
            lines.add(first)
        if reach is not None:
            reach.update(range(first, bisect.bisect_left(newlines, hit.end) + 2))

    counted: Counter[str] | None = None
    rescanned: dict[str, set[str]] = {}

    def uses(word: str) -> int:
        nonlocal counted
        if counted is None:
            # `(?<!\w)word(?!\w)` for an identifier `word` is exactly a whole
            # `\w+` run equal to it, so one count serves every hit.
            counted = Counter(_WORD_RUN.findall(text))
        return counted[word]

    for f in findings:
        _check_deadline(deadline)
        if _placeholder_uri(text, f):
            continue
        if source and _is_code_example(text, f):
            # The scanner keeps one name for overlapping hits: a vendor token inside stays caught.
            vendor = {g.rule for g in _VENDOR_SCANNER.scan(text[f.start:f.end])}
            if vendor:
                rules |= vendor
                note_lines(f)
            continue
        if f.rule != _KEY_NAME_RULE:
            rules.add(f.rule)
            note_lines(f)
            continue
        counts, key = _anchored_verdict(text, f, source, uses)
        is_code = counts and python is not None and python.is_code(text, f.start, f.end)
        _check_deadline(deadline)  # the first such question parses the file
        if counts and not is_code:
            rules.add(f.rule)
            note_lines(f)
            continue
        # The scanner's findings do not overlap, so a vendor token merged into
        # this one lies INSIDE its span: the span is what is read again, once
        # per distinct span (a generated file repeats `token = tokens[0]`).
        span = text[f.start:f.end]
        if span not in rescanned:
            rescanned[span] = _vendor_rules(span)
        if rescanned[span]:
            rules |= rescanned[span]
            note_lines(f)
        if key:
            # From the VALUE's start: the password rule's span can swallow the
            # `=` (`password: str = "..."` -> `str =`).
            line_end = _line_end(text, f.start)
            quoted = text.find('"', f.start, line_end) >= 0 or text.find("'", f.start, line_end) >= 0
            default = _DEFAULT_LITERAL.search(text, f.start, line_end) if quoted else None
            if default and not _is_placeholder(default.group("lit")):
                synthetic = f'{key} = "{default.group("lit")}"'
                typed = {
                    g.rule for g in _FULL_SCANNER.scan(synthetic)
                    if not _placeholder_uri(synthetic, g)
                    and not (g.rule == _KEY_NAME_RULE and _is_token_vocabulary(
                        key, synthetic[g.start:g.end], _get_context(text, default.start("lit"), line_end)
                    ))
                }
                if typed:
                    rules |= typed
                    note_lines(f)
    return rules


def _utf16_codec(raw: bytes | bytearray) -> str | None:
    """``utf-16-le``/``utf-16-be`` when the bytes read as UTF-16 -- a byte-order
    mark, or (no mark, Windows tools often omit it) NUL in most odd or even
    positions of the first 4 KB -- else None."""
    if raw[:2] == b"\xff\xfe":
        return "utf-16-le"
    if raw[:2] == b"\xfe\xff":
        return "utf-16-be"
    head = bytes(raw[:4096])
    if len(head) < 8:
        return None
    even, odd = head[0::2], head[1::2]
    if odd.count(0) >= 0.7 * len(odd) and even.count(0) <= 0.1 * len(even):
        return "utf-16-le"
    if even.count(0) >= 0.7 * len(even) and odd.count(0) <= 0.1 * len(odd):
        return "utf-16-be"
    return None


def _text_views(raw: bytes | bytearray, codec: str | None = None) -> list[tuple[str, bool]]:
    """``[(text, is_text), ...]`` to scan. UTF-8 is read as UTF-8. UTF-16 (a
    byte-order mark, or NUL-interleaved without one) is read as UTF-16, beside
    a latin-1 view in case a binary file only looked like it. Anything else goes
    through the latin-1 view -- one character per byte -- so a plainly written
    token inside a pickle or a stored zip member is still seen."""
    codec = codec or _utf16_codec(raw)
    if codec:
        body = raw[2:] if raw[:2] in _UTF16_BOMS else raw
        return [(bytes(body).decode(codec, "replace"), True), (raw.decode("latin-1"), False)]
    try:
        return [(raw.decode("utf-8"), True)]
    except UnicodeDecodeError:
        return [(raw.decode("latin-1"), False)]


def _notebook_code(raw: bytes | bytearray) -> str | None:
    """The source of a notebook's code cells, JSON-decoded, one cell after
    another; None when ``raw`` is not a notebook with code in it. nbformat 4
    (`cells`, `source`) and 3 (`worksheets`, `input`)."""
    try:
        notebook = json.loads(bytes(raw))
    except (ValueError, RecursionError):  # not JSON (UnicodeDecodeError is a ValueError)
        return None
    if not isinstance(notebook, dict):
        return None
    cells = notebook.get("cells")
    if not isinstance(cells, list):
        sheets = notebook.get("worksheets")
        cells = [
            cell for sheet in sheets if isinstance(sheet, dict) and isinstance(sheet.get("cells"), list)
            for cell in sheet["cells"]
        ] if isinstance(sheets, list) else []
    parts: list[str] = []
    for cell in cells:
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        source = cell.get("source", cell.get("input"))
        if isinstance(source, list):
            source = "".join(line for line in source if isinstance(line, str))
        if isinstance(source, str) and source.strip():
            parts.append(source)
    return "\n\n".join(parts) or None


def _notebook_rules(raw: bytes | bytearray, deadline: float | None = None) -> set[str]:
    """Rules found in a notebook's code cells, read as Python source (the
    verdict the same code gets in a `.py` file). The raw JSON is scanned as
    well, by the caller: outputs and `%env` lines are read there."""
    code = _notebook_code(raw)
    if code is None:
        return set()
    findings = _FULL_SCANNER.scan(code)
    _check_deadline(deadline)
    return _counted_rules(code, findings, True, deadline)


def find_vendor_shapes(
    raw: bytes | bytearray, codec: str | None = None, *, lines: set[int] | None = None, is_text_known: bool = False
) -> set[str]:
    """Rule names of the vendor-shaped credentials in ``raw`` (`VendorScanner`), in each
    text view. A scanner failure is a finding (``inspection-failed``). ``lines``, when given, gets the
    1-based line of each hit in readable text (binary bytes have no lines). ``is_text_known``: ``raw`` is a piece of
    a text, whose cut edge may not read as UTF-8."""
    rules: set[str] = set()
    try:
        views = _text_views(raw, codec)
        for text, is_text in views:
            hits = _VENDOR_SCANNER.scan(text)
            rules.update(found.rule for found in hits)
            if lines is not None and (is_text or (is_text_known and len(views) == 1)):
                lines |= _find_first_lines(text, [found.start for found in hits])
    except Exception:  # noqa: BLE001 -- fail closed: unscanned bytes stay home
        return {"inspection-failed"}
    return rules


def _find_first_lines(text: str, starts: list[int]) -> set[int]:
    """The 1-based lines of the first `WITHHELD_LINES_MAX` hits, in one pass over ``text``: a log can hold thousands."""
    found: set[int] = set()
    line, read_to = 1, 0
    for start in sorted(starts):
        line += text.count("\n", read_to, start)
        read_to = start
        found.add(line)
        if len(found) == WITHHELD_LINES_MAX:
            break
    return found


def credential_rules(
    raw: bytes | bytearray, name: str, *, deadline: float | None = None, lines: set[int] | None = None,
    reach: set[int] | None = None, python: PythonFile | None = None,
) -> tuple[str, ...]:
    """Rule names (never a matched value) of the credentials in ``raw``; empty
    when it looks clean. ``name`` is the file's basename. Past ``deadline`` (a
    `time.monotonic()` value, checked between hits) it raises
    `_ScanOutOfTime`, and the caller withholds the file.

    The scanner is the shared one (``tap_core.secrets``, through SecretScanner): its full rule set with
    the decoding layer up to FULL_SCAN_MAX_BYTES, the quick check above that,
    then the false-positive rules in ``_counted_rules``. NOT a backstop: the
    server's upload relay inspects every object it stores and records what it
    finds (``artifacts.credential_findings``), but it stores the bytes
    regardless -- so what this check misses IS stored. Known misses: a token
    split across strings or lines; a bare credential with no recognizable shape
    or key name; in a source file under a bare `token` key (B7), one under 16
    characters, one broken up by spaces or symbols, one on a later line or
    in another argument, or one with no digit beside other text when its letters
    are one case or read as words; decoding (base64, escapes) above
    FULL_SCAN_MAX_BYTES; and the scanner residuals listed in agent/TODOS.md (all-letter values under camelCase
    keys, owner-less `*_key` names, URL passwords with `/`). Compressed archives
    are opened separately (``scan_archive``); a notebook's code cells are read
    again, JSON-decoded, as Python source (``_notebook_rules``).

    A source file gets every rule too, read as code (``_counted_rules``, #2000).

    A scanner failure is a finding: a file that could not be checked does not
    ship. ``lines``, when given, gets the 1-based line of each hit (never a
    value); a notebook's code-cell hits add none (their lines are not the file's). ``reach`` gets every line a hit is
    on. ``python``: the whole file ``raw`` is, or is a piece of; read only for a `.py` file, when a hit asks.
    """
    lowered = name.lower()
    code = lowered.endswith(_SOURCE_SUFFIXES)
    rules: set[str] = set()
    try:
        for text, is_text in _text_views(raw):
            if len(raw) <= FULL_SCAN_MAX_BYTES:
                findings = _FULL_SCANNER.scan(text)
            else:
                findings = _QUICK_SCANNER.scan(text)
            _check_deadline(deadline)
            whole = python if is_text and lowered.endswith(".py") else None
            rules |= _counted_rules(text, findings, is_text and code, deadline, lines, reach=reach, python=whole)
        if lowered.endswith(".ipynb") and len(raw) <= NOTEBOOK_DECODE_MAX_BYTES:
            rules |= _notebook_rules(raw, deadline)
    except _ScanOutOfTime:
        raise
    except Exception:  # noqa: BLE001 -- fail closed: unscanned bytes stay home
        return ("inspection-failed",)
    return tuple(sorted(rules))


def _chunk_rules(
    chunk: bytes | bytearray, name: str, codec: str | None = None, *, is_vendor_only: bool = False,
    lines: set[int] | None = None,
) -> set[str]:
    """One window of a big file: the quick check over a latin-1 view (length-
    preserving, so lowering it is cheap; every rule's shape is ASCII), plus a
    UTF-16 view when the file is UTF-16 (windows stay on even byte offsets), read
    as code in a source file. ``is_vendor_only`` (the output sweep): the vendor-shaped rules only. ``lines``, given
    for a window of text, gets each hit's 1-based line in the window."""
    code = name.lower().endswith(_SOURCE_SUFFIXES)
    if is_vendor_only:
        return find_vendor_shapes(chunk, codec, lines=lines, is_text_known=True)
    views = [(chunk.decode("latin-1"), code)]
    if codec:
        views.insert(0, (bytes(chunk).decode(codec, "replace"), code))
    rules: set[str] = set()
    try:
        for at, (text, source) in enumerate(views):
            rules |= _counted_rules(text, _QUICK_SCANNER.scan(text), source, lines=None if at else lines)
    except Exception:  # noqa: BLE001 -- fail closed
        return {"inspection-failed"}
    return rules
from probe.sdk.capture.code.content_gate import FULL_SCAN_MAX_BYTES, NOTEBOOK_DECODE_MAX_BYTES  # noqa: E402 -- pieces need each other; the front door loads this one first
