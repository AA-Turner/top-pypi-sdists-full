"""Pure-FASM compiled `hashlib` module (SHA-256 derived directly from prime roots)."""

from __future__ import annotations

from math import floor, sqrt

from _pyfasmc_native import bytes_from_list, fmt_int_base

_MASK32: int = 0xFFFFFFFF


def _rotr(x: int, n: int) -> int:
    v: int = x & _MASK32
    return ((v >> n) | (v << (32 - n))) & _MASK32


def _rotl(x: int, n: int) -> int:
    v: int = x & _MASK32
    return ((v << n) | (v >> (32 - n))) & _MASK32


def _first_primes(count: int) -> list[int]:
    primes: list[int] = []
    cand: int = 2
    while len(primes) < count:
        is_p: bool = True
        d: int = 2
        while d * d <= cand:
            if cand % d == 0:
                is_p = False
                break
            d += 1
        if is_p:
            primes.append(cand)
        cand += 1
    return primes


def _frac_to_u32(val: float) -> int:
    frac: float = val - floor(val)
    return int(frac * 4294967296.0) & _MASK32


def _cbrt(x: float) -> float:
    g: float = x / 3.0 if x > 1.0 else 1.0
    i: int = 0
    while i < 24:
        g = (2.0 * g + x / (g * g)) / 3.0
        i += 1
    return g


def _compress_sha256_block(
    h: list[int], msg: list[int], offset: int, k: list[int], w: list[int]
) -> None:
    j: int = 0
    while j < 16:
        p: int = offset + j * 4
        w[j] = (
            (msg[p] << 24) | (msg[p + 1] << 16) | (msg[p + 2] << 8) | msg[p + 3]
        ) & _MASK32
        j += 1
    while j < 64:
        x15: int = w[j - 15]
        x2: int = w[j - 2]
        s0: int = _rotr(x15, 7) ^ _rotr(x15, 18) ^ (x15 >> 3)
        s1: int = _rotr(x2, 17) ^ _rotr(x2, 19) ^ (x2 >> 10)
        w[j] = (w[j - 16] + s0 + w[j - 7] + s1) & _MASK32
        j += 1

    a: int = h[0]
    b: int = h[1]
    c: int = h[2]
    d_reg: int = h[3]
    e: int = h[4]
    f: int = h[5]
    g: int = h[6]
    hv: int = h[7]

    t: int = 0
    while t < 64:
        big_s1: int = _rotr(e, 6) ^ _rotr(e, 11) ^ _rotr(e, 25)
        ch: int = (e & f) ^ (((~e) & _MASK32) & g)
        tmp1: int = (hv + big_s1 + ch + k[t] + w[t]) & _MASK32
        big_s0: int = _rotr(a, 2) ^ _rotr(a, 13) ^ _rotr(a, 22)
        maj: int = (a & b) ^ (a & c) ^ (b & c)
        tmp2: int = (big_s0 + maj) & _MASK32
        hv = g
        g = f
        f = e
        e = (d_reg + tmp1) & _MASK32
        d_reg = c
        c = b
        b = a
        a = (tmp1 + tmp2) & _MASK32
        t += 1

    h[0] = (h[0] + a) & _MASK32
    h[1] = (h[1] + b) & _MASK32
    h[2] = (h[2] + c) & _MASK32
    h[3] = (h[3] + d_reg) & _MASK32
    h[4] = (h[4] + e) & _MASK32
    h[5] = (h[5] + f) & _MASK32
    h[6] = (h[6] + g) & _MASK32
    h[7] = (h[7] + hv) & _MASK32


def _hex_from_digest(raw: bytes) -> str:
    parts: list[str] = []
    i: int = 0
    n: int = len(raw)
    while i < n:
        hx: str = fmt_int_base(raw[i], 16, False)
        parts.append("0" + hx if len(hx) == 1 else hx)
        i += 1
    return "".join(parts)


def _build_sha256_h() -> list[int]:
    primes: list[int] = _first_primes(8)
    return [_frac_to_u32(sqrt(primes[i])) for i in range(8)]


def _build_sha256_k() -> list[int]:
    primes: list[int] = _first_primes(64)
    return [_frac_to_u32(_cbrt(primes[i])) for i in range(64)]


_SHA256_H: list[int] = _build_sha256_h()
_SHA256_K: list[int] = _build_sha256_k()


