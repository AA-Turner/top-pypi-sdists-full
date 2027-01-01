from abc import abstractmethod
from typing import Protocol, runtime_checkable

from pydantic import BaseModel


class LanguageDetectionResult(BaseModel):
    """Outcome of a successful language detection.

    Attributes:
        lang: ISO 639-1 language code of the detected language.
    """

    lang: str


@runtime_checkable
class LanguageDetector(Protocol):
    """Detect the language of a piece of text."""

    @abstractmethod
    async def detect(self, text: str) -> LanguageDetectionResult | None:
        """Return the detection result for ``text``, or ``None`` if undetermined or unavailable."""

        raise NotImplementedError
