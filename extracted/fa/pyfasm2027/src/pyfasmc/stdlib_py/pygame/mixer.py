"""Pure-FASM `pygame.mixer` facade (in-memory RIFF/WAVE via WINMM PlaySoundA)."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list

from ._core import build_wav_pcm16, play_wav_mem


def _scale_pcm16(pcm_bytes: bytes, volume: float) -> bytes:
    n: int = len(pcm_bytes)
    if volume >= 0.999 or n < 2:
        return pcm_bytes
    if volume <= 0.001:
        return bytes_from_list([0] * n)
    out: list[int] = []
    i: int = 0
    while i + 1 < n:
        lo: int = pcm_bytes[i]
        hi: int = pcm_bytes[i + 1]
        raw: int = lo | (hi << 8)
        if raw >= 32768:
            raw -= 65536
        sv: int = int(raw * volume)
        if sv > 32767:
            sv = 32767
        elif sv < -32768:
            sv = -32768
        out.append(sv & 255)
        out.append((sv >> 8) & 255)
        i += 2
    return bytes_from_list(out)


class Sound:
    """In-memory PCM16 WAV sound buffer with volume control."""

    pcm_data: bytes
    sample_rate: int
    channels: int
    volume: float
    wav_data: bytes

    def __init__(self, pcm_bytes: bytes, sample_rate: int = 44100, channels: int = 1) -> None:
        self.pcm_data = pcm_bytes
        self.sample_rate = sample_rate
        self.channels = channels
        self.volume = 1.0
        self.wav_data = build_wav_pcm16(pcm_bytes, sample_rate, channels)

    def _init_from_wav(self, wav_bytes: bytes) -> None:
        self.volume = 1.0
        self.sample_rate = 44100
        self.channels = 1
        self.pcm_data = b""
        self.wav_data = wav_bytes
        n: int = len(wav_bytes)
        if n >= 44 and wav_bytes[0:4] == b"RIFF" and wav_bytes[8:12] == b"WAVE":
            pos: int = 12
            while pos + 8 <= n:
                cid: bytes = wav_bytes[pos : pos + 4]
                csz: int = (
                    wav_bytes[pos + 4]
                    | (wav_bytes[pos + 5] << 8)
                    | (wav_bytes[pos + 6] << 16)
                    | (wav_bytes[pos + 7] << 24)
                )
                dstart: int = pos + 8
                dend: int = dstart + csz
                if dend > n:
                    dend = n
                if cid == b"fmt " and csz >= 16 and dstart + 8 <= n:
                    ch: int = wav_bytes[dstart + 2] | (wav_bytes[dstart + 3] << 8)
                    sr: int = (
                        wav_bytes[dstart + 4]
                        | (wav_bytes[dstart + 5] << 8)
                        | (wav_bytes[dstart + 6] << 16)
                        | (wav_bytes[dstart + 7] << 24)
                    )
                    if ch > 0:
                        self.channels = ch
                    if sr > 0:
                        self.sample_rate = sr
                elif cid == b"data":
                    self.pcm_data = wav_bytes[dstart:dend]
                    break
                pad: int = csz & 1
                pos = dstart + csz + pad

    def set_volume(self, value: float) -> None:
        v: float = value
        if v < 0.0:
            v = 0.0
        elif v > 1.0:
            v = 1.0
        self.volume = v
        scaled: bytes = _scale_pcm16(self.pcm_data, v)
        self.wav_data = build_wav_pcm16(scaled, self.sample_rate, self.channels)

    def get_volume(self) -> float:
        return self.volume

    def play(self, loops: int = 0) -> Channel:
        _l: int = loops
        play_wav_mem(self.wav_data)
        return Channel(0)

    def stop(self) -> None:
        play_wav_mem(b"")


def stop() -> None:
    play_wav_mem(b"")


def pre_init(
    frequency: int = 44100,
    size: int = -16,
    channels: int = 1,
    buffer: int = 512,
    allowedchanges: int = 0,
) -> None:
    _a: int = allowedchanges
    return


def init(
    frequency: int = 44100,
    size: int = -16,
    channels: int = 1,
    buffer: int = 512,
    allowedchanges: int = 0,
) -> None:
    _a: int = allowedchanges
    return


def get_init() -> tuple[int, int, int]:
    return 44100, -16, 1


def quit() -> None:
    play_wav_mem(b"")


class Channel:
    """Single-channel playback facade over WINMM `PlaySoundA`."""

    channel_id: int
    volume: float

    def __init__(self, channel_id: int = 0) -> None:
        self.channel_id = channel_id
        self.volume = 1.0

    def play(self, sound: Sound, loops: int = 0) -> None:
        _l: int = loops
        sound.play(loops)

    def stop(self) -> None:
        play_wav_mem(b"")

    def set_volume(self, value: float) -> None:
        self.volume = 0.0 if value < 0.0 else (1.0 if value > 1.0 else value)

    def get_volume(self) -> float:
        return self.volume

    def get_busy(self) -> bool:
        return False


def set_num_channels(count: int) -> None:
    _c: int = count
    return
