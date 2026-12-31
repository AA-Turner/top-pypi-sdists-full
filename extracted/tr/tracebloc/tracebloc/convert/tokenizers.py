"""Generate a ``tokenizer.json`` from a model's vocabulary, and prove its ids.

The platform trains a text model with one Hugging Face ``tokenizer.json``,
loaded on its own with no ``tokenizer_config.json`` beside it. Stdlib and
``tracebloc`` core only at import: ``tokenizers``, ``transformers`` and
``sentencepiece`` are imported inside the functions that use them.
"""

from __future__ import annotations

import importlib.util
import json
import random
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping, Sequence, cast

from tracebloc.convert.folder_tokenizer import folder_reference
from tracebloc.convert.interfaces import CheckFinding, ConversionRefusedError, RefusalCause
from tracebloc.convert.padding import declared_padding, designate_padding
from tracebloc.utils.constants import _StringEnum  # pyright: ignore[reportPrivateUsage]
from tracebloc.utils.errors import format_exception

#: The file name the platform reads a tokenizer from.
TOKENIZER_FILE = "tokenizer.json"

#: The ``check`` name of :func:`check_token_ids`'s finding.
CHECK_NAME = "token_ids"

#: How many texts :func:`fixed_sample` holds.
SAMPLE_SIZE = 1000

_SAMPLE_SEED = 973
_CONFIGS = ("tokenizer_config.json", "special_tokens_map.json", "added_tokens.json")


class VocabularyKind(_StringEnum):
    """What a model's vocabulary is, read from its files."""

    #: Already a ``tokenizer.json``.
    TOKENIZER_JSON = "tokenizer_json"
    #: ``vocab.txt`` split into word pieces (BERT, ProtBERT).
    WORDPIECE = "wordpiece"
    #: ``vocab.txt`` matched as whole tokens (ESM-2, Nucleotide Transformer).
    WORD_LEVEL = "word_level"
    #: ``vocab.json`` with ``merges.txt`` (RoBERTa, ChemBERTa, GPT-2).
    BPE = "bpe"
    #: A SentencePiece ``.model`` (ProtT5).
    SENTENCEPIECE = "sentencepiece"
    #: One token per character from a fixed alphabet (HyenaDNA).
    CHARACTER = "character"


#: Classes transformers also implements in pure Python, as BertTokenizerLegacy.
_BERT_CLASSES = frozenset({"BertTokenizer", "BertTokenizerFast"})

#: Character tokenizers that ship as the model's own code. Their layout: these
#: special tokens take ids 0-6, then one id per character, in order.
_CHARACTER_CLASSES = frozenset({"HyenaDNATokenizer", "CharacterTokenizer"})
_CHARACTER_SPECIALS = tuple("[CLS] [SEP] [BOS] [MASK] [PAD] [RESERVED] [UNK]".split())
_CHARACTER_UNSPLIT = "[RESERVED]"  # holds an id, but is never matched in text
_HYENA_CHARACTERS = ("A", "C", "G", "T", "N")

_ACCEPTED = (
    "a tokenizer.json, a vocab.txt, a vocab.json with merges.txt, a "
    "SentencePiece .model, or the folder holding them with tokenizer_config.json"
)


@dataclass(frozen=True)
class Vocabulary:
    """A vocabulary: its files by role (tokenizer, vocab, merges, model)."""

    kind: VocabularyKind
    source: Path
    files: Mapping[str, Path]
    config: Mapping[str, Any] = field(default_factory=dict[str, Any])


def _refuse(message: str) -> ConversionRefusedError:
    return ConversionRefusedError(RefusalCause.MISSING_PART, message)


def _one_line(error: BaseException) -> str:
    if isinstance(error, ConversionRefusedError):
        return error.message
    return " ".join(format_exception(error).split())


def _read(path: Path, read: Callable[[str], Any]) -> Any:
    """``read(path)``, refusing a file it cannot read as no tokenizer.json."""
    try:
        return read(str(path))
    except Exception as error:  # noqa: BLE001 - any read failure is the refusal
        raise _refuse(f"{path} is not a tokenizer.json: {_one_line(error)}") from error