class _Sha256Hasher:
    """Incremental FIPS 180-4 SHA-256 hasher with O(1) memory."""

    h: list[int]
    k: list[int]
    tail: list[int]
    w: list[int]
    total_len: int

    def __init__(self) -> None:
        self.h = [_SHA256_H[i] for i in range(8)]
        self.k = _SHA256_K
        self.tail = []
        self.w = [0 for _ in range(64)]
        self.total_len = 0

    def update(self, data: bytes) -> None:
        n: int = len(data)
        self.total_len += n
        i: int = 0
        while i < n:
            self.tail.append(data[i])
            i += 1
            if len(self.tail) == 64:
                _compress_sha256_block(self.h, self.tail, 0, self.k, self.w)
                self.tail = []

    def digest(self) -> bytes:
        h_copy: list[int] = [self.h[i] for i in range(8)]
        msg: list[int] = [self.tail[i] for i in range(len(self.tail))]
        bit_len: int = self.total_len * 8
        msg.append(0x80)
        while len(msg) % 64 != 56:
            msg.append(0)
        shift: int = 56
        while shift >= 0:
            msg.append((bit_len >> shift) & 255)
            shift -= 8
        offset: int = 0
        total: int = len(msg)
        while offset < total:
            _compress_sha256_block(h_copy, msg, offset, self.k, self.w)
            offset += 64
        out: list[int] = []
        idx: int = 0
        while idx < 8:
            word: int = h_copy[idx]
            out.append((word >> 24) & 255)
            out.append((word >> 16) & 255)
            out.append((word >> 8) & 255)
            out.append(word & 255)
            idx += 1
        return bytes_from_list(out)

    def hexdigest(self) -> str:
        return _hex_from_digest(self.digest())


def _sha256_hasher(data: bytes = b"") -> _Sha256Hasher:
    h: _Sha256Hasher = _Sha256Hasher()
    if len(data) > 0:
        h.update(data)
    return h


def sha256_bytes(data: bytes) -> bytes:
    h: _Sha256Hasher = _Sha256Hasher()
    h.update(data)
    return h.digest()


def sha256(data: bytes) -> str:
    return _hex_from_digest(sha256_bytes(data))


def _hmac_sha256_bytes(key: bytes, msg: bytes) -> bytes:
    k_list: list[int] = []
    if len(key) > 64:
        kh: bytes = sha256_bytes(key)
        ki: int = 0
        while ki < len(kh):
            k_list.append(kh[ki])
            ki += 1
    else:
        ki = 0
        while ki < len(key):
            k_list.append(key[ki])
            ki += 1
    while len(k_list) < 64:
        k_list.append(0)
    inner: list[int] = []
    outer: list[int] = []
    i: int = 0
    while i < 64:
        inner.append(k_list[i] ^ 0x36)
        outer.append(k_list[i] ^ 0x5C)
        i += 1
    mi: int = 0
    while mi < len(msg):
        inner.append(msg[mi])
        mi += 1
    in_hash: bytes = sha256_bytes(bytes_from_list(inner))
    hi: int = 0
    while hi < len(in_hash):
        outer.append(in_hash[hi])
        hi += 1
    return sha256_bytes(bytes_from_list(outer))


def sha1_bytes(data: bytes) -> bytes:
    """RFC 3174 / FIPS 180-4 SHA-1 digest in pure compiled FASM."""
    h0: int = 0x67452301
    h1: int = 0xEFCDAB89
    h2: int = 0x98BADCFE
    h3: int = 0x10325476
    h4: int = 0xC3D2E1F0

    msg: list[int] = []
    n: int = len(data)
    i: int = 0
    while i < n:
        msg.append(data[i])
        i += 1
    bit_len: int = n * 8
    msg.append(0x80)
    while len(msg) % 64 != 56:
        msg.append(0)
    shift: int = 56
    while shift >= 0:
        msg.append((bit_len >> shift) & 255)
        shift -= 8

    offset: int = 0
    total: int = len(msg)
    w: list[int] = [0 for _ in range(80)]
    while offset < total:
        j: int = 0
        while j < 16:
            p: int = offset + j * 4
            w[j] = (
                (msg[p] << 24) | (msg[p + 1] << 16) | (msg[p + 2] << 8) | msg[p + 3]
            ) & _MASK32
            j += 1
        while j < 80:
            w[j] = _rotl(w[j - 3] ^ w[j - 8] ^ w[j - 14] ^ w[j - 16], 1)
            j += 1

        a: int = h0
        b: int = h1
        c: int = h2
        d_reg: int = h3
        e: int = h4

        t: int = 0
        while t < 80:
            f: int = 0
            k_val: int = 0
            if t < 20:
                f = (b & c) | (((~b) & _MASK32) & d_reg)
                k_val = 0x5A827999
            elif t < 40:
                f = b ^ c ^ d_reg
                k_val = 0x6ED9EBA1
            elif t < 60:
                f = (b & c) | (b & d_reg) | (c & d_reg)
                k_val = 0x8F1BBCDC
            else:
                f = b ^ c ^ d_reg
                k_val = 0xCA62C1D6
            temp: int = (_rotl(a, 5) + f + e + k_val + w[t]) & _MASK32
            e = d_reg
            d_reg = c
            c = _rotl(b, 30)
            b = a
            a = temp
            t += 1

        h0 = (h0 + a) & _MASK32
        h1 = (h1 + b) & _MASK32
        h2 = (h2 + c) & _MASK32
        h3 = (h3 + d_reg) & _MASK32
        h4 = (h4 + e) & _MASK32
        offset += 64

    words: list[int] = [h0, h1, h2, h3, h4]
    digest: list[int] = []
    idx: int = 0
    while idx < 5:
        word: int = words[idx]
        digest.append((word >> 24) & 255)
        digest.append((word >> 16) & 255)
        digest.append((word >> 8) & 255)
        digest.append(word & 255)
        idx += 1
    return bytes_from_list(digest)


