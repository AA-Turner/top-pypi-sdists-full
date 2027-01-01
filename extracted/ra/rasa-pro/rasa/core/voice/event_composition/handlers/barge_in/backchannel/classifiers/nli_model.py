"""ONNX natural-language-inference model used by the backchannel classifiers."""

from __future__ import annotations

from typing import Any, Optional, Sequence

from .constants import (
    ATTENTION_MASK,
    INPUT_IDS,
    NLI_ENTAILMENT_INDEX_BY_MODEL_CLASS,
    TOKEN_TYPE_IDS,
)

_Pair = tuple[str, str]


class NliModel:
    """An ONNX NLI cross-encoder scoring premise/hypothesis entailment.

    Args:
        session: Open ONNX session for this model's file.
        tokenizer: Tokenizer that encodes a premise and a hypothesis as one
            pair.
        entailment_index: Index of the entailment label in the model's logits.
            Taken from ``NLI_ENTAILMENT_INDEX_BY_MODEL_CLASS`` for the Transformers
            architecture in ``config.json``. DeBERTa v2 uses ``0`` and
            ModernBERT uses ``1``.
        label_count: Number of labels in the ``id2label`` map of that config.
        pad_token: Pad token for this tokenizer. When omitted, ``pad_token_id``
            is ``0``.
    """

    def __init__(
        self,
        session: Any,
        tokenizer: Any,
        entailment_index: int,
        label_count: int,
        *,
        pad_token: Optional[str] = None,
    ) -> None:
        self._session = session
        self._tokenizer = tokenizer
        self._entailment_index = entailment_index
        self.label_count = label_count
        self._pad_token = pad_token
        self._input_names = {model_input.name for model_input in session.get_inputs()}

    @property
    def pad_token_id(self) -> int:
        """Return the pad id for this tokenizer.

        A token passed to the constructor wins. Otherwise the id is ``0``.
        """
        if self._pad_token is None:
            return 0
        pad_id = self._tokenizer.token_to_id(self._pad_token)
        if pad_id is None:
            raise ValueError(f"Tokenizer has no pad token {self._pad_token!r}.")
        return int(pad_id)

    @staticmethod
    def entailment_index_for(model_class: str) -> int:
        """Return the registered entailment logit index for ``model_class``."""
        try:
            return NLI_ENTAILMENT_INDEX_BY_MODEL_CLASS[model_class]
        except KeyError:
            raise ValueError(
                f"No entailment index is registered for model class {model_class!r}."
            ) from None

    def entailment_probability(self, premise: str, hypothesis: str) -> float:
        """Return the softmax probability that ``premise`` entails ``hypothesis``."""
        return self.entailment_probabilities(((premise, hypothesis),))[0]

    def entailment_probabilities(self, pairs: Sequence[_Pair]) -> list[float]:
        """Return P(entailment) for each pair from one session run.

        ``pairs`` is one or more premise/hypothesis pairs. Padding must be
        enabled when those pairs have different lengths. Each probability is a
        softmax over that pair's labels, read at the entailment index.
        """
        import numpy as np

        encodings = self._tokenizer.encode_batch(list(pairs))
        feed = {
            INPUT_IDS: np.array(
                [encoding.ids for encoding in encodings], dtype=np.int64
            ),
            ATTENTION_MASK: np.array(
                [encoding.attention_mask for encoding in encodings], dtype=np.int64
            ),
        }
        if TOKEN_TYPE_IDS in self._input_names:
            feed[TOKEN_TYPE_IDS] = np.array(
                [encoding.type_ids for encoding in encodings], dtype=np.int64
            )
        logits = self._session.run(None, feed)[0]
        shifted = logits - logits.max(axis=1, keepdims=True)
        exponentials = np.exp(shifted)
        probabilities = exponentials[:, self._entailment_index] / exponentials.sum(
            axis=1
        )
        return [float(probability) for probability in probabilities]