def _vocab_txt_kind(path: Path, config: Mapping[str, Any]) -> VocabularyKind:
    named = config.get("tokenizer_class")
    if named:
        esm = named == "EsmTokenizer"
        return VocabularyKind.WORD_LEVEL if esm else VocabularyKind.WORDPIECE
    tokens = set(path.read_text(encoding="utf-8").splitlines())
    if {"[CLS]", "[UNK]"} & tokens or any(t.startswith("##") for t in tokens):
        return VocabularyKind.WORDPIECE
    if "<unk>" in tokens and {"<cls>", "<eos>"} & tokens:
        return VocabularyKind.WORD_LEVEL
    raise _refuse(
        f"{path} holds neither word pieces ([CLS], [UNK], ##) nor <unk> with <cls> "
        "or <eos>: add its tokenizer_config.json or ship a tokenizer.json"
    )


def read_vocabulary(source: Path) -> Vocabulary:
    """Read which vocabulary the file or folder ``source`` holds, or refuse it."""
    source = Path(source)
    if source.is_dir():
        return _read_folder(source)
    if not source.is_file():
        raise _refuse(f"no tokenizer at {source}: give {_ACCEPTED}")
    if source.name in ("vocab.json", "merges.txt"):
        raise _refuse(
            f"{source.name} is half of a BPE vocabulary: give the folder "
            "holding vocab.json and merges.txt"
        )
    if source.suffix == ".txt":
        return Vocabulary(_vocab_txt_kind(source, {}), source, {"vocab": source})
    if source.suffix == ".json":
        return Vocabulary(VocabularyKind.TOKENIZER_JSON, source, {"tokenizer": source})
    if source.suffix == ".model":
        return Vocabulary(VocabularyKind.SENTENCEPIECE, source, {"model": source})
    raise _refuse(f"tracebloc does not read {source.name}: give {_ACCEPTED}")


def _read_folder(folder: Path) -> Vocabulary:
    config_path = folder / "tokenizer_config.json"
    try:
        raw: object = {}
        if config_path.is_file():
            raw = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"it holds a {type(raw).__name__}")
    except ValueError as error:
        reason = f"{config_path} is not a JSON object: {_one_line(error)}"
        raise _refuse(reason) from error
    config = cast("dict[str, Any]", raw)
    if (folder / TOKENIZER_FILE).is_file():
        files = {"tokenizer": folder / TOKENIZER_FILE}
        return Vocabulary(VocabularyKind.TOKENIZER_JSON, folder, files, config)
    if "characters" in config or config.get("tokenizer_class") in _CHARACTER_CLASSES:
        return Vocabulary(VocabularyKind.CHARACTER, folder, {}, config)
    models = sorted(folder.glob("*.model"))
    if len(models) > 1:
        names = ", ".join(model.name for model in models)
        raise _refuse(f"{folder} holds more than one SentencePiece model: {names}")
    if models:
        files = {"model": models[0]}
        return Vocabulary(VocabularyKind.SENTENCEPIECE, folder, files, config)
    if (folder / "vocab.json").is_file() and (folder / "merges.txt").is_file():
        files = {"vocab": folder / "vocab.json", "merges": folder / "merges.txt"}
        return Vocabulary(VocabularyKind.BPE, folder, files, config)
    if (folder / "vocab.txt").is_file():
        kind = _vocab_txt_kind(folder / "vocab.txt", config)
        return Vocabulary(kind, folder, {"vocab": folder / "vocab.txt"}, config)
    raise _refuse(f"{folder} holds no vocabulary: give {_ACCEPTED}")


def _class_name(vocabulary: Vocabulary) -> str:
    """The class the config names, else the kind's usual one."""
    if vocabulary.config.get("tokenizer_class"):
        return str(vocabulary.config["tokenizer_class"])
    if vocabulary.kind is VocabularyKind.BPE:
        vocab = vocabulary.files["vocab"].read_text(encoding="utf-8")
        return "RobertaTokenizer" if '"<s>"' in vocab else "GPT2Tokenizer"
    usual = {VocabularyKind.WORDPIECE: "BertTokenizer"}
    usual[VocabularyKind.WORD_LEVEL] = "EsmTokenizer"
    return usual.get(vocabulary.kind, "T5Tokenizer")


