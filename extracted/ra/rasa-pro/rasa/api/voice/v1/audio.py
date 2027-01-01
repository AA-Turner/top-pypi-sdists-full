import audioop
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class AudioEncoding(Enum):
    # PCM (Pulse Code Modulation) reprents raw audio data
    # Each sample can be encoded linearly (e.g., 16-bit) or
    # with a companding algorithm like μ-law or A-law

    LINEAR = "linear"
    MULAW = "mulaw"
    # A-Law isn't currently supported.


@dataclass(frozen=True)
class AudioFormat:
    encoding: AudioEncoding
    bit_depth: int  # bits per sample
    sample_rate: int  # Hertz
    channels: int = 1  # default to mono

    @property
    def bytes_per_second(self) -> int:
        """For uncompressed formats: usable for duration math and rate signalling."""
        return self.sample_rate * (self.bit_depth // 8)

    def __repr__(self) -> str:
        return (
            f"AudioFormat(encoding={self.encoding}, bit_depth={self.bit_depth}, "
            f"sample_rate={self.sample_rate}, channels={self.channels})"
        )


# Rasa supported Audio Formats
# MULAW_8KHZ aka G.711 μ-law is raw wave, 8kHz, 8bit, mono channel, mulaw encoding
MULAW_8KHZ = AudioFormat(AudioEncoding.MULAW, sample_rate=8000, bit_depth=8)
# L16 or Linear 16 is a general term for Linear PCM 16-bit Encoding
L16_16KHZ = AudioFormat(AudioEncoding.LINEAR, sample_rate=16000, bit_depth=16)
L16_24KHZ = AudioFormat(AudioEncoding.LINEAR, sample_rate=24000, bit_depth=16)
L16_48KHZ = AudioFormat(AudioEncoding.LINEAR, sample_rate=48000, bit_depth=16)

_SUPPORTED_AUDIO_FORMATS = (MULAW_8KHZ, L16_16KHZ, L16_24KHZ, L16_48KHZ)

# G.711 μ-law encodes a zero-amplitude sample as 0xFF; 0x00 is the loudest
# negative sample, so zero-filled "silence" is audible as clicks on Twilio.
SILENCE_BYTE_BY_ENCODING = {
    AudioEncoding.LINEAR: b"\x00",
    AudioEncoding.MULAW: b"\xff",
}


def get_supported_audio_formats() -> tuple[AudioFormat, ...]:
    """Return the audio formats supported by Rasa voice channels."""
    return _SUPPORTED_AUDIO_FORMATS


def is_supported_audio_format(audio_format: AudioFormat) -> bool:
    """Return whether an audio format is supported by Rasa voice channels."""
    return audio_format in _SUPPORTED_AUDIO_FORMATS


def silence_byte(encoding: AudioEncoding, default: Optional[bytes] = None) -> bytes:
    """Return the byte that, repeated, makes silent audio in ``encoding``.

    Args:
        encoding: The audio encoding.
        default: Returned when the encoding has no known silence byte.

    Raises:
        ValueError: If the encoding has no known silence byte and no
            ``default`` is given.
    """
    byte = SILENCE_BYTE_BY_ENCODING.get(encoding, default)
    if byte is None:
        raise ValueError(
            f"Cannot generate silence for unsupported audio encoding: {encoding}"
        )
    return byte


# A dataclass, not Pydantic: one is built for every audio frame of a call, so
# validating each would add latency to the voice hot path.
@dataclass(frozen=True, slots=True)
class RasaAudioBytes:
    data: bytes
    format: AudioFormat

    def full_seconds(self) -> float:
        """Calculate the duration of this audio chunk in seconds."""
        return len(self.data) / self.format.bytes_per_second

    def to_pcm16(self) -> bytes:
        """Convert the audio data to PCM16 format."""
        if self.format.encoding == AudioEncoding.MULAW:
            return audioop.ulaw2lin(self.data, 2)
        if self.format.encoding == AudioEncoding.LINEAR and self.format.bit_depth == 16:
            return self.data if len(self.data) % 2 == 0 else self.data + b"\x00"
        raise ValueError(f"Unsupported recording audio format: {self.format}")

    def __add__(self, other: "RasaAudioBytes") -> "RasaAudioBytes":
        """Combine two RasaAudioBytes as long as their formats match."""
        if not isinstance(other, RasaAudioBytes):
            raise ValueError("Can only add RasaAudioBytes to RasaAudioBytes.")
        if self.format != other.format:
            raise ValueError("Cannot add RasaAudioBytes with different formats.")
        combined_data = self.data + other.data
        return RasaAudioBytes(combined_data, format=self.format)

    def __len__(self) -> int:
        """Return the length of the audio data in bytes."""
        return len(self.data)

    def __getitem__(self, key: Any) -> "RasaAudioBytes":
        """Allow slicing and indexing."""
        return RasaAudioBytes(self.data[key], format=self.format)


class CurrentLanguageConfig(BaseModel):
    """The language an ASR or TTS engine is using in the current call.

    Built by the engine from the ``language_map`` entry of the active Rasa
    language; it is runtime state, not user configuration.

    Attributes:
        rasa_language_key: The Rasa language code, such as ``en`` or ``de``.
        engine_language_key: The provider's language code for it.
        voice: The TTS voice for it.
        model: The provider model for it.
    """

    model_config = ConfigDict(frozen=True)

    rasa_language_key: str
    engine_language_key: Optional[str] = None
    voice: Optional[str] = None
    model: Optional[str] = None

    def is_same_language(self, rasa_language: str) -> bool:
        """Check if the given Rasa language is the same as the current one."""
        return self.rasa_language_key == rasa_language
