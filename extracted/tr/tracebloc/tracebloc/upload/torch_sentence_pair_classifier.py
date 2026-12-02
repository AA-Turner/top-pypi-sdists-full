from typing import Any

from tracebloc.upload.torch_text_classifier import TorchTextClassifier
from tracebloc.utils.synthetic_text import (
    sentence_pair_dummy_dataset,
)


class TorchSentencePairClassifier(TorchTextClassifier):
    """Upload-time functional check for PyTorch sentence-pair-classification models.

    Sentence-pair classification (NLI, paraphrase detection, semantic
    similarity) is the two-input sibling of text classification: each dataset
    row carries two tab-separated sentences and a single label, and the model
    is an HF sequence-classification head (e.g.
    ``AutoModelForSequenceClassification``) fed ``tokenizer(text_a, text_b)``
    pair encodings. The tokenizer joins the pair with ``[SEP]`` but still emits
    one ``input_ids`` sequence, so the model produces the same
    ``(batch, num_classes)`` 2D logits as text classification.

    All structural validation (2D logits matching ``output_classes``,
    sequence_length <= max_position_embeddings, tokenizer #805 rules,
    LoRA/custom-loss handling) is identical to text classification and is
    inherited from :class:`TorchTextClassifier`. The only difference is the
    smoke-train dummy data: it tokenizes sentence *pairs* so the exact
    encoding the federation trains on is exercised at upload.
    """

    def _build_smoke_dataset(self, smoke_seq_len: int) -> Any:
        return sentence_pair_dummy_dataset(
            model_id=(self.tokenizer_id or self.model_id_llm or "bert-base-uncased"),
            num_classes=self.classes,
            max_length=smoke_seq_len,
            tokenizer_path=getattr(self, "tokenizer_path", None),
        )
