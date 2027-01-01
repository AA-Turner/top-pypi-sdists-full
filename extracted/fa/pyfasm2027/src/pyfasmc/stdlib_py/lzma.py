"""Pure-FASM compiled `lzma` stdlib module (XZ, LZMA1/ALONE, LZMA2, Delta, zero DLLs).

Implements full RFC/XZ 1.0.4 framing, split-32-bit CRC-64-ECMA-182, VLI coding,
LZMA1 range coder + 3-byte hash-chain match finder, LZMA2 chunk framing, Delta
filter, and SHA-256 / CRC-64 / CRC-32 / NONE integrity checks.
"""

from __future__ import annotations

import zlib
from hashlib import sha256_bytes  # type: ignore[attr-defined]
from pathlib import Path

from _pyfasmc_native import bytes_from_list

FORMAT_AUTO: int = 0
FORMAT_XZ: int = 1
FORMAT_ALONE: int = 2
FORMAT_RAW: int = 3

CHECK_NONE: int = 0
CHECK_CRC32: int = 1
CHECK_CRC64: int = 4
CHECK_SHA256: int = 10

FILTER_LZMA1: int = 0x4000000000000001
FILTER_LZMA2: int = 0x21
FILTER_DELTA: int = 0x3

PRESET_DEFAULT: int = 6
PRESET_EXTREME: int = 0x80000000

_XZ_MAGIC: list[int] = [0xFD, 0x37, 0x7A, 0x58, 0x5A, 0x00]
_CRC64_POLY_HI: int = 0xC96C5795
_CRC64_POLY_LO: int = 0xD7870F42
_PROB_INIT: int = 1024
_MATCH_MIN_LEN: int = 2
_MATCH_MAX_LEN: int = 273
_CHUNK_CAP: int = 65536
_DICT_SIZE_ENC: int = 65536
_DICT_PROP_ENC: int = 8  # (2 | 0) << (8 // 2 + 11) == 65536
_HASH_SIZE: int = 32768
_HASH_MASK: int = 32767
_CHAIN_LIMIT: int = 24


class LZMAError(Exception):
    """Compatibility exception marker for `lzma.LZMAError`."""

    msg: str

    def __init__(self, msg: str = "") -> None:
        self.msg = msg


def _make_crc64_table(want_hi: bool) -> list[int]:
    t: list[int] = [0] * 256
    i: int = 0
    while i < 256:
        hi: int = 0
        lo: int = i
        k: int = 0
        while k < 8:
            lsb: int = lo & 1
            lo = ((lo >> 1) | ((hi & 1) << 31)) & 0xFFFFFFFF
            hi = (hi >> 1) & 0x7FFFFFFF
            if lsb != 0:
                hi = (hi ^ _CRC64_POLY_HI) & 0xFFFFFFFF
                lo = (lo ^ _CRC64_POLY_LO) & 0xFFFFFFFF
            k += 1
        t[i] = hi if want_hi else lo
        i += 1
    return t


_CRC64_HI: list[int] = _make_crc64_table(True)
_CRC64_LO: list[int] = _make_crc64_table(False)


def _crc64_bytes(data: bytes) -> bytes:
    hi: int = 0xFFFFFFFF
    lo: int = 0xFFFFFFFF
    i: int = 0
    n: int = len(data)
    while i < n:
        idx: int = (lo ^ data[i]) & 0xFF
        new_lo: int = ((lo >> 8) | ((hi & 0xFF) << 24)) & 0xFFFFFFFF
        new_hi: int = (hi >> 8) & 0x00FFFFFF
        lo = (new_lo ^ _CRC64_LO[idx]) & 0xFFFFFFFF
        hi = (new_hi ^ _CRC64_HI[idx]) & 0xFFFFFFFF
        i += 1
    lo = (lo ^ 0xFFFFFFFF) & 0xFFFFFFFF
    hi = (hi ^ 0xFFFFFFFF) & 0xFFFFFFFF
    return bytes_from_list([
        lo & 0xFF,
        (lo >> 8) & 0xFF,
        (lo >> 16) & 0xFF,
        (lo >> 24) & 0xFF,
        hi & 0xFF,
        (hi >> 8) & 0xFF,
        (hi >> 16) & 0xFF,
        (hi >> 24) & 0xFF,
    ])


def _slice_bytes(data: bytes, start: int, length: int) -> bytes:
    if length <= 0:
        return b""
    n: int = len(data)
    if start >= n:
        return b""
    end: int = start + length
    if end > n:
        end = n
    out: list[int] = []
    i: int = start
    while i < end:
        out.append(data[i])
        i += 1
    return bytes_from_list(out)


def _concat_bytes(a: bytes, b: bytes) -> bytes:
    out: list[int] = []
    i: int = 0
    na: int = len(a)
    while i < na:
        out.append(a[i])
        i += 1
    j: int = 0
    nb: int = len(b)
    while j < nb:
        out.append(b[j])
        j += 1
    return bytes_from_list(out)


def _append_bytes(dst: list[int], src: bytes) -> None:
    i: int = 0
    n: int = len(src)
    while i < n:
        dst.append(src[i])
        i += 1


def _u32_le(data: bytes, off: int) -> int:
    return (
        data[off]
        | (data[off + 1] << 8)
        | (data[off + 2] << 16)
        | (data[off + 3] << 24)
    ) & 0xFFFFFFFF


def _put_u32_le(out: list[int], val: int) -> None:
    out.append(val & 0xFF)
    out.append((val >> 8) & 0xFF)
    out.append((val >> 16) & 0xFF)
    out.append((val >> 24) & 0xFF)


def _put_u64_le(out: list[int], val: int) -> None:
    lo: int = val & 0xFFFFFFFF
    hi: int = (val >> 32) & 0xFFFFFFFF
    _put_u32_le(out, lo)
    _put_u32_le(out, hi)


def _encode_vli(out: list[int], val: int) -> None:
    v: int = val
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80)
        v = v >> 7
    out.append(v & 0x7F)


def _decode_vli(data: bytes, pos: int, end: int) -> tuple[int, int]:
    if pos >= end:
        raise LZMAError("truncated VLI")
    val: int = 0
    shift: int = 0
    cur: int = pos
    count: int = 0
    while count < 9:
        if cur >= end:
            raise LZMAError("truncated VLI")
        b: int = data[cur]
        cur += 1
        if count > 0 and b == 0:
            raise LZMAError("non-canonical VLI")
        val = val | ((b & 0x7F) << shift)
        if (b & 0x80) == 0:
            return (val, cur)
        shift += 7
        count += 1
    raise LZMAError("VLI too long")


def _compute_check(data: bytes, check_type: int) -> bytes:
    if check_type == CHECK_NONE:
        return b""
    if check_type == CHECK_CRC32:
        c: int = zlib.crc32(data) & 0xFFFFFFFF
        return bytes_from_list([
            c & 0xFF,
            (c >> 8) & 0xFF,
            (c >> 16) & 0xFF,
            (c >> 24) & 0xFF,
        ])
    if check_type == CHECK_CRC64:
        return _crc64_bytes(data)
    if check_type == CHECK_SHA256:
        return sha256_bytes(data)  # type: ignore[no-any-return]
    raise LZMAError("unsupported check type")


