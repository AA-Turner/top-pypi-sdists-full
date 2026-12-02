"""The pad token a tokenizer.json names, which is loaded with no config beside it."""

from __future__ import annotations

from typing import Any, Mapping, cast


def designate_padding(tokenizer: Any, pad_token: str | None) -> None:
    """Name the pad token in the file, which is loaded with no config beside it."""
    from tracebloc.utils.tokenizer_checks import PAD_TOKEN_FORMS

    if tokenizer.padding is not None:
        return
    vocab = tokenizer.get_vocab()
    forms = (pad_token, *PAD_TOKEN_FORMS)
    chosen = next((form for form in forms if form and form in vocab), None)
    if chosen is not None:
        tokenizer.enable_padding(pad_id=vocab[chosen], pad_token=chosen)


def declared_padding(config: Mapping[str, Any]) -> str | None:
    """The ``pad_token``, else the ``eos_token``, a ``tokenizer_config.json`` declares."""
    for role in ("pad_token", "eos_token"):
        declared: object = config.get(role)
        if isinstance(declared, Mapping):
            declared = cast("Mapping[str, object]", declared).get("content")
        if isinstance(declared, str) and declared:
            return declared
    return None
