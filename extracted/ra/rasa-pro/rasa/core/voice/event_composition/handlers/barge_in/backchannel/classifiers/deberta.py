"""English backchannel classifier."""

from __future__ import annotations

from importlib.resources import files
from typing import Optional

from jinja2 import Environment, Template

from .nli_model import NliModel

# Prompt text, not HTML. Escaping quotes would change the string the model
# was tuned on.
_TEMPLATE_ENV = Environment(autoescape=False)


def _compiled_template(file_name: str) -> Template:
    source = files(__package__).joinpath(file_name).read_text(encoding="utf-8")
    return _TEMPLATE_ENV.from_string(source)


# Chosen on benchmarks/backchannel: a small (70M) zero-shot NLI model, ~15 ms
# per call on one CPU thread.
MODEL_BASE_URL = "https://cdn.rasa.ai/models/deberta-v3-xsmall-zeroshot-v1.1-all-33"
MODEL_FILE = "model_quantized.onnx"

# The user reacts to what they just heard, so only the end of a long utterance is
# useful context; trimming also keeps the pair within the token limit.
_MAX_BOT_TEXT_WORDS = 40


class DebertaBackchannelClassifier:
    """English backchannel scorer. Wraps the production DeBERTa NLI model."""

    _premise_template = _compiled_template("deberta_premise.jinja2")
    _hypothesis_template = _compiled_template("deberta_hypothesis.jinja2")

    @staticmethod
    def pad_token() -> str:
        """Return the pad token for the DeBERTa tokenizer."""
        return "[PAD]"

    def __init__(self, model: NliModel) -> None:
        self._classifier = model

    def build_premise(self, transcript: str, bot_text: Optional[str]) -> str:
        """Describe the exchange as an NLI premise.

        Without bot text, "the user interrupts" biases the model against the
        backchannel hypothesis, so the speech is framed as happening during playback.
        """
        if bot_text:
            bot_text = " ".join(bot_text.split()[-_MAX_BOT_TEXT_WORDS:])
        return self._premise_template.render(transcript=transcript, bot_text=bot_text)

    def build_hypothesis(self) -> str:
        """Return the English backchannel hypothesis."""
        return self._hypothesis_template.render().strip()

    def score(self, transcript: str, bot_text: Optional[str]) -> float:
        """Score ``transcript`` with the English premise and hypothesis."""
        return self._classifier.entailment_probability(
            self.build_premise(transcript, bot_text),
            self.build_hypothesis(),
        )