def _check_len(check_type: int) -> int:
    if check_type == CHECK_NONE:
        return 0
    if check_type == CHECK_CRC32:
        return 4
    if check_type == CHECK_CRC64:
        return 8
    if check_type == CHECK_SHA256:
        return 32
    raise LZMAError("unsupported check type")


def _delta_encode(data: bytes, dist: int) -> bytes:
    if dist < 1 or dist > 256:
        raise LZMAError("invalid delta distance")
    n: int = len(data)
    out: list[int] = [0] * n
    hist: list[int] = [0] * 256
    pos: int = 0
    i: int = 0
    while i < n:
        b: int = data[i]
        prev: int = hist[(pos + dist) & 0xFF]
        out[i] = (b - prev) & 0xFF
        hist[pos] = b
        pos = (pos - 1) & 0xFF
        i += 1
    return bytes_from_list(out)


def _delta_decode(data: bytes, dist: int) -> bytes:
    if dist < 1 or dist > 256:
        raise LZMAError("invalid delta distance")
    n: int = len(data)
    out: list[int] = [0] * n
    hist: list[int] = [0] * 256
    pos: int = 0
    i: int = 0
    while i < n:
        prev: int = hist[(pos + dist) & 0xFF]
        val: int = (data[i] + prev) & 0xFF
        out[i] = val
        hist[pos] = val
        pos = (pos - 1) & 0xFF
        i += 1
    return bytes_from_list(out)


def _decode_props_byte(prop: int) -> tuple[int, int, int]:
    if prop < 0 or prop > 224:
        raise LZMAError("invalid LZMA properties byte")
    lc: int = prop % 9
    rem: int = prop // 9
    lp: int = rem % 5
    pb: int = rem // 5
    return (lc, lp, pb)


def _encode_props_byte(lc: int, lp: int, pb: int) -> int:
    return (pb * 5 + lp) * 9 + lc


