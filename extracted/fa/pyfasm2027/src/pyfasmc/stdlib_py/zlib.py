"""Pure-FASM compiled `zlib` stdlib module (CRC-32, Adler-32, RFC 1950/1951/1952)."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list

MAX_WBITS: int = 15
DEFLATED: int = 8


class error(Exception):
    """Exception marker for `zlib.error`."""

    msg: str

    def __init__(self, msg: str = "zlib error") -> None:
        self.msg = msg

_CL_ORDER: list[int] = [
    16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15,
]
_LEN_BASE: list[int] = [
    3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31,
    35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258,
]
_LEN_EXT: list[int] = [
    0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2,
    3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0,
]
_DIST_BASE: list[int] = [
    1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193,
    257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577,
]
_DIST_EXT: list[int] = [
    0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6,
    7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13,
]


def crc32(data: bytes, value: int = 0) -> int:
    crc: int = (value ^ 0xFFFFFFFF) & 0xFFFFFFFF
    n: int = len(data)
    i: int = 0
    while i < n:
        crc = crc ^ data[i]
        b: int = 0
        while b < 8:
            crc = ((crc >> 1) ^ 0xEDB88320) if (crc & 1) != 0 else (crc >> 1)
            b += 1
        i += 1
    return (crc ^ 0xFFFFFFFF) & 0xFFFFFFFF


def adler32(data: bytes, value: int = 1) -> int:
    s1: int = value & 0xFFFF
    s2: int = (value >> 16) & 0xFFFF
    n: int = len(data)
    i: int = 0
    while i < n:
        s1 = s1 + data[i]
        if s1 >= 65521:
            s1 -= 65521
        s2 = s2 + s1
        if s2 >= 65521:
            s2 -= 65521
        i += 1
    return ((s2 << 16) | s1) & 0xFFFFFFFF


class _BitReader:
    data: bytes
    pos: int
    end: int
    buf: int
    cnt: int

    def __init__(self, data: bytes, start: int, end: int) -> None:
        self.data = data
        self.pos = start
        self.end = end
        self.buf = 0
        self.cnt = 0

    def read_bits(self, n: int) -> int:
        while self.cnt < n:
            if self.pos >= self.end:
                raise error("zlib: truncated deflate stream")
            self.buf = self.buf | (self.data[self.pos] << self.cnt)
            self.pos += 1
            self.cnt += 8
        mask: int = (1 << n) - 1
        val: int = self.buf & mask
        self.buf = self.buf >> n
        self.cnt -= n
        return val

    def align_byte(self) -> None:
        whole: int = self.cnt >> 3
        self.pos -= whole
        self.buf = 0
        self.cnt = 0

    def read_byte_raw(self) -> int:
        if self.pos >= self.end:
            raise error("zlib: truncated stored block")
        b: int = self.data[self.pos]
        self.pos += 1
        return b


def _build_huff(lengths: list[int], start: int, num_syms: int) -> tuple[list[int], list[int]]:
    counts: list[int] = [0 for _ in range(16)]
    i: int = 0
    while i < num_syms:
        ln: int = lengths[start + i]
        if ln < 0 or ln > 15:
            raise error("zlib: invalid Huffman code length")
        counts[ln] = counts[ln] + 1
        i += 1
    left: int = 1
    bl: int = 1
    while bl <= 15:
        left = left * 2 - counts[bl]
        if left < 0:
            raise error("zlib: oversubscribed Huffman tree")
        bl += 1
    offs: list[int] = [0 for _ in range(16)]
    bl = 1
    while bl < 15:
        offs[bl + 1] = offs[bl] + counts[bl]
        bl += 1
    syms: list[int] = [0 for _ in range(num_syms)]
    i = 0
    while i < num_syms:
        ln = lengths[start + i]
        if ln != 0:
            pos: int = offs[ln]
            syms[pos] = i
            offs[ln] = pos + 1
        i += 1
    return (counts, syms)


def _decode_sym(br: _BitReader, counts: list[int], syms: list[int]) -> int:
    code: int = 0
    first: int = 0
    index: int = 0
    bl: int = 1
    while bl <= 15:
        code = code | br.read_bits(1)
        c: int = counts[bl]
        if code - c < first:
            return syms[index + (code - first)]
        index += c
        first += c
        first = first << 1
        code = code << 1
        bl += 1
    raise error("zlib: invalid Huffman code")


def _inflate_raw(data: bytes, start: int, end: int) -> bytes:
    br: _BitReader = _BitReader(data, start, end)
    out: list[int] = []
    bfinal: int = 0
    while bfinal == 0:
        bfinal = br.read_bits(1)
        btype: int = br.read_bits(2)
        if btype == 0:
            br.align_byte()
            lo: int = br.read_byte_raw()
            hi: int = br.read_byte_raw()
            nlo: int = br.read_byte_raw()
            nhi: int = br.read_byte_raw()
            blk_len: int = lo | (hi << 8)
            nlen: int = nlo | (nhi << 8)
            if ((blk_len ^ 0xFFFF) & 0xFFFF) != nlen:
                raise error("zlib: stored block length mismatch")
            k: int = 0
            while k < blk_len:
                out.append(br.read_byte_raw())
                k += 1
            continue
        lit_counts: list[int] = []
        lit_syms: list[int] = []
        dist_counts: list[int] = []
        dist_syms: list[int] = []
        if btype == 1:
            flens: list[int] = []
            fi: int = 0
            while fi < 144:
                flens.append(8)
                fi += 1
            while fi < 256:
                flens.append(9)
                fi += 1
            while fi < 280:
                flens.append(7)
                fi += 1
            while fi < 288:
                flens.append(8)
                fi += 1
            lit_pair: tuple[list[int], list[int]] = _build_huff(flens, 0, 288)
            lit_counts = lit_pair[0]
            lit_syms = lit_pair[1]
            dlens: list[int] = [5 for _ in range(32)]
            dist_pair: tuple[list[int], list[int]] = _build_huff(dlens, 0, 32)
            dist_counts = dist_pair[0]
            dist_syms = dist_pair[1]
        elif btype == 2:
            hlit: int = br.read_bits(5) + 257
            hdist: int = br.read_bits(5) + 1
            hclen: int = br.read_bits(4) + 4
            if hlit > 286 or hdist > 30:
                raise error("zlib: invalid dynamic Huffman header")
            cl_lens: list[int] = [0 for _ in range(19)]
            ci: int = 0
            while ci < hclen:
                cl_lens[_CL_ORDER[ci]] = br.read_bits(3)
                ci += 1
            cl_pair: tuple[list[int], list[int]] = _build_huff(cl_lens, 0, 19)
            cl_counts: list[int] = cl_pair[0]
            cl_syms: list[int] = cl_pair[1]
            total_l: int = hlit + hdist
            all_lens: list[int] = [0 for _ in range(total_l)]
            li: int = 0
            while li < total_l:
                csym: int = _decode_sym(br, cl_counts, cl_syms)
                if csym < 16:
                    all_lens[li] = csym
                    li += 1
                elif csym == 16:
                    if li == 0:
                        raise error("zlib: repeat with no previous length")
                    rep_val: int = all_lens[li - 1]
                    rep_cnt: int = br.read_bits(2) + 3
                    if li + rep_cnt > total_l:
                        raise error("zlib: code length overflow")
                    ri: int = 0
                    while ri < rep_cnt:
                        all_lens[li] = rep_val
                        li += 1
                        ri += 1
                elif csym == 17:
                    rep_cnt = br.read_bits(3) + 3
                    if li + rep_cnt > total_l:
                        raise error("zlib: code length overflow")
                    ri = 0
                    while ri < rep_cnt:
                        all_lens[li] = 0
                        li += 1
                        ri += 1
                else:
                    rep_cnt = br.read_bits(7) + 11
                    if li + rep_cnt > total_l:
                        raise error("zlib: code length overflow")
                    ri = 0
                    while ri < rep_cnt:
                        all_lens[li] = 0
                        li += 1
                        ri += 1
            lit_pair = _build_huff(all_lens, 0, hlit)
            lit_counts = lit_pair[0]
            lit_syms = lit_pair[1]
            dist_pair = _build_huff(all_lens, hlit, hdist)
            dist_counts = dist_pair[0]
            dist_syms = dist_pair[1]
        else:
            raise error("zlib: reserved deflate block type")

        while True:
            sym: int = _decode_sym(br, lit_counts, lit_syms)
            if sym < 256:
                out.append(sym)
            elif sym == 256:
                break
            else:
                lidx: int = sym - 257
                if lidx < 0 or lidx >= 29:
                    raise error("zlib: invalid length symbol")
                mlen: int = _LEN_BASE[lidx]
                lext: int = _LEN_EXT[lidx]
                if lext > 0:
                    mlen += br.read_bits(lext)
                dsym: int = _decode_sym(br, dist_counts, dist_syms)
                if dsym < 0 or dsym >= 30:
                    raise error("zlib: invalid distance symbol")
                dist: int = _DIST_BASE[dsym]
                dext: int = _DIST_EXT[dsym]
                if dext > 0:
                    dist += br.read_bits(dext)
                if dist <= 0 or dist > len(out):
                    raise error("zlib: invalid distance")
                ci = 0
                while ci < mlen:
                    out.append(out[len(out) - dist])
                    ci += 1
    return bytes_from_list(out)


def decompress(data: bytes, wbits: int = 15) -> bytes:
    n: int = len(data)
    if wbits < 0:
        return _inflate_raw(data, 0, n)
    if wbits >= 16:
        if n < 18 or data[0] != 0x1F or data[1] != 0x8B or data[2] != 8:
            raise error("zlib: invalid gzip header")
        flg: int = data[3]
        pos: int = 10
        if (flg & 0x04) != 0:
            if pos + 2 > n:
                raise error("zlib: truncated gzip extra")
            xlen: int = data[pos] | (data[pos + 1] << 8)
            pos += 2 + xlen
        if (flg & 0x08) != 0:
            while pos < n and data[pos] != 0:
                pos += 1
            pos += 1
        if (flg & 0x10) != 0:
            while pos < n and data[pos] != 0:
                pos += 1
            pos += 1
        if (flg & 0x02) != 0:
            pos += 2
        if pos + 8 > n:
            raise error("zlib: truncated gzip stream")
        raw_gz: bytes = _inflate_raw(data, pos, n - 8)
        exp_crc: int = (
            data[n - 8]
            | (data[n - 7] << 8)
            | (data[n - 6] << 16)
            | (data[n - 5] << 24)
        )
        exp_sz: int = (
            data[n - 4]
            | (data[n - 3] << 8)
            | (data[n - 2] << 16)
            | (data[n - 1] << 24)
        )
        if crc32(raw_gz) != exp_crc or (len(raw_gz) & 0xFFFFFFFF) != exp_sz:
            raise error("zlib: gzip checksum mismatch")
        return raw_gz
    if n < 6:
        raise error("zlib: truncated zlib stream")
    cmf: int = data[0]
    flg_z: int = data[1]
    if (cmf & 0x0F) != 8 or ((cmf * 256 + flg_z) % 31) != 0:
        raise error("zlib: invalid zlib header")
    hdr_len: int = 2
    if (flg_z & 0x20) != 0:
        hdr_len = 6
    if hdr_len + 4 > n:
        raise error("zlib: truncated zlib stream")
    raw_z: bytes = _inflate_raw(data, hdr_len, n - 4)
    exp_adler: int = (
        (data[n - 4] << 24)
        | (data[n - 3] << 16)
        | (data[n - 2] << 8)
        | data[n - 1]
    )
    if adler32(raw_z) != exp_adler:
        raise error("zlib: Adler-32 checksum mismatch")
    return raw_z


def _rev_bits(val: int, width: int) -> int:
    out: int = 0
    v: int = val
    i: int = 0
    while i < width:
        out = (out << 1) | (v & 1)
        v = v >> 1
        i += 1
    return out


def _make_fix_lit_codes() -> list[int]:
    tbl: list[int] = [0 for _ in range(288)]
    s: int = 0
    while s <= 143:
        tbl[s] = _rev_bits(0x30 + s, 8)
        s += 1
    while s <= 255:
        tbl[s] = _rev_bits(0x190 + (s - 144), 9)
        s += 1
    while s <= 279:
        tbl[s] = _rev_bits(s - 256, 7)
        s += 1
    while s <= 287:
        tbl[s] = _rev_bits(0xC0 + (s - 280), 8)
        s += 1
    return tbl


def _make_fix_lit_lens() -> list[int]:
    tbl: list[int] = [8 for _ in range(288)]
    s: int = 144
    while s <= 255:
        tbl[s] = 9
        s += 1
    s = 256
    while s <= 279:
        tbl[s] = 7
        s += 1
    return tbl


def _make_fix_dist_codes() -> list[int]:
    return [_rev_bits(i, 5) for i in range(30)]


_FIX_LIT_CODE: list[int] = _make_fix_lit_codes()
_FIX_LIT_LEN: list[int] = _make_fix_lit_lens()
_FIX_DIST_CODE: list[int] = _make_fix_dist_codes()


class _BitWriter:
    buf: list[int]
    bit_buf: int
    bit_cnt: int

    def __init__(self) -> None:
        self.buf = []
        self.bit_buf = 0
        self.bit_cnt = 0

    def write_bits(self, val: int, nbits: int) -> None:
        self.bit_buf = self.bit_buf | (val << self.bit_cnt)
        self.bit_cnt += nbits
        while self.bit_cnt >= 8:
            self.buf.append(self.bit_buf & 0xFF)
            self.bit_buf = self.bit_buf >> 8
            self.bit_cnt -= 8

    def flush(self) -> None:
        if self.bit_cnt > 0:
            self.buf.append(self.bit_buf & 0xFF)
            self.bit_buf = 0
            self.bit_cnt = 0


def _len_code_index(mlen: int) -> int:
    if mlen == 258:
        return 28
    lo: int = 0
    hi: int = 27
    while lo < hi:
        mid: int = (lo + hi + 1) >> 1
        if _LEN_BASE[mid] <= mlen:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _dist_code_index(dist: int) -> int:
    lo: int = 0
    hi: int = 29
    while lo < hi:
        mid: int = (lo + hi + 1) >> 1
        if _DIST_BASE[mid] <= dist:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _max_chain_for_level(level: int) -> int:
    if level <= 1:
        return 2
    if level == 2:
        return 4
    if level == 3:
        return 8
    if level == 4:
        return 12
    if level == 5:
        return 16
    if level == 6:
        return 24
    if level == 7:
        return 48
    if level == 8:
        return 96
    return 192


def _deflate_fixed_block(
    data: bytes, start: int, end: int, is_last: int, max_chain: int
) -> _BitWriter:
    """Emit one RFC 1951 Fixed-Huffman block using a 32 KB 3-byte hash-chain LZ77."""
    n: int = end - start
    bw: _BitWriter = _BitWriter()
    bw.write_bits(is_last | 2, 3)  # BFINAL | (BTYPE=01 << 1)
    head: list[int] = [-1 for _ in range(32768)]
    prev: list[int] = [-1 for _ in range(n)]
    pos: int = 0
    while pos < n:
        best_len: int = 0
        best_dist: int = 0
        if pos + 3 <= n:
            b0: int = data[start + pos]
            b1: int = data[start + pos + 1]
            b2: int = data[start + pos + 2]
            h: int = ((b0 << 10) ^ (b1 << 5) ^ b2) & 32767
            cand: int = head[h]
            prev[pos] = cand
            head[h] = pos
            max_l: int = n - pos
            if max_l > 258:
                max_l = 258
            steps: int = 0
            while cand >= 0 and steps < max_chain:
                dist: int = pos - cand
                if dist > 32768:
                    break
                if (
                    data[start + cand] == b0
                    and data[start + cand + 1] == b1
                    and data[start + cand + 2] == b2
                    and (
                        best_len < 3
                        or data[start + cand + best_len] == data[start + pos + best_len]
                    )
                ):
                    ml: int = 3
                    while ml < max_l and data[start + cand + ml] == data[start + pos + ml]:
                        ml += 1
                    if ml > best_len:
                        best_len = ml
                        best_dist = dist
                        if best_len >= max_l:
                            break
                cand = prev[cand]
                steps += 1
        if best_len >= 3:
            li: int = _len_code_index(best_len)
            lsym: int = 257 + li
            bw.write_bits(_FIX_LIT_CODE[lsym], _FIX_LIT_LEN[lsym])
            lext: int = _LEN_EXT[li]
            if lext > 0:
                bw.write_bits(best_len - _LEN_BASE[li], lext)
            di: int = _dist_code_index(best_dist)
            bw.write_bits(_FIX_DIST_CODE[di], 5)
            dext: int = _DIST_EXT[di]
            if dext > 0:
                bw.write_bits(best_dist - _DIST_BASE[di], dext)
            step_i: int = 1
            while step_i < best_len:
                p_ins: int = pos + step_i
                if p_ins + 3 <= n:
                    h_ins: int = (
                        (data[start + p_ins] << 10)
                        ^ (data[start + p_ins + 1] << 5)
                        ^ data[start + p_ins + 2]
                    ) & 32767
                    prev[p_ins] = head[h_ins]
                    head[h_ins] = p_ins
                step_i += 1
            pos += best_len
        else:
            lit: int = data[start + pos]
            bw.write_bits(_FIX_LIT_CODE[lit], _FIX_LIT_LEN[lit])
            pos += 1
    bw.write_bits(_FIX_LIT_CODE[256], _FIX_LIT_LEN[256])
    return bw


def _append_stored_chunk(out: list[int], data: bytes, start: int, chunk: int, is_last: int) -> None:
    nlen: int = (chunk ^ 0xFFFF) & 0xFFFF
    out.append(is_last)
    out.append(chunk & 0xFF)
    out.append((chunk >> 8) & 0xFF)
    out.append(nlen & 0xFF)
    out.append((nlen >> 8) & 0xFF)
    i: int = 0
    while i < chunk:
        out.append(data[start + i])
        i += 1


def _append_stored_blocks(out: list[int], data: bytes) -> None:
    n: int = len(data)
    pos: int = 0
    if n == 0:
        out.append(1)
        out.append(0)
        out.append(0)
        out.append(0xFF)
        out.append(0xFF)
        return
    while pos < n:
        chunk: int = n - pos
        if chunk > 65535:
            chunk = 65535
        is_last: int = 1 if pos + chunk >= n else 0
        _append_stored_chunk(out, data, pos, chunk, is_last)
        pos += chunk


def _append_deflate_blocks(out: list[int], data: bytes, level: int) -> None:
    n: int = len(data)
    eff_lvl: int = 6 if level < 0 else level
    if eff_lvl == 0 or n == 0:
        _append_stored_blocks(out, data)
        return
    max_chain: int = _max_chain_for_level(eff_lvl)
    master: _BitWriter = _BitWriter()
    pos: int = 0
    while pos < n:
        chunk: int = n - pos
        if chunk > 65535:
            chunk = 65535
        is_last: int = 1 if pos + chunk >= n else 0
        blk: _BitWriter = _deflate_fixed_block(data, pos, pos + chunk, is_last, max_chain)
        comp_bits: int = len(blk.buf) * 8 + blk.bit_cnt
        pad_bits: int = (8 - ((master.bit_cnt + 3) & 7)) & 7
        stored_bits: int = 3 + pad_bits + (4 + chunk) * 8
        if comp_bits < stored_bits:
            bi: int = 0
            bn: int = len(blk.buf)
            if master.bit_cnt == 0:
                while bi < bn:
                    master.buf.append(blk.buf[bi])
                    bi += 1
            else:
                while bi < bn:
                    master.write_bits(blk.buf[bi], 8)
                    bi += 1
            if blk.bit_cnt > 0:
                master.write_bits(blk.bit_buf, blk.bit_cnt)
        else:
            master.write_bits(is_last, 1)
            master.write_bits(0, 2)
            master.flush()
            nlen: int = (chunk ^ 0xFFFF) & 0xFFFF
            master.buf.append(chunk & 0xFF)
            master.buf.append((chunk >> 8) & 0xFF)
            master.buf.append(nlen & 0xFF)
            master.buf.append((nlen >> 8) & 0xFF)
            si: int = 0
            while si < chunk:
                master.buf.append(data[pos + si])
                si += 1
        pos += chunk
    master.flush()
    oi: int = 0
    on: int = len(master.buf)
    while oi < on:
        out.append(master.buf[oi])
        oi += 1


def compress(data: bytes, level: int = 6) -> bytes:
    """Emit a valid RFC 1950 zlib stream using LZ77 + Fixed Huffman DEFLATE (stored fallback)."""
    eff_lvl: int = 6 if level < 0 else level
    flg: int = 0x01 if eff_lvl <= 1 else (0x9C if eff_lvl <= 6 else 0xDA)
    out: list[int] = [0x78, flg]
    _append_deflate_blocks(out, data, eff_lvl)
    chk: int = adler32(data)
    out.append((chk >> 24) & 0xFF)
    out.append((chk >> 16) & 0xFF)
    out.append((chk >> 8) & 0xFF)
    out.append(chk & 0xFF)
    return bytes_from_list(out)


def compress_raw(data: bytes, level: int = 6) -> bytes:
    """Emit a raw RFC 1951 DEFLATE stream using LZ77 + Fixed Huffman (stored fallback)."""
    out: list[int] = []
    _append_deflate_blocks(out, data, level)
    return bytes_from_list(out)


class _CompressObj:
    """Streaming RFC 1950/1951/1952 compressor object using LZ77 + Fixed Huffman DEFLATE."""

    _level: int
    _wbits: int
    _buf: list[int]

    def __init__(self, level: int = 6, method: int = 8, wbits: int = 15) -> None:
        self._level = level
        _mt: int = method
        self._wbits = wbits
        self._buf = []

    def compress(self, data: bytes) -> bytes:
        i: int = 0
        n: int = len(data)
        while i < n:
            self._buf.append(data[i])
            i += 1
        return b""

    def flush(self) -> bytes:
        raw: bytes = bytes_from_list(self._buf)
        self._buf = []
        if self._wbits < 0:
            return compress_raw(raw, self._level)
        if self._wbits >= 16:
            out: list[int] = [0x1F, 0x8B, 0x08, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xFF]
            _append_deflate_blocks(out, raw, self._level)
            crc: int = crc32(raw)
            out.append(crc & 0xFF)
            out.append((crc >> 8) & 0xFF)
            out.append((crc >> 16) & 0xFF)
            out.append((crc >> 24) & 0xFF)
            sz: int = len(raw) & 0xFFFFFFFF
            out.append(sz & 0xFF)
            out.append((sz >> 8) & 0xFF)
            out.append((sz >> 16) & 0xFF)
            out.append((sz >> 24) & 0xFF)
            return bytes_from_list(out)
        return compress(raw, self._level)


def compressobj(level: int = 6, method: int = 8, wbits: int = 15) -> _CompressObj:
    """Create a streaming compressor matching `zlib.compressobj`."""
    return _CompressObj(level, method, wbits)
