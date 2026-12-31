"""LoraConfig — LoRA hyperparameter state extracted from LinkModelDataset.

Part of SDK.3 (god-class decomposition). Holds the five LoRA fields
(``lora_enable``, ``lora_r``, ``lora_alpha``, ``lora_dropout``,
``q_lora``) and input validation for them.

Scope note: the facade's ``set_lora_parameters()`` also runs a small
PyTorch validation training loop that pulls from a dozen facade
attributes (model, weights, tmp_path, client, ...). That
orchestration stays on the facade and will move with the experiment-
submission refactor (SDK.3f). This config owns *what LoRA is
configured to*, not *how to validate it end-to-end*.

:class:`LinkModelDataset` composes one of these as ``self.__lora``
and delegates the storage side of its two LoRA-related methods.
"""

from __future__ import annotations

from typing import Any, Callable

from tracebloc.utils.constants import (
    CAUSAL_LANGUAGE_MODELING,
    EMBEDDINGS,
    MASKED_LANGUAGE_MODELING,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    SEQ2SEQ,
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
)

# Upper bound on the LoRA rank. Practical ranks are 8-256 (the default is
# 8); a rank in the thousands builds adapter matrices larger than the base
# model and exhausts memory during the validation training loop (a rank of
# 100000 on a BERT-sized model OOM-kills the process). Cap it generously.
MAX_LORA_R = 1024
DEFAULT_LORA_R = 8
DEFAULT_LORA_ALPHA = 16

#: The tasks the engine trains with LoRA (each one's ``peft_strategy``), and so
#: the only ones ``enable_lora`` accepts.
LORA_CATEGORIES = (
    TEXT_CLASSIFICATION,
    TOKEN_CLASSIFICATION,
    SENTENCE_PAIR_CLASSIFICATION,
    MULTI_LABEL_TEXT_CLASSIFICATION,
    TEXT_REGRESSION,
    MASKED_LANGUAGE_MODELING,
    CAUSAL_LANGUAGE_MODELING,
    SEQ2SEQ,
    EMBEDDINGS,
)

#: A converted model with more parameters than this trains with LoRA unless
#: the peer turns it off: fine-tuning every weight of a large converted
#: backbone is what runs out of memory first. RFC-0309 decision 6 (G13),
#: "about 300M parameters".
LORA_DEFAULT_MIN_PARAMETERS = 300_000_000


def parameter_count(model: Any) -> int | None:
    """Every parameter of a PyTorch ``model``, trainable or not; ``None`` if unreadable."""
    try:
        return sum(int(p.numel()) for p in model.parameters())
    except Exception:  # noqa: BLE001 - the user's model's own parameters()
        return None


def lora_by_default(*, converted: bool, category: str, model: Any) -> bool:
    """Whether the plan starts with LoRA on: a converted model over
    :data:`LORA_DEFAULT_MIN_PARAMETERS`, in a task the engine trains with LoRA."""
    if not converted or category not in LORA_CATEGORIES:
        return False
    count = parameter_count(model)
    return count is not None and count > LORA_DEFAULT_MIN_PARAMETERS


class LoraConfig:
    """LoRA hyperparameter state + input validation."""

    def __init__(
        self,
        *,
        on_valid: Callable[[str], None],
        on_invalid: Callable[[str, str], None],
        default_enable: bool = False,
    ) -> None:
        self._on_valid = on_valid
        self._on_invalid = on_invalid
        #: LoRA's state before the peer chooses: :func:`lora_by_default`.
        self._default_enable = default_enable

        self._lora_enable: bool = default_enable
        # 8 / 16 (alpha = 2 x r): the engine's own default
        # (core/parameters/pytorch.py) and the upload-time PEFT wrapper's
        # (tracebloc/upload/torch_nlp_base.py). 256 / 512 was far too high
        # for the models the zoo ships.
        self._lora_r: int = DEFAULT_LORA_R
        self._lora_alpha: int = DEFAULT_LORA_ALPHA
        self._lora_dropout: float = 0.05
        self._q_lora: bool = False

    def reset(self) -> None:
        """Reset every LoRA field to its post-``__init__`` default."""
        self._lora_enable = self._default_enable
        self._lora_r = DEFAULT_LORA_R
        self._lora_alpha = DEFAULT_LORA_ALPHA
        self._lora_dropout = 0.05
        self._q_lora = False

    # --- Validators / setters (names mirror the facade's public methods) ---

    def enable_lora(self, lora_enable: bool = False) -> None:
        """Turn LoRA on or off. Off clears a ``set_lora_parameters`` error: the
        plan no longer uses those values, and that setter does nothing while off."""
        assert isinstance(lora_enable, bool), "lora_enable must be a boolean."
        self._lora_enable = lora_enable
        if not lora_enable:
            self._on_valid("set_lora_parameters")

    def set_lora_parameters(
        self,
        lora_r: int,
        lora_alpha: int,
        lora_dropout: float,
        q_lora: bool,
    ) -> bool:
        """Validate + store LoRA params. Returns True on success.

        Returning a bool (rather than raising) lets the facade decide
        whether to proceed to the follow-up validation training loop,
        without having to catch exceptions across the sub-object
        boundary.
        """
        try:
            assert (
                isinstance(lora_r, int) and not isinstance(lora_r, bool) and lora_r > 0
            ), "lora_r must be a positive integer."
            assert lora_r <= MAX_LORA_R, (
                f"lora_r must be <= {MAX_LORA_R}. A larger rank builds LoRA "
                f"adapter matrices bigger than the base model and exhausts "
                f"memory during validation."
            )
            assert isinstance(lora_alpha, int) and lora_alpha > 0, (
                "lora_alpha must be a positive integer."
            )
            assert isinstance(lora_dropout, float) and 0 <= lora_dropout <= 1, (
                "lora_dropout must be a float between 0 and 1."
            )
            assert isinstance(q_lora, bool), "q_lora must be a boolean."

            self._lora_r = lora_r
            self._lora_alpha = lora_alpha
            self._lora_dropout = lora_dropout
            self._q_lora = q_lora

            self._on_valid("set_lora_parameters")
            return True
        except AssertionError as e:
            self._on_invalid("set_lora_parameters", str(e))
            return False

    def restore(self, parameters: dict[str, Any]) -> None:
        """Put back values :meth:`as_parameters_dict` returned earlier."""
        self._lora_r = parameters["lora_r"]
        self._lora_alpha = parameters["lora_alpha"]
        self._lora_dropout = parameters["lora_dropout"]
        self._q_lora = parameters["q_lora"]

    def as_parameters_dict(self) -> dict[str, Any]:
        """Pack the 4 tunable fields for downstream validation / HTTP."""
        return {
            "lora_r": self._lora_r,
            "lora_alpha": self._lora_alpha,
            "lora_dropout": self._lora_dropout,
            "q_lora": self._q_lora,
        }