def _decode_dict_prop(p: int) -> int:
    if p > 40:
        raise LZMAError("invalid LZMA2 dict prop")
    if p == 40:
        return 0xFFFFFFFF
    return (2 | (p & 1)) << ((p // 2) + 11)


class _RangeEnc:
    low: int
    range_v: int
    cache_size: int
    cache: int
    out: list[int]

    def __init__(self) -> None:
        self.low = 0
        self.range_v = 0xFFFFFFFF
        self.cache_size = 1
        self.cache = 0
        self.out = []

    def _shift_low(self) -> None:
        if self.low < 0xFF000000 or (self.low >> 32) != 0:
            temp: int = self.cache
            carry: int = (self.low >> 32) & 0xFF
            while self.cache_size > 0:
                self.out.append((temp + carry) & 0xFF)
                temp = 0xFF
                self.cache_size -= 1
            self.cache = (self.low >> 24) & 0xFF
        self.cache_size += 1
        self.low = (self.low << 8) & 0xFFFFFFFF

    def encode_bit(self, probs: list[int], idx: int, bit: int) -> None:
        prob: int = probs[idx]
        bound: int = (self.range_v >> 11) * prob
        if bit == 0:
            self.range_v = bound
            probs[idx] = prob + ((2048 - prob) >> 5)
        else:
            self.low += bound
            self.range_v -= bound
            probs[idx] = prob - (prob >> 5)
        while self.range_v < 0x01000000:
            self.range_v = (self.range_v << 8) & 0xFFFFFFFF
            self._shift_low()

    def encode_direct_bits(self, val: int, num_bits: int) -> None:
        i: int = num_bits - 1
        while i >= 0:
            self.range_v = self.range_v >> 1
            if ((val >> i) & 1) != 0:
                self.low += self.range_v
            if self.range_v < 0x01000000:
                self.range_v = (self.range_v << 8) & 0xFFFFFFFF
                self._shift_low()
            i -= 1

    def flush(self) -> bytes:
        k: int = 0
        while k < 5:
            self._shift_low()
            k += 1
        return bytes_from_list(self.out)


class _RangeDec:
    data: bytes
    pos: int
    end: int
    range_v: int
    code: int

    def __init__(self, data: bytes, start: int, end: int) -> None:
        self.data = data
        self.end = end
        if start + 5 > end or data[start] != 0:
            raise LZMAError("corrupt range coder header")
        self.code = (
            (data[start + 1] << 24)
            | (data[start + 2] << 16)
            | (data[start + 3] << 8)
            | data[start + 4]
        ) & 0xFFFFFFFF
        self.pos = start + 5
        self.range_v = 0xFFFFFFFF

    def normalize(self) -> None:
        while self.range_v < 0x01000000:
            if self.pos >= self.end:
                raise LZMAError("truncated range coder stream")
            self.code = ((self.code << 8) | self.data[self.pos]) & 0xFFFFFFFF
            self.pos += 1
            self.range_v = (self.range_v << 8) & 0xFFFFFFFF

    def decode_bit(self, probs: list[int], idx: int) -> int:
        self.normalize()
        prob: int = probs[idx]
        bound: int = (self.range_v >> 11) * prob
        if self.code < bound:
            self.range_v = bound
            probs[idx] = prob + ((2048 - prob) >> 5)
            return 0
        self.range_v -= bound
        self.code -= bound
        probs[idx] = prob - (prob >> 5)
        return 1

    def decode_direct_bits(self, num_bits: int) -> int:
        res: int = 0
        i: int = 0
        while i < num_bits:
            self.normalize()
            self.range_v = self.range_v >> 1
            res = res << 1
            if self.code >= self.range_v:
                self.code -= self.range_v
                res = res | 1
            i += 1
        return res


def _bit_tree_encode(
    re_enc: _RangeEnc, probs: list[int], base: int, num_bits: int, sym: int
) -> None:
    m: int = 1
    i: int = num_bits - 1
    while i >= 0:
        bit: int = (sym >> i) & 1
        re_enc.encode_bit(probs, base + m, bit)
        m = (m << 1) | bit
        i -= 1


def _bit_tree_decode(rd: _RangeDec, probs: list[int], base: int, num_bits: int) -> int:
    m: int = 1
    i: int = 0
    while i < num_bits:
        m = (m << 1) | rd.decode_bit(probs, base + m)
        i += 1
    return m - (1 << num_bits)


def _rev_bit_tree_encode(
    re_enc: _RangeEnc, probs: list[int], base: int, num_bits: int, sym: int
) -> None:
    m: int = 1
    i: int = 0
    while i < num_bits:
        bit: int = (sym >> i) & 1
        re_enc.encode_bit(probs, base + m, bit)
        m = (m << 1) | bit
        i += 1


def _rev_bit_tree_decode(rd: _RangeDec, probs: list[int], base: int, num_bits: int) -> int:
    m: int = 1
    sym: int = 0
    i: int = 0
    while i < num_bits:
        bit: int = rd.decode_bit(probs, base + m)
        m = (m << 1) | bit
        sym = sym | (bit << i)
        i += 1
    return sym


class _LenCoder:
    choice: list[int]
    low: list[int]
    mid: list[int]
    high: list[int]

    def __init__(self) -> None:
        self.choice = [_PROB_INIT, _PROB_INIT]
        self.low = [_PROB_INIT] * (16 * 8)
        self.mid = [_PROB_INIT] * (16 * 8)
        self.high = [_PROB_INIT] * 256

    def reset(self) -> None:
        self.choice[0] = _PROB_INIT
        self.choice[1] = _PROB_INIT
        i: int = 0
        while i < 128:
            self.low[i] = _PROB_INIT
            self.mid[i] = _PROB_INIT
            i += 1
        j: int = 0
        while j < 256:
            self.high[j] = _PROB_INIT
            j += 1

    def encode(self, re_enc: _RangeEnc, len_val: int, pos_state: int) -> None:
        if len_val < 8:
            re_enc.encode_bit(self.choice, 0, 0)
            _bit_tree_encode(re_enc, self.low, pos_state * 8, 3, len_val)
        elif len_val < 16:
            re_enc.encode_bit(self.choice, 0, 1)
            re_enc.encode_bit(self.choice, 1, 0)
            _bit_tree_encode(re_enc, self.mid, pos_state * 8, 3, len_val - 8)
        else:
            re_enc.encode_bit(self.choice, 0, 1)
            re_enc.encode_bit(self.choice, 1, 1)
            _bit_tree_encode(re_enc, self.high, 0, 8, len_val - 16)

    def decode(self, rd: _RangeDec, pos_state: int) -> int:
        if rd.decode_bit(self.choice, 0) == 0:
            return _bit_tree_decode(rd, self.low, pos_state * 8, 3)
        if rd.decode_bit(self.choice, 1) == 0:
            return 8 + _bit_tree_decode(rd, self.mid, pos_state * 8, 3)
        return 16 + _bit_tree_decode(rd, self.high, 0, 8)


class _LzmaState:
    lc: int
    lp: int
    pb: int
    lp_mask: int
    pb_mask: int
    state: int
    rep0: int
    rep1: int
    rep2: int
    rep3: int
    is_match: list[int]
    is_rep: list[int]
    is_rep_g0: list[int]
    is_rep_g1: list[int]
    is_rep_g2: list[int]
    is_rep0_long: list[int]
    pos_slot: list[int]
    pos_dec: list[int]
    align: list[int]
    lit_probs: list[int]
    len_coder: _LenCoder
    rep_len_coder: _LenCoder

    def __init__(self, lc: int, lp: int, pb: int) -> None:
        self.lc = lc
        self.lp = lp
        self.pb = pb
        self.lp_mask = (1 << lp) - 1
        self.pb_mask = (1 << pb) - 1
        self.state = 0
        self.rep0 = 0
        self.rep1 = 0
        self.rep2 = 0
        self.rep3 = 0
        lit_size: int = (1 << (lc + lp)) * 0x300
        self.is_match = [_PROB_INIT] * 192
        self.is_rep = [_PROB_INIT] * 12
        self.is_rep_g0 = [_PROB_INIT] * 12
        self.is_rep_g1 = [_PROB_INIT] * 12
        self.is_rep_g2 = [_PROB_INIT] * 12
        self.is_rep0_long = [_PROB_INIT] * 192
        self.pos_slot = [_PROB_INIT] * 256
        self.pos_dec = [_PROB_INIT] * 115
        self.align = [_PROB_INIT] * 16
        self.lit_probs = [_PROB_INIT] * lit_size
        self.len_coder = _LenCoder()
        self.rep_len_coder = _LenCoder()

    def reset_probs(self) -> None:
        self.state = 0
        self.rep0 = 0
        self.rep1 = 0
        self.rep2 = 0
        self.rep3 = 0
        i: int = 0
        while i < 192:
            self.is_match[i] = _PROB_INIT
            self.is_rep0_long[i] = _PROB_INIT
            i += 1
        i = 0
        while i < 12:
            self.is_rep[i] = _PROB_INIT
            self.is_rep_g0[i] = _PROB_INIT
            self.is_rep_g1[i] = _PROB_INIT
            self.is_rep_g2[i] = _PROB_INIT
            i += 1
        i = 0
        while i < 256:
            self.pos_slot[i] = _PROB_INIT
            i += 1
        i = 0
        while i < 115:
            self.pos_dec[i] = _PROB_INIT
            i += 1
        i = 0
        while i < 16:
            self.align[i] = _PROB_INIT
            i += 1
        lit_n: int = len(self.lit_probs)
        i = 0
        while i < lit_n:
            self.lit_probs[i] = _PROB_INIT
            i += 1
        self.len_coder.reset()
        self.rep_len_coder.reset()


def _update_state_lit(st: int) -> int:
    if st < 4:
        return 0
    if st < 10:
        return st - 3
    return st - 6


def _get_pos_slot(dist: int) -> int:
    if dist < 4:
        return dist
    msb: int = 0
    t: int = dist
    while t > 1:
        t = t >> 1
        msb += 1
    return (msb << 1) | ((dist >> (msb - 1)) & 1)


def _lzma1_decode(
    data: bytes,
    start: int,
    end: int,
    target_uncomp: int,
    out: list[int],
    dict_start: int,
    st: _LzmaState,
) -> None:
    rd: _RangeDec = _RangeDec(data, start, end)
    decoded: int = 0
    out_len: int = len(out)
    while target_uncomp < 0 or decoded < target_uncomp:
        pos_state: int = (out_len - dict_start) & st.pb_mask
        idx_st: int = (st.state << 4) + pos_state
        if rd.decode_bit(st.is_match, idx_st) == 0:
            prev_b: int = out[out_len - 1] if out_len > dict_start else 0
            lit_base: int = (
                (((out_len - dict_start) & st.lp_mask) << st.lc)
                + (prev_b >> (8 - st.lc))
            ) * 0x300
            sym: int = 1
            if st.state < 7:
                while sym < 0x100:
                    sym = (sym << 1) | rd.decode_bit(st.lit_probs, lit_base + sym)
            else:
                if out_len - dict_start <= st.rep0:
                    raise LZMAError("invalid rep0 for matched literal")
                match_b: int = out[out_len - st.rep0 - 1]
                offs: int = 0x100
                while sym < 0x100:
                    match_bit: int = (match_b >> 7) & 1
                    match_b = (match_b << 1) & 0xFF
                    lit_idx: int = (
                        lit_base + offs + (match_bit << 8) + sym
                        if offs != 0
                        else lit_base + sym
                    )
                    bit: int = rd.decode_bit(st.lit_probs, lit_idx)
                    sym = (sym << 1) | bit
                    if bit != match_bit:
                        offs = 0
            out.append(sym & 0xFF)
            out_len += 1
            decoded += 1
            st.state = _update_state_lit(st.state)
        else:
            mlen: int = 0
            if rd.decode_bit(st.is_rep, st.state) != 0:
                if rd.decode_bit(st.is_rep_g0, st.state) == 0:
                    if rd.decode_bit(st.is_rep0_long, idx_st) == 0:
                        st.state = 9 if st.state < 7 else 11
                        if out_len - dict_start <= st.rep0:
                            raise LZMAError("invalid short-rep distance")
                        out.append(out[out_len - st.rep0 - 1])
                        out_len += 1
                        decoded += 1
                        continue
                else:
                    if rd.decode_bit(st.is_rep_g1, st.state) == 0:
                        dist_r: int = st.rep1
                    else:
                        if rd.decode_bit(st.is_rep_g2, st.state) == 0:
                            dist_r = st.rep2
                        else:
                            dist_r = st.rep3
                            st.rep3 = st.rep2
                        st.rep2 = st.rep1
                    st.rep1 = st.rep0
                    st.rep0 = dist_r
                mlen = _MATCH_MIN_LEN + st.rep_len_coder.decode(rd, pos_state)
                st.state = 8 if st.state < 7 else 11
            else:
                st.rep3 = st.rep2
                st.rep2 = st.rep1
                st.rep1 = st.rep0
                len_val: int = st.len_coder.decode(rd, pos_state)
                mlen = _MATCH_MIN_LEN + len_val
                len_st: int = len_val if len_val < 4 else 3
                slot: int = _bit_tree_decode(rd, st.pos_slot, len_st * 64, 6)
                dist: int = slot
                if slot >= 4:
                    n_dir: int = (slot >> 1) - 1
                    dist = (2 | (slot & 1)) << n_dir
                    if slot < 14:
                        dist += _rev_bit_tree_decode(
                            rd, st.pos_dec, dist - slot, n_dir
                        )
                    else:
                        dist += rd.decode_direct_bits(n_dir - 4) << 4
                        dist += _rev_bit_tree_decode(rd, st.align, 0, 4)
                if dist == 0xFFFFFFFF:
                    return
                st.rep0 = dist
                st.state = 7 if st.state < 7 else 10

            if st.rep0 >= out_len - dict_start:
                raise LZMAError("match distance exceeds dictionary")
            if target_uncomp >= 0 and decoded + mlen > target_uncomp:
                raise LZMAError("match exceeds uncompressed size")
            copy_src: int = out_len - st.rep0 - 1
            ci: int = 0
            while ci < mlen:
                out.append(out[copy_src + ci])
                ci += 1
            out_len += mlen
            decoded += mlen


def _encode_literal(
    re_enc: _RangeEnc,
    st: _LzmaState,
    src: list[int],
    pos: int,
    dict_start: int,
) -> None:
    prev_b: int = src[pos - 1] if pos > dict_start else 0
    lit_base: int = (
        (((pos - dict_start) & st.lp_mask) << st.lc)
        + (prev_b >> (8 - st.lc))
    ) * 0x300
    byte_v: int = src[pos]
    sym: int = 1
    if st.state < 7:
        i: int = 7
        while i >= 0:
            bit: int = (byte_v >> i) & 1
            re_enc.encode_bit(st.lit_probs, lit_base + sym, bit)
            sym = (sym << 1) | bit
            i -= 1
    else:
        match_b: int = src[pos - st.rep0 - 1]
        offs: int = 0x100
        i = 7
        while i >= 0:
            match_bit: int = (match_b >> i) & 1
            bit = (byte_v >> i) & 1
            lit_idx: int = (
                lit_base + offs + (match_bit << 8) + sym
                if offs != 0
                else lit_base + sym
            )
            re_enc.encode_bit(st.lit_probs, lit_idx, bit)
            sym = (sym << 1) | bit
            if bit != match_bit:
                offs = 0
            i -= 1


def _encode_dist(re_enc: _RangeEnc, st: _LzmaState, dist: int, len_val: int) -> None:
    len_st: int = len_val if len_val < 4 else 3
    slot: int = _get_pos_slot(dist)
    _bit_tree_encode(re_enc, st.pos_slot, len_st * 64, 6, slot)
    if slot >= 4:
        n_dir: int = (slot >> 1) - 1
        base_d: int = (2 | (slot & 1)) << n_dir
        rem: int = dist - base_d
        if slot < 14:
            _rev_bit_tree_encode(re_enc, st.pos_dec, base_d - slot, n_dir, rem)
        else:
            re_enc.encode_direct_bits(rem >> 4, n_dir - 4)
            _rev_bit_tree_encode(re_enc, st.align, 0, 4, rem & 0xF)


def _match_len_at(src: list[int], p1: int, p2: int, limit: int) -> int:
    ln: int = 0
    while ln < limit and src[p1 + ln] == src[p2 + ln]:
        ln += 1
    return ln


def _lzma1_encode(
    src: list[int],
    start: int,
    end: int,
    dict_start: int,
    st: _LzmaState,
    write_eos: bool,
) -> bytes:
    re_enc: _RangeEnc = _RangeEnc()
    head: list[int] = [-1] * _HASH_SIZE
    win_len: int = end - dict_start
    prev: list[int] = [-1] * (win_len if win_len > 0 else 1)

    pos: int = start
    while pos < end:
        rel: int = pos - dict_start
        pos_state: int = rel & st.pb_mask
        idx_st: int = (st.state << 4) + pos_state
        max_len: int = end - pos
        if max_len > _MATCH_MAX_LEN:
            max_len = _MATCH_MAX_LEN

        # Evaluate rep0..rep3 matches.
        best_rep_idx: int = -1
        best_rep_len: int = 0
        if rel > st.rep0 and src[pos - st.rep0 - 1] == src[pos]:
            rl0: int = _match_len_at(src, pos - st.rep0 - 1, pos, max_len)
            best_rep_idx = 0
            best_rep_len = rl0
        if rel > st.rep1 and src[pos - st.rep1 - 1] == src[pos]:
            rl1: int = _match_len_at(src, pos - st.rep1 - 1, pos, max_len)
            if rl1 > best_rep_len:
                best_rep_idx = 1
                best_rep_len = rl1
        if rel > st.rep2 and src[pos - st.rep2 - 1] == src[pos]:
            rl2: int = _match_len_at(src, pos - st.rep2 - 1, pos, max_len)
            if rl2 > best_rep_len:
                best_rep_idx = 2
                best_rep_len = rl2
        if rel > st.rep3 and src[pos - st.rep3 - 1] == src[pos]:
            rl3: int = _match_len_at(src, pos - st.rep3 - 1, pos, max_len)
            if rl3 > best_rep_len:
                best_rep_idx = 3
                best_rep_len = rl3

        # 3-byte hash-chain match finder.
        best_len: int = 0
        best_dist: int = 0
        if max_len >= 3:
            h: int = ((src[pos] << 10) ^ (src[pos + 1] << 5) ^ src[pos + 2]) & _HASH_MASK
            cand: int = head[h]
            prev[rel] = cand
            head[h] = pos
            steps: int = 0
            while cand >= dict_start and steps < _CHAIN_LIMIT:
                dist_c: int = pos - cand - 1
                if dist_c >= _DICT_SIZE_ENC:
                    break
                if src[cand] == src[pos] and (
                    best_len == 0 or src[cand + best_len] == src[pos + best_len]
                ):
                    ml: int = _match_len_at(src, cand, pos, max_len)
                    if ml > best_len:
                        best_len = ml
                        best_dist = dist_c
                        if ml == max_len:
                            break
                cand = prev[cand - dict_start]
                steps += 1

        # Prefer Rep match when length >= 2 (or ShortRep for rep0 len 1), else new match >= 3.
        emit_kind: int = 0  # 0=lit, 1=shortrep, 2=rep, 3=match
        if best_rep_idx >= 0 and best_rep_len >= 2 and best_rep_len >= best_len - 1:
            emit_kind = 2
        elif best_len >= 3:
            emit_kind = 3
        elif best_rep_idx == 0 and best_rep_len >= 1 and rel > st.rep0:
            emit_kind = 1

        advance: int = 1
        if emit_kind == 0:
            re_enc.encode_bit(st.is_match, idx_st, 0)
            _encode_literal(re_enc, st, src, pos, dict_start)
            st.state = _update_state_lit(st.state)
            advance = 1
        elif emit_kind == 1:
            re_enc.encode_bit(st.is_match, idx_st, 1)
            re_enc.encode_bit(st.is_rep, st.state, 1)
            re_enc.encode_bit(st.is_rep_g0, st.state, 0)
            re_enc.encode_bit(st.is_rep0_long, idx_st, 0)
            st.state = 9 if st.state < 7 else 11
            advance = 1
        elif emit_kind == 2:
            re_enc.encode_bit(st.is_match, idx_st, 1)
            re_enc.encode_bit(st.is_rep, st.state, 1)
            if best_rep_idx == 0:
                re_enc.encode_bit(st.is_rep_g0, st.state, 0)
                re_enc.encode_bit(st.is_rep0_long, idx_st, 1)
            else:
                re_enc.encode_bit(st.is_rep_g0, st.state, 1)
                if best_rep_idx == 1:
                    re_enc.encode_bit(st.is_rep_g1, st.state, 0)
                    tmp_r: int = st.rep1
                    st.rep1 = st.rep0
                    st.rep0 = tmp_r
                elif best_rep_idx == 2:
                    re_enc.encode_bit(st.is_rep_g1, st.state, 1)
                    re_enc.encode_bit(st.is_rep_g2, st.state, 0)
                    tmp_r = st.rep2
                    st.rep2 = st.rep1
                    st.rep1 = st.rep0
                    st.rep0 = tmp_r
                else:
                    re_enc.encode_bit(st.is_rep_g1, st.state, 1)
                    re_enc.encode_bit(st.is_rep_g2, st.state, 1)
                    tmp_r = st.rep3
                    st.rep3 = st.rep2
                    st.rep2 = st.rep1
                    st.rep1 = st.rep0
                    st.rep0 = tmp_r
            st.rep_len_coder.encode(re_enc, best_rep_len - _MATCH_MIN_LEN, pos_state)
            st.state = 8 if st.state < 7 else 11
            advance = best_rep_len
        else:
            re_enc.encode_bit(st.is_match, idx_st, 1)
            re_enc.encode_bit(st.is_rep, st.state, 0)
            st.rep3 = st.rep2
            st.rep2 = st.rep1
            st.rep1 = st.rep0
            st.rep0 = best_dist
            lv: int = best_len - _MATCH_MIN_LEN
            st.len_coder.encode(re_enc, lv, pos_state)
            _encode_dist(re_enc, st, best_dist, lv)
            st.state = 7 if st.state < 7 else 10
            advance = best_len

        # Insert skipped match positions into hash chain for better compression.
        skip: int = 1
        while skip < advance:
            sp: int = pos + skip
            if sp + 2 < end:
                sr: int = sp - dict_start
                sh: int = ((src[sp] << 10) ^ (src[sp + 1] << 5) ^ src[sp + 2]) & _HASH_MASK
                prev[sr] = head[sh]
                head[sh] = sp
            skip += 1
        pos += advance

    if write_eos:
        eos_ps: int = (end - dict_start) & st.pb_mask
        re_enc.encode_bit(st.is_match, (st.state << 4) + eos_ps, 1)
        re_enc.encode_bit(st.is_rep, st.state, 0)
        st.len_coder.encode(re_enc, 0, eos_ps)
        _bit_tree_encode(re_enc, st.pos_slot, 0, 6, 63)
        re_enc.encode_direct_bits(0x3FFFFFF, 26)
        _rev_bit_tree_encode(re_enc, st.align, 0, 4, 0xF)

    return re_enc.flush()


def _lzma2_encode(data: bytes, lc: int = 3, lp: int = 0, pb: int = 2) -> bytes:
    n: int = len(data)
    if n == 0:
        return bytes_from_list([0x00])
    src: list[int] = [0] * n
    i: int = 0
    while i < n:
        src[i] = data[i]
        i += 1
    out: list[int] = []
    prop: int = _encode_props_byte(lc, lp, pb)
    st: _LzmaState = _LzmaState(lc, lp, pb)
    need_dict_reset: bool = True
    need_props: bool = True
    dict_start: int = 0
    pos: int = 0
    while pos < n:
        chunk_len: int = n - pos
        if chunk_len > _CHUNK_CAP:
            chunk_len = _CHUNK_CAP
        st.reset_probs()
        comp_payload: bytes = _lzma1_encode(
            src, pos, pos + chunk_len, dict_start, st, False
        )
        comp_len: int = len(comp_payload)
        u_m1: int = chunk_len - 1
        if comp_len < chunk_len and comp_len <= 65536:
            c_m1: int = comp_len - 1
            if need_dict_reset:
                ctrl: int = 0xE0 | ((u_m1 >> 16) & 0x1F)
                out.append(ctrl)
                out.append((u_m1 >> 8) & 0xFF)
                out.append(u_m1 & 0xFF)
                out.append((c_m1 >> 8) & 0xFF)
                out.append(c_m1 & 0xFF)
                out.append(prop)
                need_dict_reset = False
                need_props = False
            elif need_props:
                ctrl = 0xC0 | ((u_m1 >> 16) & 0x1F)
                out.append(ctrl)
                out.append((u_m1 >> 8) & 0xFF)
                out.append(u_m1 & 0xFF)
                out.append((c_m1 >> 8) & 0xFF)
                out.append(c_m1 & 0xFF)
                out.append(prop)
                need_props = False
            else:
                ctrl = 0xA0 | ((u_m1 >> 16) & 0x1F)
                out.append(ctrl)
                out.append((u_m1 >> 8) & 0xFF)
                out.append(u_m1 & 0xFF)
                out.append((c_m1 >> 8) & 0xFF)
                out.append(c_m1 & 0xFF)
            _append_bytes(out, comp_payload)
        else:
            if need_dict_reset:
                out.append(0x01)
                need_dict_reset = False
            else:
                out.append(0x02)
            need_props = True
            out.append((u_m1 >> 8) & 0xFF)
            out.append(u_m1 & 0xFF)
            k: int = 0
            while k < chunk_len:
                out.append(src[pos + k])
                k += 1
        pos += chunk_len
    out.append(0x00)
    return bytes_from_list(out)


def _lzma2_decode(data: bytes, start: int, end: int) -> tuple[bytes, int]:
    pos: int = start
    out: list[int] = []
    dict_start: int = 0
    st: _LzmaState | None = None
    while pos < end:
        ctrl: int = data[pos]
        pos += 1
        if ctrl == 0x00:
            return (bytes_from_list(out), pos)
        if ctrl == 0x01 or ctrl == 0x02:
            if pos + 2 > end:
                raise LZMAError("truncated LZMA2 uncompressed chunk")
            u_len: int = ((data[pos] << 8) | data[pos + 1]) + 1
            pos += 2
            if pos + u_len > end:
                raise LZMAError("truncated LZMA2 uncompressed payload")
            if ctrl == 0x01:
                dict_start = len(out)
            k: int = 0
            while k < u_len:
                out.append(data[pos + k])
                k += 1
            pos += u_len
            continue
        if ctrl < 0x80:
            raise LZMAError("invalid LZMA2 control byte")
        if pos + 4 > end:
            raise LZMAError("truncated LZMA2 compressed chunk header")
        reset_mode: int = (ctrl >> 5) & 3
        u_len_c: int = (((ctrl & 0x1F) << 16) | (data[pos] << 8) | data[pos + 1]) + 1
        c_len_c: int = ((data[pos + 2] << 8) | data[pos + 3]) + 1
        pos += 4
        if reset_mode >= 2:
            if pos >= end:
                raise LZMAError("truncated LZMA2 properties byte")
            lc, lp, pb = _decode_props_byte(data[pos])
            pos += 1
            st = _LzmaState(lc, lp, pb)
            if reset_mode == 3:
                dict_start = len(out)
        else:
            if st is None:
                raise LZMAError("LZMA2 chunk missing prior properties")
            if reset_mode == 1:
                st.reset_probs()
        if pos + c_len_c > end:
            raise LZMAError("truncated LZMA2 compressed payload")
        _lzma1_decode(data, pos, pos + c_len_c, u_len_c, out, dict_start, st)
        pos += c_len_c
    raise LZMAError("missing LZMA2 end-of-stream marker")


def _extract_raw_filter(
    filters: list[dict[str, int]] | None,
) -> tuple[int, int, int, int, int, int]:
    """Return `(main_id, delta_dist, lc, lp, pb, preset)` from raw filter list."""
    if filters is None or len(filters) == 0:
        raise LZMAError("FORMAT_RAW requires filters")
    delta_dist: int = 0
    main_id: int = -1
    lc: int = 3
    lp: int = 0
    pb: int = 2
    preset: int = 6
    i: int = 0
    while i < len(filters):
        flt: dict[str, int] = filters[i]
        if "id" not in flt:
            raise LZMAError("filter missing 'id'")
        fid: int = flt["id"]
        if fid == FILTER_DELTA:
            delta_dist = flt.get("dist", 1)
        elif fid in (FILTER_LZMA2, FILTER_LZMA1):
            main_id = fid
            if "lc" in flt:
                lc = flt["lc"]
            if "lp" in flt:
                lp = flt["lp"]
            if "pb" in flt:
                pb = flt["pb"]
            if "preset" in flt:
                preset = flt["preset"]
        else:
            raise LZMAError("unsupported filter id")
        i += 1
    if main_id < 0:
        raise LZMAError("filters must include LZMA1 or LZMA2")
    return (main_id, delta_dist, lc, lp, pb, preset)


def _encode_xz(data: bytes, check_type: int, delta_dist: int) -> bytes:
    out: list[int] = []
    # Stream header (12 bytes)
    _append_bytes(out, bytes_from_list(_XZ_MAGIC))
    hdr_flags: bytes = bytes_from_list([0x00, check_type & 0x0F])
    _append_bytes(out, hdr_flags)
    _put_u32_le(out, zlib.crc32(hdr_flags) & 0xFFFFFFFF)

    idx_unpadded: list[int] = []
    idx_uncomp: list[int] = []
    if len(data) > 0:
        work: bytes = _delta_encode(data, delta_dist) if delta_dist > 0 else data
        lz2: bytes = _lzma2_encode(work, 3, 0, 2)

        # Build block header (4-byte aligned with CRC-32)
        bh_body: list[int] = []
        n_flt: int = 2 if delta_dist > 0 else 1
        bh_body.append(n_flt - 1)  # flags: no explicit sizes
        if delta_dist > 0:
            _encode_vli(bh_body, FILTER_DELTA)
            _encode_vli(bh_body, 1)
            bh_body.append((delta_dist - 1) & 0xFF)
        _encode_vli(bh_body, FILTER_LZMA2)
        _encode_vli(bh_body, 1)
        bh_body.append(_DICT_PROP_ENC)

        raw_hdr_len: int = 1 + len(bh_body) + 4
        hdr_len: int = ((raw_hdr_len + 3) // 4) * 4
        bh: list[int] = [(hdr_len // 4) - 1]
        j: int = 0
        while j < len(bh_body):
            bh.append(bh_body[j])
            j += 1
        while len(bh) < hdr_len - 4:
            bh.append(0x00)
        bh_crc: int = zlib.crc32(bytes_from_list(bh)) & 0xFFFFFFFF
        _put_u32_le(bh, bh_crc)

        _append_bytes(out, bytes_from_list(bh))
        _append_bytes(out, lz2)
        pad_n: int = (4 - (len(lz2) & 3)) & 3
        pk: int = 0
        while pk < pad_n:
            out.append(0x00)
            pk += 1
        chk_bytes: bytes = _compute_check(data, check_type)
        _append_bytes(out, chk_bytes)

        idx_unpadded.append(hdr_len + len(lz2) + len(chk_bytes))
        idx_uncomp.append(len(data))

    # Stream index (4-byte aligned with CRC-32)
    idx_buf: list[int] = [0x00]
    _encode_vli(idx_buf, len(idx_unpadded))
    ri: int = 0
    while ri < len(idx_unpadded):
        _encode_vli(idx_buf, idx_unpadded[ri])
        _encode_vli(idx_buf, idx_uncomp[ri])
        ri += 1
    while (len(idx_buf) & 3) != 0:
        idx_buf.append(0x00)
    idx_crc: int = zlib.crc32(bytes_from_list(idx_buf)) & 0xFFFFFFFF
    _put_u32_le(idx_buf, idx_crc)
    _append_bytes(out, bytes_from_list(idx_buf))

    # Stream footer (12 bytes)
    backward_size: int = (len(idx_buf) // 4) - 1
    ft_body: list[int] = []
    _put_u32_le(ft_body, backward_size)
    ft_body.append(0x00)
    ft_body.append(check_type & 0x0F)
    ft_crc: int = zlib.crc32(bytes_from_list(ft_body)) & 0xFFFFFFFF
    _put_u32_le(out, ft_crc)
    _append_bytes(out, bytes_from_list(ft_body))
    out.append(0x59)  # 'Y'
    out.append(0x5A)  # 'Z'
    return bytes_from_list(out)


def _decode_xz_stream(data: bytes, start: int) -> tuple[bytes, int, int]:
    n: int = len(data)
    if start + 12 > n:
        raise LZMAError("truncated XZ stream header")
    mi: int = 0
    while mi < 6:
        if data[start + mi] != _XZ_MAGIC[mi]:
            raise LZMAError("invalid XZ magic")
        mi += 1
    flags_b: bytes = _slice_bytes(data, start + 6, 2)
    if flags_b[0] != 0x00 or (flags_b[1] & 0xF0) != 0:
        raise LZMAError("unsupported XZ stream flags")
    hdr_crc: int = _u32_le(data, start + 8)
    if (zlib.crc32(flags_b) & 0xFFFFFFFF) != hdr_crc:
        raise LZMAError("XZ stream header CRC mismatch")
    check_type: int = flags_b[1] & 0x0F
    chk_sz: int = _check_len(check_type)

    pos: int = start + 12
    stream_out: list[int] = []
    blk_unpadded: list[int] = []
    blk_uncomp: list[int] = []

    while pos < n:
        hdr_sz_b: int = data[pos]
        if hdr_sz_b == 0x00:
            # Index record starts here.
            idx_start: int = pos
            pos += 1
            num_recs, pos = _decode_vli(data, pos, n)
            if num_recs != len(blk_unpadded):
                raise LZMAError("XZ index record count mismatch")
            ri: int = 0
            while ri < num_recs:
                up_sz, pos = _decode_vli(data, pos, n)
                uc_sz, pos = _decode_vli(data, pos, n)
                if up_sz != blk_unpadded[ri] or uc_sz != blk_uncomp[ri]:
                    raise LZMAError("XZ index size mismatch")
                ri += 1
            while ((pos - idx_start) & 3) != 0:
                if pos >= n or data[pos] != 0x00:
                    raise LZMAError("invalid XZ index padding")
                pos += 1
            if pos + 4 + 12 > n:
                raise LZMAError("truncated XZ index CRC or footer")
            idx_crc_exp: int = _u32_le(data, pos)
            idx_raw: bytes = _slice_bytes(data, idx_start, pos - idx_start)
            if (zlib.crc32(idx_raw) & 0xFFFFFFFF) != idx_crc_exp:
                raise LZMAError("XZ index CRC mismatch")
            pos += 4
            idx_total_len: int = pos - idx_start

            # Stream footer (12 bytes)
            ft_crc_exp: int = _u32_le(data, pos)
            ft_body: bytes = _slice_bytes(data, pos + 4, 6)
            if (zlib.crc32(ft_body) & 0xFFFFFFFF) != ft_crc_exp:
                raise LZMAError("XZ footer CRC mismatch")
            bwd_sz: int = _u32_le(data, pos + 4)
            if (bwd_sz + 1) * 4 != idx_total_len:
                raise LZMAError("XZ footer backward size mismatch")
            if ft_body[4] != flags_b[0] or ft_body[5] != flags_b[1]:
                raise LZMAError("XZ footer flags mismatch")
            if data[pos + 10] != 0x59 or data[pos + 11] != 0x5A:
                raise LZMAError("invalid XZ footer magic")
            pos += 12
            return (bytes_from_list(stream_out), pos, check_type)

        bh_len: int = (hdr_sz_b + 1) * 4
        if pos + bh_len > n:
            raise LZMAError("truncated XZ block header")
        bh_crc_exp: int = _u32_le(data, pos + bh_len - 4)
        bh_raw: bytes = _slice_bytes(data, pos, bh_len - 4)
        if (zlib.crc32(bh_raw) & 0xFFFFFFFF) != bh_crc_exp:
            raise LZMAError("XZ block header CRC mismatch")
        b_flags: int = data[pos + 1]
        n_filters: int = (b_flags & 3) + 1
        if (b_flags & 0x3C) != 0:
            raise LZMAError("reserved XZ block header flags set")
        cur_p: int = pos + 2
        bh_end: int = pos + bh_len - 4
        if (b_flags & 0x40) != 0:
            _exp_comp, cur_p = _decode_vli(data, cur_p, bh_end)
        if (b_flags & 0x80) != 0:
            _exp_uncomp, cur_p = _decode_vli(data, cur_p, bh_end)
        delta_dists: list[int] = []
        has_lzma2: bool = False
        fi: int = 0
        while fi < n_filters:
            fid, cur_p = _decode_vli(data, cur_p, bh_end)
            plen, cur_p = _decode_vli(data, cur_p, bh_end)
            if cur_p + plen > bh_end:
                raise LZMAError("truncated XZ filter properties")
            if fid == FILTER_DELTA:
                if plen != 1:
                    raise LZMAError("invalid Delta property size")
                delta_dists.append(data[cur_p] + 1)
            elif fid == FILTER_LZMA2:
                if plen != 1 or fi != n_filters - 1:
                    raise LZMAError("invalid LZMA2 filter placement")
                _d_sz: int = _decode_dict_prop(data[cur_p])
                has_lzma2 = True
            else:
                raise LZMAError("unsupported XZ filter id")
            cur_p += plen
            fi += 1
        if not has_lzma2:
            raise LZMAError("XZ block missing LZMA2 filter")
        while cur_p < bh_end:
            if data[cur_p] != 0x00:
                raise LZMAError("non-zero XZ block header padding")
            cur_p += 1

        payload_start: int = pos + bh_len
        dec_block, payload_end = _lzma2_decode(data, payload_start, n)
        comp_payload_len: int = payload_end - payload_start
        pad_len: int = (4 - (comp_payload_len & 3)) & 3
        chk_pos: int = payload_end + pad_len
        if chk_pos + chk_sz > n:
            raise LZMAError("truncated XZ block check")

        # Apply prefilters in reverse order.
        di: int = len(delta_dists) - 1
        while di >= 0:
            dec_block = _delta_decode(dec_block, delta_dists[di])
            di -= 1

        if chk_sz > 0:
            exp_chk: bytes = _slice_bytes(data, chk_pos, chk_sz)
            got_chk: bytes = _compute_check(dec_block, check_type)
            if exp_chk != got_chk:
                raise LZMAError("XZ block integrity check mismatch")

        _append_bytes(stream_out, dec_block)
        blk_unpadded.append(bh_len + comp_payload_len + chk_sz)
        blk_uncomp.append(len(dec_block))
        pos = chk_pos + chk_sz

    raise LZMAError("unexpected EOF in XZ stream")


def _encode_alone(data: bytes) -> bytes:
    lc: int = 3
    lp: int = 0
    pb: int = 2
    out: list[int] = [_encode_props_byte(lc, lp, pb)]
    _put_u32_le(out, _DICT_SIZE_ENC)
    _put_u32_le(out, 0xFFFFFFFF)
    _put_u32_le(out, 0xFFFFFFFF)
    n: int = len(data)
    src: list[int] = [0] * n
    i: int = 0
    while i < n:
        src[i] = data[i]
        i += 1
    st: _LzmaState = _LzmaState(lc, lp, pb)
    payload: bytes = _lzma1_encode(src, 0, n, 0, st, True)
    _append_bytes(out, payload)
    return bytes_from_list(out)


def _decode_alone(data: bytes) -> bytes:
    n: int = len(data)
    if n < 13:
        raise LZMAError("truncated LZMA_ALONE header")
    lc, lp, pb = _decode_props_byte(data[0])
    _dict_sz: int = _u32_le(data, 1)
    size_lo: int = _u32_le(data, 5)
    size_hi: int = _u32_le(data, 9)
    target: int = -1
    if not (size_lo == 0xFFFFFFFF and size_hi == 0xFFFFFFFF):
        target = size_lo | (size_hi << 32)
    out: list[int] = []
    st: _LzmaState = _LzmaState(lc, lp, pb)
    _lzma1_decode(data, 13, n, target, out, 0, st)
    return bytes_from_list(out)


def _is_xz_magic(data: bytes, pos: int) -> bool:
    if pos + 6 > len(data):
        return False
    i: int = 0
    while i < 6:
        if data[pos + i] != _XZ_MAGIC[i]:
            return False
        i += 1
    return True


def compress(
    data: bytes,
    format: int = FORMAT_XZ,
    check: int = -1,
    preset: int = PRESET_DEFAULT,
    filters: list[dict[str, int]] | None = None,
) -> bytes:
    """Compress `data` in `FORMAT_XZ`, `FORMAT_ALONE`, or `FORMAT_RAW`."""
    _pr: int = preset
    eff_fmt: int = format
    if eff_fmt == FORMAT_XZ:
        eff_chk: int = CHECK_CRC64 if check < 0 else check
        delta_d: int = 0
        if filters is not None:
            _mid, delta_d, _lc, _lp, _pb, _pf = _extract_raw_filter(filters)
        return _encode_xz(data, eff_chk, delta_d)
    if eff_fmt == FORMAT_ALONE:
        return _encode_alone(data)
    if eff_fmt == FORMAT_RAW:
        main_id, delta_raw, lc, lp, pb, _pr2 = _extract_raw_filter(filters)
        work: bytes = _delta_encode(data, delta_raw) if delta_raw > 0 else data
        if main_id == FILTER_LZMA2:
            return _lzma2_encode(work, lc, lp, pb)
        n: int = len(work)
        src: list[int] = [0] * n
        i: int = 0
        while i < n:
            src[i] = work[i]
            i += 1
        st: _LzmaState = _LzmaState(lc, lp, pb)
        return _lzma1_encode(src, 0, n, 0, st, True)
    raise LZMAError("unsupported format")


def decompress(
    data: bytes,
    format: int = FORMAT_AUTO,
    memlimit: int = 0,
    filters: list[dict[str, int]] | None = None,
) -> bytes:
    """Decompress `FORMAT_XZ`, `FORMAT_ALONE`, or `FORMAT_RAW` data."""
    _ml: int = memlimit
    n: int = len(data)
    if n == 0:
        return b""
    eff_fmt: int = format
    if eff_fmt == FORMAT_AUTO:
        eff_fmt = FORMAT_XZ if _is_xz_magic(data, 0) else FORMAT_ALONE
    if eff_fmt == FORMAT_XZ:
        out: list[int] = []
        pos: int = 0
        while pos < n:
            while pos < n and data[pos] == 0x00:
                pos += 1
            if pos >= n:
                break
            chunk, next_pos, _chk = _decode_xz_stream(data, pos)
            _append_bytes(out, chunk)
            pos = next_pos
        return bytes_from_list(out)
    if eff_fmt == FORMAT_ALONE:
        return _decode_alone(data)
    if eff_fmt == FORMAT_RAW:
        main_id, delta_raw, lc, lp, pb, _pr2 = _extract_raw_filter(filters)
        if main_id == FILTER_LZMA2:
            raw_out, _end_p = _lzma2_decode(data, 0, n)
        else:
            out_r: list[int] = []
            st_r: _LzmaState = _LzmaState(lc, lp, pb)
            _lzma1_decode(data, 0, n, -1, out_r, 0, st_r)
            raw_out = bytes_from_list(out_r)
        if delta_raw > 0:
            raw_out = _delta_decode(raw_out, delta_raw)
        return raw_out
    raise LZMAError("unsupported format")


class LZMACompressor:
    """Incremental LZMA/XZ compressor (emits stream on `flush()`)."""

    _format: int
    _check: int
    _preset: int
    _filters: list[dict[str, int]] | None
    _buf: list[int]
    _flushed: bool

    def __init__(
        self,
        format: int = FORMAT_XZ,
        check: int = -1,
        preset: int = PRESET_DEFAULT,
        filters: list[dict[str, int]] | None = None,
    ) -> None:
        self._format = format
        self._check = check
        self._preset = preset
        self._filters = filters
        self._buf = []
        self._flushed = False

    def compress(self, data: bytes) -> bytes:
        if self._flushed:
            raise LZMAError("compressor already flushed")
        _append_bytes(self._buf, data)
        return b""

    def flush(self) -> bytes:
        if self._flushed:
            raise LZMAError("repeated call to flush()")
        self._flushed = True
        return compress(
            bytes_from_list(self._buf),
            self._format,
            self._check,
            self._preset,
            self._filters,
        )


class LZMADecompressor:
    """Incremental LZMA/XZ decompressor for complete streams."""

    eof: bool
    needs_input: bool
    unused_data: bytes
    check: int
    _format: int
    _memlimit: int
    _filters: list[dict[str, int]] | None

    def __init__(
        self,
        format: int = FORMAT_AUTO,
        memlimit: int = 0,
        filters: list[dict[str, int]] | None = None,
    ) -> None:
        self.eof = False
        self.needs_input = True
        self.unused_data = b""
        self.check = CHECK_NONE
        self._format = format
        self._memlimit = memlimit
        self._filters = filters

    def decompress(self, data: bytes) -> bytes:
        if self.eof:
            raise LZMAError("end of stream already reached")
        eff_fmt: int = self._format
        if eff_fmt == FORMAT_AUTO:
            eff_fmt = FORMAT_XZ if _is_xz_magic(data, 0) else FORMAT_ALONE
        if eff_fmt == FORMAT_XZ:
            chunk, next_pos, chk_t = _decode_xz_stream(data, 0)
            self.check = chk_t
            self.eof = True
            self.needs_input = False
            if next_pos < len(data):
                self.unused_data = _slice_bytes(data, next_pos, len(data) - next_pos)
            return chunk
        res: bytes = decompress(data, eff_fmt, self._memlimit, self._filters)
        self.eof = True
        self.needs_input = False
        return res


class LZMAFile:
    """Context-managed binary XZ/LZMA file reader/writer."""

    _path: str
    _mode: str
    _format: int
    _check: int
    _preset: int
    _filters: list[dict[str, int]] | None
    _buf: list[int]
    _rdata: bytes
    _rpos: int
    _rloaded: bool
    _closed: bool

    def __init__(
        self,
        filename: str,
        mode: str = "rb",
        format: int = -1,
        check: int = -1,
        preset: int = PRESET_DEFAULT,
        filters: list[dict[str, int]] | None = None,
    ) -> None:
        self._path = filename
        self._mode = mode
        self._format = format
        self._check = check
        self._preset = preset
        self._filters = filters
        self._buf = []
        self._rdata = b""
        self._rpos = 0
        self._rloaded = False
        self._closed = False

    def __enter__(self) -> LZMAFile:
        return self

    def __exit__(self) -> None:
        self.close()

    def _ensure_loaded(self) -> None:
        if not self._rloaded:
            raw: bytes = Path(self._path).read_bytes()
            fmt_r: int = FORMAT_AUTO if self._format < 0 else self._format
            self._rdata = decompress(raw, fmt_r, 0, self._filters)
            self._rpos = 0
            self._rloaded = True

    def read(self, size: int = -1) -> bytes:
        self._ensure_loaded()
        total: int = len(self._rdata)
        if self._rpos >= total:
            return b""
        if size < 0 or self._rpos + size >= total:
            rem: bytes = _slice_bytes(self._rdata, self._rpos, total - self._rpos)
            self._rpos = total
            return rem
        chunk: bytes = _slice_bytes(self._rdata, self._rpos, size)
        self._rpos += size
        return chunk

    def write(self, data: bytes) -> int:
        _append_bytes(self._buf, data)
        return len(data)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if "w" in self._mode or "a" in self._mode:
            payload: bytes = bytes_from_list(self._buf)
            fmt_w: int = FORMAT_XZ if self._format < 0 else self._format
            if "a" in self._mode and Path(self._path).exists():
                prev_raw: bytes = Path(self._path).read_bytes()
                prev_dec: bytes = decompress(
                    prev_raw,
                    FORMAT_AUTO if self._format < 0 else self._format,
                    0,
                    self._filters,
                )
                payload = _concat_bytes(prev_dec, payload)
            comp: bytes = compress(payload, fmt_w, self._check, self._preset, self._filters)
            Path(self._path).write_bytes(comp)


def open(
    filename: str,
    mode: str = "rb",
    format: int = -1,
    check: int = -1,
    preset: int = PRESET_DEFAULT,
    filters: list[dict[str, int]] | None = None,
) -> LZMAFile:
    """Open an XZ/LZMA-compressed binary file for reading (`rb`) or writing (`wb`)."""
    return LZMAFile(filename, mode, format, check, preset, filters)
