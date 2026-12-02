"""The special-token contract and the tokenizer checks an NLP upload runs."""

from collections.abc import Iterable, Sequence
from typing import Any, cast

from transformers import AutoTokenizer

from tracebloc.utils.declared_cls import cls_token_forms
from tracebloc.utils.errors import format_exception
from tracebloc.utils.nlp_model_probes import (
    _resolve_model_embedding_vocab,  # pyright: ignore[reportPrivateUsage]
)

#: The user's NLP model: typed only by its model file.
UserModel = Any


# Used as the synthetic-data tokenizer fallback when the user-provided
# ``model_id`` can't be resolved on HuggingFace Hub. See
# ``text_dummy_dataset`` for context. Only the HF (``tokenizer_id``) path
# falls back; a contributor ``tokenizer.json`` is loaded strictly from file.
_FALLBACK_TOKENIZER = "bert-base-uncased"

# Required special tokens per NLP task (#805). Each requirement is a ROLE
# with its accepted surface forms — BERT bracket names, sentencepiece/BPE
# angle names, ESM's <cls>/<eos>, GPT pad-via-eos are all tokenizers we ship;
# the literal-BERT-string rule rejected every non-WordPiece tokenizer.
PAD_TOKEN_FORMS = ("[PAD]", "<pad>", "<|endoftext|>", "</s>")
MASK_TOKEN_FORMS = ("[MASK]", "<mask>")
CLS_TOKEN_FORMS, SEP_TOKEN_FORMS = ("[CLS]", "<s>", "<cls>"), ("[SEP]", "</s>", "<eos>")
UNK_TOKEN_FORMS = ("[UNK]", "<unk>")
MLM_REQUIRED_SPECIAL_TOKENS = (MASK_TOKEN_FORMS, PAD_TOKEN_FORMS)
CLASSIFICATION_REQUIRED_SPECIAL_TOKENS = (PAD_TOKEN_FORMS, CLS_TOKEN_FORMS, SEP_TOKEN_FORMS, UNK_TOKEN_FORMS)
# Causal LM / seq2seq / embeddings are self-supervised: no mask/structural
# tokens needed, but the federation pads every batch, so a pad-role token
# must exist in the shipped vocab (HF tokenizers lacking one: pad=eos).
CAUSAL_LM_REQUIRED_SPECIAL_TOKENS = (PAD_TOKEN_FORMS,)
SEQ2SEQ_REQUIRED_SPECIAL_TOKENS = (PAD_TOKEN_FORMS,)
EMBEDDINGS_REQUIRED_SPECIAL_TOKENS = (PAD_TOKEN_FORMS,)


def validate_tokenizer_requirement(
    model: UserModel, tokenizer_path: str | None, tokenizer_id: str | None, task_label: str
) -> None:
    """Enforce the mandatory-tokenizer contract for federated NLP (#805).

    A federated NLP experiment never starts without a tokenizer, so the
    contributor must supply one at upload — there is no data-staged fallback:

    - Non-HF model (a bare ``nn.Module``, no ``.config``) → a contributor
      ``tokenizer.json`` is mandatory.
    - HF model (has ``.config``) → a shipped ``tokenizer.json`` OR a
      ``tokenizer_id``. The file is the offline path: hub-id constants are
      rejected, so migrated hub models ship ``<model>_tokenizer.json`` instead.

    Raises ``ValueError`` with an actionable message when missing.
    """
    is_hf_model = hasattr(model, "config")
    if is_hf_model:
        if not tokenizer_id and not tokenizer_path:
            raise ValueError(
                f"{task_label} HuggingFace models must ship a tokenizer.json "
                f"(tokenizer='...' to upload_model, or a <model>_tokenizer.json "
                f"sibling). A federated run "
                f"distributes one tokenizer to every site; it cannot be left "
                f"implicit."
            )
    else:
        if not tokenizer_path:
            raise ValueError(
                f"{task_label} custom (non-HuggingFace) models must ship a "
                f"tokenizer.json with the model. Pass it via "
                f"user.upload_model(..., tokenizer='tokenizer.json') or place "
                f"a tokenizer.json next to your model file. It is distributed "
                f"to every site as the single source of truth — there is no "
                f"data-staged fallback."
            )