def _is_uncased(vocab_txt: Path) -> bool:
    """No upper-case token outside the special tokens."""
    special = re.compile(r"\[[A-Z_0-9]+\]|<[^<>]+>")
    tokens = vocab_txt.read_text(encoding="utf-8").splitlines()
    tokens = [token for token in tokens if not special.fullmatch(token)]
    return all(token.lower() == token for token in tokens)


def _importable(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except ModuleNotFoundError:
        return False


def _load(vocabulary: Vocabulary, name: str) -> Any:
    """Transformers' ``name`` read from copies of the files, renamed as it expects."""
    import transformers

    tokenizer_class: Any = getattr(transformers, name, None)
    if not hasattr(tokenizer_class, "from_pretrained"):
        raise _refuse(
            f"{name}, the tokenizer {vocabulary.source} names, is the model's own "
            "code, not a transformers class, and tracebloc does not run it"
        )
    needed = (("sentencepiece", "sentencepiece"), ("protobuf", "google.protobuf"))
    missing = [package for package, module in needed if not _importable(module)]
    if vocabulary.kind is VocabularyKind.SENTENCEPIECE and missing:
        install = " ".join(missing)
        raise _refuse(f"reading a SentencePiece .model needs: pip install {install}")
    expected = getattr(tokenizer_class, "vocab_files_names", {})
    role_key = {"vocab": "vocab_file", "model": "vocab_file", "merges": "merges_file"}
    kwargs: dict[str, Any] = {"trust_remote_code": False}
    if vocabulary.kind is VocabularyKind.WORDPIECE:
        if "do_lower_case" not in vocabulary.config:
            kwargs["do_lower_case"] = _is_uncased(vocabulary.files["vocab"])
    with tempfile.TemporaryDirectory() as staged:
        for role, path in vocabulary.files.items():
            target = expected.get(role_key[role], path.name)
            shutil.copyfile(path, Path(staged) / target)
        for config_file in _CONFIGS:
            if (vocabulary.source / config_file).is_file():
                shutil.copy(vocabulary.source / config_file, staged)
        try:
            return tokenizer_class.from_pretrained(staged, **kwargs)
        except Exception as error:  # noqa: BLE001 - any load failure is the refusal
            raise _refuse(
                f"transformers cannot read {vocabulary.source} as {name}: "
                f"{_one_line(error)}"
            ) from error


def _characters(vocabulary: Vocabulary) -> tuple[str, ...]:
    return tuple(vocabulary.config.get("characters") or _HYENA_CHARACTERS)


def _character_vocab(characters: Sequence[str]) -> dict[str, int]:
    vocab = {token: index for index, token in enumerate(_CHARACTER_SPECIALS)}
    offset = len(_CHARACTER_SPECIALS)
    vocab.update({char: index + offset for index, char in enumerate(characters)})
    return vocab


def _character_tokenizer(characters: Sequence[str]) -> Any:
    from tokenizers import AddedToken, Regex, Tokenizer, models, processors
    from tokenizers.pre_tokenizers import Split

    vocab = _character_vocab(characters)
    tokenizer = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    tokenizer.pre_tokenizer = Split(Regex(r"[\s\S]"), behavior="isolated")
    specials = [t for t in _CHARACTER_SPECIALS if t != _CHARACTER_UNSPLIT]
    # tokenizers' stub leaves the token list's element type open.
    tokenizer.add_special_tokens([AddedToken(t, normalized=False) for t in specials])  # pyright: ignore[reportUnknownMemberType]
    edges = [("[SEP]", vocab["[SEP]"])]
    tokenizer.post_processor = processors.TemplateProcessing(
        single="$A [SEP]", pair="$A [SEP] $B:1 [SEP]:1", special_tokens=edges
    )
    return tokenizer


def _word_level_tokenizer(original: Any) -> Any:
    """Whole-token matching, as transformers' ``EsmTokenizer`` does it."""
    from tokenizers import AddedToken, Tokenizer, models, processors
    from tokenizers.pre_tokenizers import WhitespaceSplit

    vocab = dict(original.get_vocab())
    roles = ("unk_token", "cls_token", "pad_token", "mask_token", "eos_token")
    specials = [getattr(original, role) for role in roles]
    specials = [token for token in specials if token is not None and token in vocab]
    tokenizer = Tokenizer(models.WordLevel(vocab, unk_token=original.unk_token))
    tokenizer.pre_tokenizer = WhitespaceSplit()
    # tokenizers' stub leaves the token lists' element type open.
    tokenizer.add_special_tokens([AddedToken(t, normalized=False) for t in specials])  # pyright: ignore[reportUnknownMemberType]
    others = [AddedToken(t, normalized=False) for t in vocab if t not in specials]
    tokenizer.add_tokens(others)  # pyright: ignore[reportUnknownMemberType]
    cls, eos = original.cls_token, original.eos_token
    single, pair = f"{cls} $A", f"{cls} $A $B:1"
    if eos is not None:
        single, pair = f"{cls} $A {eos}", f"{cls} $A {eos} $B:1 {eos}:1"
    edges = [(token, vocab[token]) for token in (cls, eos) if token is not None]
    tokenizer.post_processor = processors.TemplateProcessing(
        single=single, pair=pair, special_tokens=edges
    )
    return tokenizer


def generate_tokenizer_json(source: Path, workdir: Path) -> Path:
    """Write ``workdir/tokenizer.json`` from the vocabulary at ``source``.

    ``source`` is a file or folder (see :func:`read_vocabulary`). Raises
    :class:`ConversionRefusedError`, naming the cause, when it cannot convert.
    """
    from tokenizers import Tokenizer

    vocabulary = read_vocabulary(source)
    pad_token: str | None = None
    if vocabulary.kind is VocabularyKind.TOKENIZER_JSON:
        tokenizer = _read(vocabulary.files["tokenizer"], Tokenizer.from_file)
        pad_token = declared_padding(vocabulary.config)
    elif vocabulary.kind is VocabularyKind.CHARACTER:
        tokenizer = _character_tokenizer(_characters(vocabulary))
        pad_token = vocabulary.config.get("pad_token") or "[PAD]"
    else:
        original = _load(vocabulary, _class_name(vocabulary))
        pad_token = original.pad_token
        if vocabulary.kind is VocabularyKind.WORD_LEVEL:
            tokenizer = _word_level_tokenizer(original)
        elif getattr(original, "backend_tokenizer", None) is not None:
            tokenizer = Tokenizer.from_str(original.backend_tokenizer.to_str())
        else:
            name = type(original).__name__
            raise _refuse(f"{name} exists in Python only, with no tokenizer.json form")
    designate_padding(tokenizer, pad_token)
    workdir.mkdir(parents=True, exist_ok=True)
    target = workdir / TOKENIZER_FILE
    tokenizer.save(str(target))
    return target


Encode = Callable[[str], list[int]]

#: An encoder of the original: its name, and whether it adds the special tokens.
_Reference = tuple[str, Encode, bool]


def _chunks(specials: Mapping[str, int], text: str) -> Iterator[tuple[bool, str]]:
    """``text`` split around ``specials``, longest first: ``(is_special, piece)``."""
    if not specials:
        yield False, text
        return
    ordered = sorted(specials, key=len, reverse=True)
    pattern = "(" + "|".join(map(re.escape, ordered)) + ")"
    for index, piece in enumerate(re.split(pattern, text)):
        yield bool(index % 2), piece


def _around(specials: Mapping[str, int], encode_piece: Encode) -> Encode:
    """Encode ``specials`` whole and every piece between them with ``encode_piece``."""

    def encode(text: str) -> list[int]:
        ids: list[int] = []
        for special, piece in _chunks(specials, text):
            ids.extend([specials[piece]] if special else encode_piece(piece))
        return ids

    return encode


def _character_reference(characters: Sequence[str]) -> Encode:
    """The character rule: special tokens whole, then one id per character."""
    vocab = _character_vocab(characters)
    specials = {t: vocab[t] for t in _CHARACTER_SPECIALS if t != _CHARACTER_UNSPLIT}
    unknown, sep = vocab["[UNK]"], vocab["[SEP]"]
    encode = _around(specials, lambda piece: [vocab.get(c, unknown) for c in piece])
    return lambda text: encode(text) + [sep]


def _references(vocabulary: Vocabulary) -> tuple[list[_Reference], list[str]]:
    """The original tokenizer's encoders, and its tokens: an implementation
    without ``tokenizers`` where one exists (ESM's and BERT's in pure Python,
    ``sentencepiece``), a folder's ``tokenizer.json`` with its config applied, and
    a character tokenizer's rule, as it ships as code."""
    if vocabulary.kind is VocabularyKind.TOKENIZER_JSON:
        path = vocabulary.files["tokenizer"]
        name, loaded = path.name, _from_file(path)
        tokens = list(loaded.get_vocab())
        if vocabulary.source.is_dir():
            folder, config = vocabulary.source, vocabulary.config
            name, loaded, tokens = folder_reference(folder, config, loaded, _CONFIGS)
        encode: Callable[[str], list[int]] = lambda text: list(loaded.encode(text))  # noqa: E731
        return [(name, encode, True)], tokens
    if vocabulary.kind is VocabularyKind.CHARACTER:
        characters = _characters(vocabulary)
        reference = ("the character rule", _character_reference(characters), True)
        return [reference], list(_character_vocab(characters))
    name = _class_name(vocabulary)
    loaded = _load(vocabulary, name)
    if vocabulary.kind is VocabularyKind.WORDPIECE and name in _BERT_CLASSES:
        from transformers.models.bert import tokenization_bert_legacy as legacy

        roles = ("unk_token", "sep_token", "pad_token", "cls_token", "mask_token")
        options = ("do_lower_case", "tokenize_chinese_chars", "strip_accents")
        kwargs = {option: getattr(loaded, option) for option in roles + options}
        loaded = legacy.BertTokenizerLegacy(str(vocabulary.files["vocab"]), **kwargs)
    # transformers' ``encode`` leaves parts of its signature untyped.
    encode: Callable[[str], list[int]] = lambda text: list(loaded.encode(text))  # noqa: E731  # pyright: ignore[reportUnknownMemberType]
    references: list[_Reference] = [(type(loaded).__name__, encode, True)]
    if vocabulary.kind is VocabularyKind.SENTENCEPIECE:
        import sentencepiece

        model = str(vocabulary.files["model"])
        processor = sentencepiece.SentencePieceProcessor(model_file=model)
        spm = _around(dict(loaded.added_tokens_encoder), processor.encode)
        references.append(("sentencepiece", spm, False))
    return references, list(loaded.get_vocab())


def _from_file(path: Path) -> Any:
    """``path`` as the platform loads it: on its own, no config beside it."""
    from transformers import PreTrainedTokenizerFast

    return _read(path, lambda file: PreTrainedTokenizerFast(tokenizer_file=file))


_ALPHABETS = (
    "ACDEFGHIKLMNPQRSTVWYXBUZO",  # amino acids
    "ACGTN",  # nucleotides
    "CNOSPFIBrcnos()[]=#@+-/\\%0123456789",  # SMILES
    "acdefghiklmnpqrstvwy",  # lower-case residues
)
_WORDS = (
    "the", "quick", "brown", "fox", "jumps", "over", "a", "lazy", "dog",
    "Protein", "binds", "DNA", "cell", "gene", "expression", "naïve", "café",
    "Straße", "日本語", "😀", "1e-3", "3.14", "can't", "U.S.A.", "x2", "--",
)  # fmt: skip
_SEPARATORS = (" ", "  ", "\t", "\n", ", ", ". ")
_EDGES = ("", " ", "A", "a", "\n", "  leading and trailing  ")


def fixed_sample(tokens: Sequence[str], size: int = SAMPLE_SIZE) -> list[str]:
    """``size`` texts, the same for the same ``tokens``: residue and nucleotide
    runs, SMILES, words in several scripts, the vocabulary's pieces, mixtures."""
    rng = random.Random(_SAMPLE_SEED)
    bare = {t.replace("##", "").replace("Ġ", " ").replace("▁", " ") for t in tokens}
    pieces = sorted(piece for piece in bare if piece) or list(_ALPHABETS[0])
    everything = "".join(_ALPHABETS) + " .,;:!?'\"\t\n" + "".join(_WORDS)
    texts: list[str] = list(_EDGES[:size])
    while len(texts) < size:
        length, style = rng.randint(1, 48), len(texts) % 5
        if style == 0:
            text = "".join(rng.choices(rng.choice(_ALPHABETS), k=length))
        elif style == 1:
            text = " ".join(rng.choices(rng.choice(_ALPHABETS), k=length))
        elif style == 2:
            words = rng.choices(_WORDS, k=length // 3 + 1)
            text = rng.choice(_SEPARATORS).join(words)
        elif style == 3:
            separator = rng.choice(("", *_SEPARATORS))
            text = separator.join(rng.choices(pieces, k=length // 2 + 1))
        else:
            text = "".join(rng.choices(everything, k=length))
        texts.append(text)
    return texts


def _first_difference(original: Sequence[int], generated: Sequence[int]) -> int | None:
    """The first position the two id lists differ at, or ``None`` when equal."""
    for position, (left, right) in enumerate(zip(original, generated, strict=False)):
        if left != right:
            return position
    if len(original) != len(generated):
        return min(len(original), len(generated))
    return None


def _at(ids: Sequence[int], position: int) -> str:
    return f"id {ids[position]}" if position < len(ids) else "no more ids"


def check_token_ids(
    original: Path, generated: Path, *, samples: Sequence[str] = ()
) -> CheckFinding:
    """Check that ``generated``, the package's ``tokenizer.json``, gives the ids of
    ``original``, the peer's tokenizer file or folder, on :func:`fixed_sample` and
    on ``samples`` from the peer's data. The finding fails, never raises: on the
    first id that differs, naming its text and position, and on any load or
    encoding error."""
    try:
        references, tokens = _references(read_vocabulary(Path(original)))
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        return CheckFinding(CHECK_NAME, False, f"the original: {_one_line(error)}")
    try:
        tokenizer = _from_file(Path(generated))
    except Exception as error:  # noqa: BLE001 - the check reports, never raises
        detail = f"the generated file: {_one_line(error)}"
        return CheckFinding(CHECK_NAME, False, detail)
    fixed, file_name = fixed_sample(tokens), f"the generated {Path(generated).name}"
    for index, text in enumerate([*fixed, *samples]):
        shown = repr(text)
        shown = shown if len(shown) <= 62 else shown[:59] + "..."
        label = f"fixed sample {index}" if index < len(fixed) else ""
        label = label or f"your sample {index - len(fixed)}"
        for name, encode, specials in references:
            try:
                want = encode(text)
                got = list(tokenizer.encode(text, add_special_tokens=specials))
            except Exception as error:  # noqa: BLE001 - the check reports, never raises
                detail = f"{label} {shown}: encoding raised {_one_line(error)}"
                return CheckFinding(CHECK_NAME, False, detail)
            position = _first_difference(want, got)
            if position is not None:
                detail = f"{label} {shown}: at position {position} {name} gives "
                detail += f"{_at(want, position)} and {file_name} gives "
                detail += _at(got, position)
                return CheckFinding(CHECK_NAME, False, detail)
    names = " and ".join(name for name, _, _ in references)
    detail = f"{len(fixed) + len(samples)} texts give identical ids under {names}"
    return CheckFinding(CHECK_NAME, True, detail)