def sha1(data: bytes) -> str:
    raw: bytes = sha1_bytes(data)
    parts: list[str] = []
    i: int = 0
    while i < 20:
        hx: str = fmt_int_base(raw[i], 16, False)
        parts.append("0" + hx if len(hx) == 1 else hx)
        i += 1
    return "".join(parts)


def _hmac_sha1_bytes(key: bytes, msg: bytes) -> bytes:
    k_list: list[int] = []
    if len(key) > 64:
        kh: bytes = sha1_bytes(key)
        ki: int = 0
        while ki < len(kh):
            k_list.append(kh[ki])
            ki += 1
    else:
        ki = 0
        while ki < len(key):
            k_list.append(key[ki])
            ki += 1
    while len(k_list) < 64:
        k_list.append(0)
    inner: list[int] = []
    outer: list[int] = []
    i: int = 0
    while i < 64:
        inner.append(k_list[i] ^ 0x36)
        outer.append(k_list[i] ^ 0x5C)
        i += 1
    mi: int = 0
    while mi < len(msg):
        inner.append(msg[mi])
        mi += 1
    in_hash: bytes = sha1_bytes(bytes_from_list(inner))
    hi: int = 0
    while hi < len(in_hash):
        outer.append(in_hash[hi])
        hi += 1
    return sha1_bytes(bytes_from_list(outer))