def _tokenizer_vocab_length(tok_id: str) -> int | None:
    """Upper bound on token ids the tokenizer can emit, or ``None``.

    ``len(tokenizer)`` is the true bound: it counts added/special tokens that
    ``.vocab_size`` excludes, so a tokenizer with extra tokens can still emit
    ids ``>= vocab_size``. Bounding on ``vocab_size`` would pass a model that
    then crashes mid-training on those higher ids. Fall back to ``vocab_size``
    only when the tokenizer has no length; ``None`` if it can't be loaded.
    """
    try:
        tok: Any = cast(Any, AutoTokenizer.from_pretrained(tok_id))  # pyright: ignore[reportUnknownMemberType]
    except (OSError, ValueError, ImportError):
        return None
    try:
        return len(tok)
    except TypeError:
        return getattr(tok, "vocab_size", None)


def _assert_padding_token_resolves(tokenizer_path: str) -> None:
    """Fail upload if a contributor ``tokenizer.json`` resolves no padding token
    when loaded the way the client loads it (#805).

    Every NLP task the SDK supports (text/token classification, MLM, causal LM)
    pads its batches, so training aborts on the edge with "Tokenizer has neither
    pad_token nor eos_token" the moment no padding token resolves. The trap: a
    contributor tokenizer is distributed as a bare ``tokenizer.json`` (no
    ``tokenizer_config.json``) and the client loads it with
    ``PreTrainedTokenizerFast(tokenizer_file=...)`` and *no* extra kwargs. A file
    saved via ``backend_tokenizer.save()`` carries ``[PAD]`` in its vocab but no
    pad-token *designation*, so on that standalone load both ``pad_token`` and
    ``eos_token`` come back ``None`` — even though the vocab-presence check
    (:func:`validate_custom_tokenizer_file`) passed. Reproduce that exact load
    here and require one of them to resolve.

    ``_load_smoke_tokenizer`` masks this during the SDK smoke-train because it
    passes ``pad_token="[PAD]"`` explicitly; the client does not, so the guard
    lives here, at upload time.
    """
    from transformers import PreTrainedTokenizerFast

    client_tok = PreTrainedTokenizerFast(tokenizer_file=tokenizer_path)
    if client_tok.pad_token is None and client_tok.eos_token is None:
        raise ValueError(
            f"Contributor tokenizer '{tokenizer_path}' resolves no pad_token or "
            f"eos_token when loaded as a standalone tokenizer.json (it is "
            f"distributed without tokenizer_config.json). Batched training "
            f"requires a padding token. Bake padding into the file before "
            f"saving — e.g. "
            f"`tok.backend_tokenizer.enable_padding(pad_id=<id of [PAD]>, "
            f"pad_token='[PAD]')` then "
            f"`tok.backend_tokenizer.save('tokenizer.json')` — or set eos_token. "
            f"([PAD] being present in the vocab is not sufficient.)"
        )


