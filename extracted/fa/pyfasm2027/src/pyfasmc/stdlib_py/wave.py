"""Pure-FASM compiled `wave` module (RIFF/WAVE PCM writer over `io.BytesIO`)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from _pyfasmc_native import bytes_from_list


def _u16_le(out: list[int], val: int) -> None:
    out.append(val & 255)
    out.append((val >> 8) & 255)


def _u32_le(out: list[int], val: int) -> None:
    out.append(val & 255)
    out.append((val >> 8) & 255)
    out.append((val >> 16) & 255)
    out.append((val >> 24) & 255)


class WaveWrite:
    """In-memory RIFF/WAVE writer targeting an `io.BytesIO` buffer."""

    _buf: BytesIO
    _file_path: str
    _channels: int
    _sampwidth: int
    _framerate: int
    _frames: list[int]
    _closed: bool

    def __init__(self, buf: BytesIO, file_path: str = "") -> None:
        self._buf = buf
        self._file_path = file_path
        self._channels = 1
        self._sampwidth = 2
        self._framerate = 22050
        self._frames = []
        self._closed = False

    def __enter__(self) -> WaveWrite:
        return self

    def __exit__(self) -> None:
        self.close()

    def setnchannels(self, nchannels: int) -> None:
        self._channels = nchannels

    def setsampwidth(self, sampwidth: int) -> None:
        self._sampwidth = sampwidth

    def setframerate(self, framerate: int) -> None:
        self._framerate = framerate

    def writeframes(self, data: bytes) -> None:
        n: int = len(data)
        i: int = 0
        while i < n:
            self._frames.append(data[i])
            i += 1

    def writeframesraw(self, data: bytes) -> None:
        self.writeframes(data)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        data_size: int = len(self._frames)
        block_align: int = self._channels * self._sampwidth
        byte_rate: int = self._framerate * block_align
        hdr: list[int] = [82, 73, 70, 70]  # "RIFF"
        _u32_le(hdr, 36 + data_size)
        # "WAVEfmt "
        hdr.append(87)
        hdr.append(65)
        hdr.append(86)
        hdr.append(69)
        hdr.append(102)
        hdr.append(109)
        hdr.append(116)
        hdr.append(32)
        _u32_le(hdr, 16)
        _u16_le(hdr, 1)  # PCM
        _u16_le(hdr, self._channels)
        _u32_le(hdr, self._framerate)
        _u32_le(hdr, byte_rate)
        _u16_le(hdr, block_align)
        _u16_le(hdr, self._sampwidth * 8)
        # "data"
        hdr.append(100)
        hdr.append(97)
        hdr.append(116)
        hdr.append(97)
        _u32_le(hdr, data_size)
        hdr_b: bytes = bytes_from_list(hdr)
        if len(self._file_path) > 0:
            payload_b: bytes = (
                hdr_b + bytes_from_list(self._frames) if data_size > 0 else hdr_b
            )
            Path(self._file_path).write_bytes(payload_b)
            return
        self._buf.write(hdr_b)
        if data_size > 0:
            self._buf.write(bytes_from_list(self._frames))


def _read_u16_le(data: bytes, off: int) -> int:
    return data[off] | (data[off + 1] << 8)


def _read_u32_le(data: bytes, off: int) -> int:
    return (
        data[off]
        | (data[off + 1] << 8)
        | (data[off + 2] << 16)
        | (data[off + 3] << 24)
    )


class WaveRead:
    """Minimal RIFF/WAVE PCM reader backed by a file path."""

    _channels: int
    _sampwidth: int
    _framerate: int
    _nframes: int
    _data: bytes

    def __init__(self, path: str) -> None:
        raw: bytes = Path(path).read_bytes()
        self._channels = 1
        self._sampwidth = 2
        self._framerate = 22050
        self._nframes = 0
        self._data = b""
        n: int = len(raw)
        if n < 44:
            return
        pos: int = 12
        while pos + 8 <= n:
            c0: int = raw[pos]
            c1: int = raw[pos + 1]
            c2: int = raw[pos + 2]
            c3: int = raw[pos + 3]
            csz: int = _read_u32_le(raw, pos + 4)
            body: int = pos + 8
            if c0 == 102 and c1 == 109 and c2 == 116 and c3 == 32 and body + 16 <= n:
                self._channels = _read_u16_le(raw, body + 2)
                self._framerate = _read_u32_le(raw, body + 4)
                bits: int = _read_u16_le(raw, body + 14)
                if bits > 0:
                    self._sampwidth = bits // 8
            elif c0 == 100 and c1 == 97 and c2 == 116 and c3 == 97:
                end_p: int = body + csz
                if end_p > n:
                    end_p = n
                self._data = raw[body:end_p]
                frame_sz: int = self._channels * self._sampwidth
                if frame_sz > 0:
                    self._nframes = len(self._data) // frame_sz
                break
            pos = body + csz
            if (csz & 1) == 1:
                pos += 1

    def __enter__(self) -> WaveRead:
        return self

    def __exit__(self) -> None:
        self.close()

    def getnchannels(self) -> int:
        return self._channels

    def getsampwidth(self) -> int:
        return self._sampwidth

    def getframerate(self) -> int:
        return self._framerate

    def getnframes(self) -> int:
        return self._nframes

    def readframes(self, nframes: int) -> bytes:
        _n: int = nframes
        return self._data

    def close(self) -> None:
        return


def open(buf: BytesIO, mode: str = "wb") -> WaveWrite:
    _m: str = mode
    return WaveWrite(buf, "")


def open_write_file(path: str) -> WaveWrite:
    return WaveWrite(BytesIO(), path)


def open_read_file(path: str) -> WaveRead:
    return WaveRead(path)