def pbkdf2_hmac(
    hash_name: str,
    password: bytes,
    salt: bytes,
    iterations: int,
    dklen: int = 32,
) -> bytes:
    """RFC 2898 PBKDF2-HMAC-SHA256 / SHA-1 key derivation in pure compiled FASM."""
    algo: str = hash_name.lower()
    if algo != "sha256" and algo != "sha1":
        raise ValueError("Only 'sha256' and 'sha1' are supported in pure-FASM pbkdf2_hmac")
    if iterations < 1 or dklen < 1:
        raise ValueError("iterations and dklen must be positive")
    if algo == "sha256":
        k_pad: list[int] = []
        if len(password) > 64:
            kh: bytes = sha256_bytes(password)
            ki: int = 0
            while ki < len(kh):
                k_pad.append(kh[ki])
                ki += 1
        else:
            ki = 0
            while ki < len(password):
                k_pad.append(password[ki])
                ki += 1
        while len(k_pad) < 64:
            k_pad.append(0)
        ipad_blk: list[int] = [k_pad[idx_p] ^ 0x36 for idx_p in range(64)]
        opad_blk: list[int] = [k_pad[idx_p] ^ 0x5C for idx_p in range(64)]
        w_buf: list[int] = [0 for _ in range(64)]
        ipad_h: list[int] = [_SHA256_H[idx_h] for idx_h in range(8)]
        _compress_sha256_block(ipad_h, ipad_blk, 0, _SHA256_K, w_buf)
        opad_h: list[int] = [_SHA256_H[idx_h] for idx_h in range(8)]
        _compress_sha256_block(opad_h, opad_blk, 0, _SHA256_K, w_buf)
        # Preallocated 64-byte padded block for 32-byte digest rounds (96 bytes = 768 bits).
        blk96: list[int] = [0 for _ in range(64)]
        blk96[32] = 0x80
        blk96[62] = 0x03
        blk96[63] = 0x00
        h_tmp: list[int] = [0 for _ in range(8)]
        out_fast: list[int] = []
        b_idx: int = 1
        while len(out_fast) < dklen:
            # First round U_1 = HMAC(password, salt || INT_32_BE(b_idx))
            sb_f: list[int] = [ipad_blk[i0] for i0 in range(64)]
            si0: int = 0
            while si0 < len(salt):
                sb_f.append(salt[si0])
                si0 += 1
            sb_f.append((b_idx >> 24) & 255)
            sb_f.append((b_idx >> 16) & 255)
            sb_f.append((b_idx >> 8) & 255)
            sb_f.append(b_idx & 255)
            in_b_len: int = len(sb_f) * 8
            sb_f.append(0x80)
            while len(sb_f) % 64 != 56:
                sb_f.append(0)
            sh_i: int = 56
            while sh_i >= 0:
                sb_f.append((in_b_len >> sh_i) & 255)
                sh_i -= 8
            for ih in range(8):
                h_tmp[ih] = _SHA256_H[ih]
            off_i: int = 0
            while off_i < len(sb_f):
                _compress_sha256_block(h_tmp, sb_f, off_i, _SHA256_K, w_buf)
                off_i += 64
            for wi in range(8):
                wd: int = h_tmp[wi]
                blk96[wi * 4] = (wd >> 24) & 255
                blk96[wi * 4 + 1] = (wd >> 16) & 255
                blk96[wi * 4 + 2] = (wd >> 8) & 255
                blk96[wi * 4 + 3] = wd & 255
            for ih in range(8):
                h_tmp[ih] = opad_h[ih]
            _compress_sha256_block(h_tmp, blk96, 0, _SHA256_K, w_buf)
            u_words: list[int] = [h_tmp[wi] for wi in range(8)]
            t_words: list[int] = [u_words[wi] for wi in range(8)]
            it_f: int = 1
            while it_f < iterations:
                for wi in range(8):
                    wd = u_words[wi]
                    blk96[wi * 4] = (wd >> 24) & 255
                    blk96[wi * 4 + 1] = (wd >> 16) & 255
                    blk96[wi * 4 + 2] = (wd >> 8) & 255
                    blk96[wi * 4 + 3] = wd & 255
                for ih in range(8):
                    h_tmp[ih] = ipad_h[ih]
                _compress_sha256_block(h_tmp, blk96, 0, _SHA256_K, w_buf)
                for wi in range(8):
                    wd = h_tmp[wi]
                    blk96[wi * 4] = (wd >> 24) & 255
                    blk96[wi * 4 + 1] = (wd >> 16) & 255
                    blk96[wi * 4 + 2] = (wd >> 8) & 255
                    blk96[wi * 4 + 3] = wd & 255
                for ih in range(8):
                    h_tmp[ih] = opad_h[ih]
                _compress_sha256_block(h_tmp, blk96, 0, _SHA256_K, w_buf)
                for wi in range(8):
                    uw: int = h_tmp[wi]
                    u_words[wi] = uw
                    t_words[wi] = t_words[wi] ^ uw
                it_f += 1
            for wi in range(8):
                tw: int = t_words[wi]
                for sh_o in (24, 16, 8, 0):
                    if len(out_fast) < dklen:
                        out_fast.append((tw >> sh_o) & 255)
            b_idx += 1
        return bytes_from_list(out_fast)
    hlen: int = 32 if algo == "sha256" else 20
    out: list[int] = []
    block_idx: int = 1
    while len(out) < dklen:
        sb: list[int] = []
        si: int = 0
        while si < len(salt):
            sb.append(salt[si])
            si += 1
        sb.append((block_idx >> 24) & 255)
        sb.append((block_idx >> 16) & 255)
        sb.append((block_idx >> 8) & 255)
        sb.append(block_idx & 255)
        sb_bytes: bytes = bytes_from_list(sb)
        u: bytes = (
            _hmac_sha256_bytes(password, sb_bytes)
            if algo == "sha256"
            else _hmac_sha1_bytes(password, sb_bytes)
        )
        t_acc: list[int] = [u[j] for j in range(hlen)]
        it: int = 1
        while it < iterations:
            u = (
                _hmac_sha256_bytes(password, u)
                if algo == "sha256"
                else _hmac_sha1_bytes(password, u)
            )
            j: int = 0
            while j < hlen:
                t_acc[j] = t_acc[j] ^ u[j]
                j += 1
            it += 1
        j = 0
        while j < hlen and len(out) < dklen:
            out.append(t_acc[j])
            j += 1
        block_idx += 1
    return bytes_from_list(out)