def validate_custom_tokenizer_file(
    model: UserModel,
    tokenizer_path: str,
    required_special_tokens: Iterable[str | Sequence[str]],
) -> None:
    """Validate a contributor-supplied ``tokenizer.json`` against an NLP model.

    Mirrors :func:`validate_tokenizer_fits_embedding` but reads the tokenizer
    from a local file rather than the HuggingFace Hub — used when a contributor
    uploads a custom (non-HF) tokenizer with the model (issue #748/#805). Three
    checks:

    1. The vocabulary must satisfy every ROLE in ``required_special_tokens``
       (a tuple of accepted surface forms, one of which must be present;
       MLM needs mask+pad, classification pad/cls/sep/unk). The client
       refuses to add them
       dynamically (doing so would mint ids at ``>= vocab_size`` and crash the
       embedding lookup), so a tokenizer missing any is unusable downstream.
    2. A pad/eos token must actually *resolve* when the file is loaded the way
       the client loads it — standalone, with no ``tokenizer_config.json``.
       ``[PAD]`` being present in the vocab (check 1) is not enough; see
       :func:`_assert_padding_token_resolves`.
    3. The tokenizer's id space must fit inside the model's embedding table,
       same CUDA-index-out-of-bounds reasoning as the HF check.

    Raises ``ValueError`` on any failure. No-op on the vocab-fit check when
    the model's embedding capacity can't be determined.
    """
    from tokenizers import Tokenizer

    try:
        raw_tokenizer = Tokenizer.from_file(tokenizer_path)
    except Exception as e:
        raise ValueError(
            f"Could not load tokenizer file '{tokenizer_path}': "
            f"{format_exception(e)}. It must be a valid HuggingFace "
            f"``tokenizers`` tokenizer.json."
        ) from e

    vocab = raw_tokenizer.get_vocab()
    # Each requirement is a ROLE of accepted forms; CLS's is the tokenizer's own.
    cls = cls_token_forms(tokenizer_path, CLS_TOKEN_FORMS)
    roles = ((t,) if isinstance(t, str) else tuple(t) for t in required_special_tokens)
    role_groups = [cls if g == CLS_TOKEN_FORMS else g for g in roles]
    missing = [g for g in role_groups if not any(f in vocab for f in g)]
    if missing:
        wanted = "; ".join(" or ".join(g) for g in missing)
        raise ValueError(
            f"Custom tokenizer '{tokenizer_path}' is missing required special "
            f"token(s): needs {wanted}. The client never adds them "
            f"dynamically (ids past the embedding table crash training)."
        )

    _assert_padding_token_resolves(tokenizer_path)

    model_emb_vocab = _resolve_model_embedding_vocab(model)
    if model_emb_vocab is None:
        return
    # Bound on the highest id the tokenizer can emit, not the vocab *count*:
    # ``tokenizers`` files may have non-contiguous ids (added tokens, gaps), so
    # ``len(get_vocab())`` can be smaller than ``max(id) + 1`` and would let an
    # undersized embedding pass here only to hit a CUDA index-out-of-bounds at
    # training time. Mirrors the HF path's ``len(tokenizer)`` upper bound.
    tok_vocab = (max(vocab.values()) + 1) if vocab else 0
    if tok_vocab > model_emb_vocab:
        raise ValueError(
            f"Custom tokenizer '{tokenizer_path}' can emit token ids up to "
            f"{tok_vocab - 1} but the model's embedding table only supports "
            f"{model_emb_vocab} tokens. Token IDs {model_emb_vocab}–"
            f"{tok_vocab - 1} would cause CUDA index-out-of-bounds errors "
            f"during training. Either increase the model's vocab_size to "
            f"{tok_vocab} or ship a tokenizer whose ids stay below "
            f"{model_emb_vocab}."
        )


def validate_tokenizer_fits_embedding(model: UserModel, model_id_llm: str | None) -> None:
    """Fail upload if the training tokenizer can emit ids beyond the model's
    embedding table — the #1 cause of CUDA index-out-of-bounds asserts (with
    a misleading async traceback) mid-training for NLP models.

    The upload dummy texts use only common words (low ids), so without this
    an undersized embedding passes upload and crashes on real data. Shared by
    the MLM and token-classification validators (both tokenize with
    ``model_id_llm`` → ``bert-base-uncased`` fallback). No-op when the
    embedding size or tokenizer can't be determined.
    """
    model_emb_vocab = _resolve_model_embedding_vocab(model)
    if model_emb_vocab is None:
        return
    tok_id = model_id_llm or _FALLBACK_TOKENIZER
    tok_vocab = _tokenizer_vocab_length(tok_id)
    if tok_vocab is not None and tok_vocab > model_emb_vocab:
        raise ValueError(
            f"Tokenizer '{tok_id}' has {tok_vocab} tokens but the model's "
            f"embedding table only supports {model_emb_vocab} tokens. Token "
            f"IDs {model_emb_vocab}–{tok_vocab - 1} from the tokenizer will "
            f"cause CUDA index-out-of-bounds errors during training. Either "
            f"increase the model's vocab_size to {tok_vocab} or use a "
            f"tokenizer with at most {model_emb_vocab} tokens."
        )
