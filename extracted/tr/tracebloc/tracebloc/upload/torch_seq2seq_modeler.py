from typing import Any, cast

import torch

from tracebloc.upload.torch_nlp_base import TorchNLPModelerBase
from tracebloc.validation.pytorch_checks import (
    _MAX_VALIDATION_SEQ_LEN,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.utils.errors import format_exception
from tracebloc.utils.synthetic_self_supervised import (
    seq2seq_dummy_dataset,
)
from tracebloc.utils.tokenizer_checks import (
    SEQ2SEQ_REQUIRED_SPECIAL_TOKENS,
)


def _first_logits(outputs: Any) -> Any:
    """``outputs``' logits: its ``.logits``, a dict's ``"logits"``, or the first
    item of a non-empty tuple or list; anything else as it is."""
    logits = getattr(outputs, "logits", outputs)
    if isinstance(logits, dict):
        return cast(dict[str, Any], logits).get("logits", logits)
    if isinstance(logits, (tuple, list)):
        items = cast("tuple[Any, ...] | list[Any]", logits)
        return items[0] if items else items
    return logits


class TorchSeq2SeqModeler(TorchNLPModelerBase):
    """Upload-time functional check for PyTorch sequence-to-sequence models.

    Seq2seq is encoder-decoder generation (``AutoModelForSeq2SeqLM``-style,
    e.g. T5/BART). Like causal LM the model must produce **3D logits**
    ``(batch, target_seq_len, vocab_size)`` and is self-supervised (the smoke
    objective copies the source to the target, so labels are the unshifted
    ``input_ids``). Unlike causal LM there is **no external next-token shift**:
    HF seq2seq models build ``decoder_input_ids`` from ``labels`` internally
    (shift-right + decoder start token, with ``-100`` mapped to pad) and the
    decoder logits already align with the labels; the non-HF training branch
    teacher-forces the decoder and compares logits to labels directly. Positions
    labelled ``-100`` (padding) are ignored by the loss.

    Validates that the model:
    - Has nn.Embedding layers (word + position embeddings)
    - Declared vocab_size matches the model's actual embedding dimension
    - sequence_length does not exceed max_position_embeddings (512)
    - Produces 3D logits (batch, seq_len, vocab_size) from a seq2seq batch
    - Can complete a forward + backward pass with encoder + decoder inputs
    - Handles input_ids as Long tensors (required by nn.Embedding)
    """

    _task_label = "Seq2seq"
    _required_special_tokens = SEQ2SEQ_REQUIRED_SPECIAL_TOKENS
    _requires_embedding_layer = True
    _no_trainable_params_error = (
        "Model has no trainable parameters. Seq2seq models must "
        "have at least word embeddings and an LM head."
    )
    _no_embedding_error = (
        "Seq2seq model must contain at least one nn.Embedding "
        "layer (word embeddings). No nn.Embedding found in the "
        "model."
    )
    _no_linear_error = (
        "Seq2seq model has no nn.Linear layers. Models need "
        "at least an LM head (Linear projection to vocab_size) "
        "and Linear layers are required for LoRA fine-tuning."
    )

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        return seq2seq_dummy_dataset(
            model_id=(self.tokenizer_id or self.model_id_llm or "bert-base-uncased"),
            max_length=smoke_seq_len,
            tokenizer_path=getattr(self, "tokenizer_path", None),
        )

    @staticmethod
    def _forward_teacher_forced(
        model: Any, input_ids: torch.Tensor, attention_mask: torch.Tensor | None = None
    ) -> Any:
        """Run a non-HF encoder-decoder, teacher-forcing the decoder with the source.

        Tries the keyword contract (``decoder_input_ids`` + optional
        ``attention_mask``) and falls back to a bare positional
        ``model(input_ids, input_ids)`` for models whose forward uses other
        parameter names (e.g. ``forward(src, tgt)``). Shared by the shape /
        sequence-length probes and the training loop so all three agree on the
        forward contract: a model that passes the probes also trains here,
        instead of passing the probes via their fallback and then failing in
        training with a murkier error.
        """
        input_ids = input_ids.long()
        try:
            if attention_mask is not None:
                return model(
                    input_ids,
                    decoder_input_ids=input_ids,
                    attention_mask=attention_mask,
                )
            return model(input_ids, decoder_input_ids=input_ids)
        except TypeError:
            # forward doesn't accept those keywords (e.g. forward(src, tgt)).
            return model(input_ids, input_ids)

    def _validate_output_shape(self, train_loader: Any) -> None:
        """Probe the model with one batch and verify 3D logits output.

        Seq2seq models must produce ``(batch, target_seq_len, vocab_size)``
        logits. Encoder-decoder models require decoder inputs: HF models build
        ``decoder_input_ids`` from ``labels`` internally (so we pass labels);
        non-HF models are teacher-forced with the source as decoder input.
        2D output (classification heads) or missing logits indicate the model
        is not a seq2seq language model.
        """
        sample_batch = next(iter(train_loader))
        self.model.eval()
        with torch.no_grad():
            inputs = {
                k: v.to(self.device) for k, v in sample_batch.items() if k != "labels"
            }
            labels = sample_batch["labels"].to(self.device)
            is_hf_model = hasattr(self.model, "config")
            # Use exactly the same forward path the training loop uses, with no
            # extra fallback here: HF builds decoder_input_ids from labels
            # internally; non-HF goes through the shared helper (keyword form,
            # positional fallback on TypeError). An earlier broad
            # ``except Exception -> model(input_ids, input_ids)`` made this probe
            # more lenient than training, so a model whose keyword forward raised
            # a non-TypeError but happened to run positionally could pass the
            # probe and then fail in the smoke loop.
            if is_hf_model:
                outputs = self.model(**inputs, labels=labels)
            else:
                outputs = self._forward_teacher_forced(
                    self.model,
                    inputs["input_ids"],
                    inputs.get("attention_mask"),
                )

            logits = _first_logits(outputs)
            if torch.is_tensor(logits) and logits.dim() != 3:
                raise ValueError(
                    f"Seq2seq model must output 3D logits "
                    f"(batch, seq_len, vocab_size), got shape "
                    f"{tuple(logits.shape)}. This looks like a "
                    f"classification model, not a seq2seq language model."
                )

            # Check vocab dimension matches declared vocab_size
            if torch.is_tensor(logits) and self.declared_vocab_size is not None:
                output_vocab = logits.size(-1)
                declared = int(self.declared_vocab_size)
                if output_vocab != declared:
                    raise ValueError(
                        f"Model output vocab dimension={output_vocab} does "
                        f"not match declared vocab_size={declared}. The "
                        f"model's LM head must project to vocab_size."
                    )
        self.model.train()

    def _validate_declared_sequence_length(self) -> None:
        """Prove the model can process the FULL declared sequence length.

        Overrides the shared ``TorchChecks`` probe: that one calls the model
        with ``input_ids`` only, which encoder-decoder models reject (they
        require decoder inputs). The validation training loop runs at a capped
        length (<= ``_MAX_VALIDATION_SEQ_LEN``) for speed, but the client pads
        every batch to the declared ``sequence_length``. A model whose
        position-embedding table is smaller than the declared length passes the
        capped loop and then crashes at training time — probe one forward at
        the full length (with decoder inputs) to catch it at upload.
        """
        data_shape = getattr(self, "data_shape", None)
        if not data_shape or data_shape == "":
            return
        declared = int(data_shape)
        if declared <= _MAX_VALIDATION_SEQ_LEN:
            return  # the training loop already exercises this length

        device = getattr(self, "device", torch.device("cpu"))

        # HF models expose the limit on config — clearer error, no forward.
        if hasattr(self.model, "config"):
            max_pos = getattr(self.model.config, "max_position_embeddings", None)
            if max_pos is not None and declared > int(max_pos):
                raise ValueError(
                    f"sequence_length={declared} exceeds the model's "
                    f"max_position_embeddings={int(max_pos)}. The client "
                    f"pads every batch to sequence_length, so position IDs "
                    f"would go out of bounds at training time."
                )

        input_ids = torch.zeros(1, declared, dtype=torch.long, device=device)
        attention_mask = torch.ones(1, declared, dtype=torch.long, device=device)
        self.model.eval()
        with torch.no_grad():
            try:
                if hasattr(self.model, "config"):
                    # labels (= input_ids here, no -100) drive the decoder so
                    # both encoder and decoder run at the declared length.
                    self.model(
                        input_ids=input_ids,
                        attention_mask=attention_mask,
                        labels=input_ids,
                    )
                else:
                    # Non-HF encoder-decoder: teacher-force with the source as
                    # decoder input via the shared helper (keyword form, with a
                    # positional fallback for forward(src, tgt)-style models). A
                    # genuine length problem still surfaces as a
                    # RuntimeError/IndexError and propagates to the wrapper below.
                    self._forward_teacher_forced(self.model, input_ids, attention_mask)
            except Exception as e:
                raise ValueError(
                    f"Model failed a forward pass at the declared "
                    f"sequence_length={declared} (the client pads every "
                    f"batch to this length). Typical cause: a position-"
                    f"embedding table smaller than sequence_length. "
                    f"Original error: {format_exception(e)}"
                ) from e
        self.model.train()

    def _training_step(
        self, inputs: dict[str, Any], labels: Any, loss_exists: bool, is_hf_model: bool
    ) -> Any:
        if not loss_exists:
            # Non-HF models: teacher-force the decoder with the source (the
            # smoke objective copies source -> target). Shared helper keeps
            # this identical to the probes' forward contract — keyword form
            # with a positional fallback for forward(src, tgt)-style models
            # — so a model that passes the probes also trains here.
            if not is_hf_model:
                outputs = self._forward_teacher_forced(
                    self.model,
                    inputs["input_ids"],
                    inputs.get("attention_mask"),
                )
            else:
                # HF seq2seq builds decoder_input_ids = shift_right(labels)
                # internally ONLY when given ``labels``. Passing
                # decoder_input_ids=source instead would leave the decoder
                # logits misaligned with the (unshifted) labels, so the
                # external loss below would be wrong / fail on real
                # T5/BART checkpoints. Pass labels so the logits align; we
                # ignore the model's own loss and apply ``self.loss``.
                outputs = self.model(**inputs, labels=labels)

            logits = _first_logits(outputs)
            if logits.dim() == 3:
                # Seq2seq is teacher-forced: the decoder logits at position
                # t already score against ``labels[t]`` (HF builds the
                # shifted decoder_input_ids internally; the non-HF branch
                # feeds them above). Unlike causal LM there is NO external
                # next-token shift here — reshape to (batch*seq, vocab) and
                # compare directly. ignore_index=-100 drops padding.
                return self.loss(
                    logits.view(-1, logits.size(-1)),
                    labels.view(-1),
                )
            return self.loss(logits, labels)
        # HF seq2seq models build decoder_input_ids from labels internally
        # and return loss.
        outputs = self.model(**inputs, labels=labels)
        if isinstance(outputs, dict):
            return cast(dict[str, Any], outputs).get("loss")
        return outputs.loss
