"""Speechmatics ASR defaults and regional endpoints."""

from typing import Literal

from rasa.api.voice.v1.audio import AudioEncoding, AudioFormat

SPEECHMATICS_REGIONS: dict[str, str] = {
    "global": "global.rt.speechmatics.com",
    "eu": "eu.rt.speechmatics.com",
    "us": "us.rt.speechmatics.com",
    "au": "au.rt.speechmatics.com",
}
SpeechmaticsRegion = Literal["global", "eu", "us", "au"]

DEFAULT_REGION: SpeechmaticsRegion = "global"
DEFAULT_MODEL = "linden-1"
DEFAULT_LANGUAGE = "en"

AUDIO_ENCODING = "pcm_s16le"
# Speechmatics takes telephone audio at 8 kHz; any higher rate is resampled to
# 16 kHz, its wideband rate.
NARROWBAND_SAMPLE_RATE = 8000
WIDEBAND_SAMPLE_RATE = 16000
# Not one of Rasa's channel formats, but Speechmatics accepts it as sent.
L16_8KHZ = AudioFormat(
    AudioEncoding.LINEAR, sample_rate=NARROWBAND_SAMPLE_RATE, bit_depth=16
)
