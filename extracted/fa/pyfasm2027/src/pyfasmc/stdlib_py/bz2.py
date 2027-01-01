"""Pure-FASM compiled `bz2` stdlib module (RFC-compatible bzip2, zero DLLs).

Implements full MSB-first bzip2 framing, non-reflected IEEE CRC-32 (`0x04C11DB7`),
RLE1, O(n log n) prefix-doubling forward BWT, inverse BWT, MTF, bijective base-2
RUNA/RUNB zero-run coding, and length-limited canonical Huffman coding (<= 20 bits).
"""

from __future__ import annotations

from pathlib import Path

from _pyfasmc_native import bytes_from_list

_BLOCK_MAGIC_HI: int = 0x314159
_BLOCK_MAGIC_LO: int = 0x265359
_EOS_MAGIC_HI: int = 0x177245
_EOS_MAGIC_LO: int = 0x385090
_MAX_CODE_LEN: int = 20
_BLOCK_CAP: int = 100000 - 19


def _make_crc32_table() -> list[int]:
    tbl: list[int] = [0] * 256
    i: int = 0
    while i < 256:
        c: int = (i << 24) & 0xFFFFFFFF
        k: int = 0
        while k < 8:
            c = (((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF) if (c & 0x80000000) != 0 else (
                (c << 1) & 0xFFFFFFFF
            )
            k += 1
        tbl[i] = c
        i += 1
    return tbl


_CRC_TABLE: list[int] = _make_crc32_table()


def _crc_update(crc: int, b: int) -> int:
    idx: int = ((crc >> 24) ^ b) & 0xFF
    return (((crc << 8) & 0xFFFFFFFF) ^ _CRC_TABLE[idx]) & 0xFFFFFFFF


def _combine_crc(combined: int, block_crc: int) -> int:
    rot: int = (((combined << 1) & 0xFFFFFFFF) | ((combined >> 31) & 1)) & 0xFFFFFFFF
    return (rot ^ (block_crc & 0xFFFFFFFF)) & 0xFFFFFFFF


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
        if n == 0:
            return 0
        while self.cnt < n:
            if self.pos >= self.end:
                raise OSError("Invalid data stream")
            self.buf = (self.buf << 8) | self.data[self.pos]
            self.pos += 1
            self.cnt += 8
        shift: int = self.cnt - n
        mask: int = (1 << n) - 1
        val: int = (self.buf >> shift) & mask
        self.cnt = shift
        if shift == 0:
            self.buf = 0
        else:
            self.buf = self.buf & ((1 << shift) - 1)
        return val

    def read_bit(self) -> int:
        if self.cnt == 0:
            if self.pos >= self.end:
                raise OSError("Invalid data stream")
            self.buf = self.data[self.pos]
            self.pos += 1
            self.cnt = 8
        shift: int = self.cnt - 1
        val: int = (self.buf >> shift) & 1
        self.cnt = shift
        if shift == 0:
            self.buf = 0
        else:
            self.buf = self.buf & ((1 << shift) - 1)
        return val

    def align_byte(self) -> None:
        self.buf = 0
        self.cnt = 0


class _BitWriter:
    out: list[int]
    buf: int
    cnt: int

    def __init__(self) -> None:
        self.out = []
        self.buf = 0
        self.cnt = 0

    def write_bits(self, val: int, n: int) -> None:
        if n <= 0:
            return
        mask: int = (1 << n) - 1
        self.buf = (self.buf << n) | (val & mask)
        self.cnt += n
        while self.cnt >= 8:
            shift: int = self.cnt - 8
            self.out.append((self.buf >> shift) & 0xFF)
            self.cnt = shift
            if shift == 0:
                self.buf = 0
            else:
                self.buf = self.buf & ((1 << shift) - 1)

    def finish(self) -> bytes:
        if self.cnt > 0:
            self.out.append((self.buf << (8 - self.cnt)) & 0xFF)
            self.buf = 0
            self.cnt = 0
        return bytes_from_list(self.out)


def _bwt_encode(rle: list[int]) -> tuple[list[int], int]:
    n: int = len(rle)
    if n == 1:
        return ([rle[0]], 0)

    # Initial counting sort on byte values 0..255.
    cnt0: list[int] = [0] * 256
    i: int = 0
    while i < n:
        cnt0[rle[i]] += 1
        i += 1
    total: int = 0
    b: int = 0
    while b < 256:
        c0: int = cnt0[b]
        cnt0[b] = total
        total += c0
        b += 1
    sa: list[int] = [0] * n
    i = 0
    while i < n:
        v: int = rle[i]
        pos: int = cnt0[v]
        sa[pos] = i
        cnt0[v] = pos + 1
        i += 1

    rank: list[int] = [0] * n
    rank[sa[0]] = 0
    classes: int = 1
    i = 1
    while i < n:
        if rle[sa[i]] != rle[sa[i - 1]]:
            classes += 1
        rank[sa[i]] = classes - 1
        i += 1

    sa2: list[int] = [0] * n
    new_rank: list[int] = [0] * n
    k: int = 1
    while k < n and classes < n:
        i = 0
        while i < n:
            p: int = sa[i] - k
            if p < 0:
                p += n
            sa2[i] = p
            i += 1

        cnt: list[int] = [0] * classes
        i = 0
        while i < n:
            cnt[rank[sa2[i]]] += 1
            i += 1
        sum_c: int = 0
        ci: int = 0
        while ci < classes:
            tmp_c: int = cnt[ci]
            sum_c += tmp_c
            cnt[ci] = sum_c
            ci += 1
        i = n - 1
        while i >= 0:
            idx: int = sa2[i]
            rk: int = rank[idx]
            dst: int = cnt[rk] - 1
            cnt[rk] = dst
            sa[dst] = idx
            i -= 1

        new_rank[sa[0]] = 0
        new_classes: int = 1
        i = 1
        while i < n:
            cur: int = sa[i]
            prev: int = sa[i - 1]
            cur2: int = cur + k
            if cur2 >= n:
                cur2 -= n
            prev2: int = prev + k
            if prev2 >= n:
                prev2 -= n
            if rank[cur] != rank[prev] or rank[cur2] != rank[prev2]:
                new_classes += 1
            new_rank[cur] = new_classes - 1
            i += 1

        rank = new_rank
        new_rank = [0] * n
        classes = new_classes
        k = k << 1

    last_col: list[int] = [0] * n
    orig_ptr: int = 0
    i = 0
    while i < n:
        s_pos: int = sa[i]
        if s_pos == 0:
            orig_ptr = i
            last_col[i] = rle[n - 1]
        else:
            last_col[i] = rle[s_pos - 1]
        i += 1
    return (last_col, orig_ptr)


def _flush_zpend(syms: list[int], zpend: int) -> None:
    z: int = zpend
    while z > 0:
        z -= 1
        if (z & 1) == 0:
            syms.append(0)
        else:
            syms.append(1)
        z = z >> 1


def _build_huff_lengths(freqs: list[int], alpha_size: int) -> list[int]:
    base_w: list[int] = [1] * alpha_size
    s: int = 0
    while s < alpha_size:
        if freqs[s] > 0:
            base_w[s] = freqs[s]
        s += 1

    max_nodes: int = alpha_size * 2
    attempt: int = 0
    while attempt < 64:
        attempt += 1
        weight: list[int] = [0] * max_nodes
        alive: list[bool] = [False] * max_nodes
        parent: list[int] = [-1] * max_nodes
        i: int = 0
        while i < alpha_size:
            weight[i] = base_w[i]
            alive[i] = True
            i += 1

        node_cnt: int = alpha_size
        remaining: int = alpha_size
        while remaining > 1:
            m1: int = -1
            m2: int = -1
            w1: int = 0
            w2: int = 0
            j: int = 0
            while j < node_cnt:
                if alive[j]:
                    wj: int = weight[j]
                    if m1 < 0 or wj < w1:
                        m2 = m1
                        w2 = w1
                        m1 = j
                        w1 = wj
                    elif m2 < 0 or wj < w2:
                        m2 = j
                        w2 = wj
                j += 1
            alive[m1] = False
            alive[m2] = False
            parent[m1] = node_cnt
            parent[m2] = node_cnt
            weight[node_cnt] = w1 + w2
            alive[node_cnt] = True
            node_cnt += 1
            remaining -= 1

        lens: list[int] = [0] * alpha_size
        max_len: int = 0
        i = 0
        while i < alpha_size:
            depth: int = 0
            cur: int = i
            while parent[cur] >= 0:
                depth += 1
                cur = parent[cur]
            if depth == 0:
                depth = 1
            lens[i] = depth
            if depth > max_len:
                max_len = depth
            i += 1

        if max_len <= _MAX_CODE_LEN:
            return lens

        i = 0
        while i < alpha_size:
            base_w[i] = (base_w[i] >> 1) + 1
            i += 1
    return [1] * alpha_size


def _canonical_codes(lens: list[int], alpha_size: int) -> list[int]:
    codes: list[int] = [0] * alpha_size
    code: int = 0
    ln: int = 1
    while ln <= _MAX_CODE_LEN:
        s: int = 0
        while s < alpha_size:
            if lens[s] == ln:
                codes[s] = code
                code += 1
            s += 1
        code = code << 1
        ln += 1
    return codes


def _encode_block(bw: _BitWriter, rle: list[int], blk_crc: int) -> None:
    bw.write_bits(_BLOCK_MAGIC_HI, 24)
    bw.write_bits(_BLOCK_MAGIC_LO, 24)
    bw.write_bits(blk_crc & 0xFFFFFFFF, 32)
    bw.write_bits(0, 1)  # not randomised

    last_col, orig_ptr = _bwt_encode(rle)
    bw.write_bits(orig_ptr, 24)

    in_use: list[bool] = [False] * 256
    i: int = 0
    n_l: int = len(last_col)
    while i < n_l:
        in_use[last_col[i]] = True
        i += 1

    seq_to_unseq: list[int] = []
    in_use16: int = 0
    row_masks: list[int] = []
    r: int = 0
    while r < 16:
        rmask: int = 0
        c: int = 0
        while c < 16:
            byte_v: int = r * 16 + c
            if in_use[byte_v]:
                rmask = rmask | (1 << (15 - c))
                seq_to_unseq.append(byte_v)
            c += 1
        if rmask != 0:
            in_use16 = in_use16 | (1 << (15 - r))
            row_masks.append(rmask)
        r += 1

    bw.write_bits(in_use16, 16)
    mi: int = 0
    while mi < len(row_masks):
        bw.write_bits(row_masks[mi], 16)
        mi += 1

    n_in_use: int = len(seq_to_unseq)
    alpha_size: int = n_in_use + 2
    eob: int = n_in_use + 1

    mtf: list[int] = list(seq_to_unseq)
    syms: list[int] = []
    zpend: int = 0
    i = 0
    while i < n_l:
        bv: int = last_col[i]
        idx: int = 0
        while mtf[idx] != bv:
            idx += 1
        if idx == 0:
            zpend += 1
        else:
            if zpend > 0:
                _flush_zpend(syms, zpend)
                zpend = 0
            sh: int = idx
            while sh > 0:
                mtf[sh] = mtf[sh - 1]
                sh -= 1
            mtf[0] = bv
            syms.append(idx + 1)
        i += 1
    if zpend > 0:
        _flush_zpend(syms, zpend)
    syms.append(eob)

    freqs: list[int] = [0] * alpha_size
    n_syms: int = len(syms)
    i = 0
    while i < n_syms:
        freqs[syms[i]] += 1
        i += 1

    lens: list[int] = _build_huff_lengths(freqs, alpha_size)
    codes: list[int] = _canonical_codes(lens, alpha_size)

    # libbzip2 requires 2 <= n_groups <= 6. Emit 2 identical tables with selector 0.
    n_selectors: int = (n_syms + 49) // 50
    bw.write_bits(2, 3)
    bw.write_bits(n_selectors, 15)
    si: int = 0
    while si < n_selectors:
        bw.write_bits(0, 1)  # MTF selector 0
        si += 1

    gt: int = 0
    while gt < 2:
        curr_len: int = lens[0]
        bw.write_bits(curr_len, 5)
        sym_i: int = 0
        while sym_i < alpha_size:
            target: int = lens[sym_i]
            while curr_len < target:
                bw.write_bits(2, 2)  # '10' -> +1
                curr_len += 1
            while curr_len > target:
                bw.write_bits(3, 2)  # '11' -> -1
                curr_len -= 1
            bw.write_bits(0, 1)  # '0' -> emit length
            sym_i += 1
        gt += 1

    i = 0
    while i < n_syms:
        sv: int = syms[i]
        bw.write_bits(codes[sv], lens[sv])
        i += 1


def _rle1_flush_run(rle: list[int], run_byte: int, run_len: int) -> None:
    if run_len <= 0:
        return
    if run_len >= 4:
        rle.append(run_byte)
        rle.append(run_byte)
        rle.append(run_byte)
        rle.append(run_byte)
        rle.append(run_len - 4)
    else:
        k: int = 0
        while k < run_len:
            rle.append(run_byte)
            k += 1


def compress(data: bytes, compresslevel: int = 9) -> bytes:
    """Compress `data` into a standard RFC-compatible bzip2 stream."""
    if compresslevel < 1 or compresslevel > 9:
        raise ValueError("compresslevel must be between 1 and 9")

    bw: _BitWriter = _BitWriter()
    bw.write_bits(0x42, 8)  # 'B'
    bw.write_bits(0x5A, 8)  # 'Z'
    bw.write_bits(0x68, 8)  # 'h'
    bw.write_bits(0x30 + compresslevel, 8)

    n: int = len(data)
    combined_crc: int = 0
    if n > 0:
        rle: list[int] = []
        run_byte: int = -1
        run_len: int = 0
        blk_crc: int = 0xFFFFFFFF
        i: int = 0
        while i < n:
            b: int = data[i]
            if b == run_byte:
                blk_crc = _crc_update(blk_crc, b)
                run_len += 1
                if run_len == 255:
                    rle.append(run_byte)
                    rle.append(run_byte)
                    rle.append(run_byte)
                    rle.append(run_byte)
                    rle.append(251)
                    run_byte = -1
                    run_len = 0
                    if len(rle) >= _BLOCK_CAP:
                        final_crc: int = (blk_crc ^ 0xFFFFFFFF) & 0xFFFFFFFF
                        _encode_block(bw, rle, final_crc)
                        combined_crc = _combine_crc(combined_crc, final_crc)
                        rle = []
                        blk_crc = 0xFFFFFFFF
            else:
                if run_len > 0:
                    _rle1_flush_run(rle, run_byte, run_len)
                    run_byte = -1
                    run_len = 0
                if len(rle) >= _BLOCK_CAP:
                    final_crc2: int = (blk_crc ^ 0xFFFFFFFF) & 0xFFFFFFFF
                    _encode_block(bw, rle, final_crc2)
                    combined_crc = _combine_crc(combined_crc, final_crc2)
                    rle = []
                    blk_crc = 0xFFFFFFFF
                blk_crc = _crc_update(blk_crc, b)
                run_byte = b
                run_len = 1
            i += 1
        if run_len > 0:
            _rle1_flush_run(rle, run_byte, run_len)
        if len(rle) > 0:
            final_crc3: int = (blk_crc ^ 0xFFFFFFFF) & 0xFFFFFFFF
            _encode_block(bw, rle, final_crc3)
            combined_crc = _combine_crc(combined_crc, final_crc3)

    bw.write_bits(_EOS_MAGIC_HI, 24)
    bw.write_bits(_EOS_MAGIC_LO, 24)
    bw.write_bits(combined_crc & 0xFFFFFFFF, 32)
    return bw.finish()


class _HuffTable:
    perm: list[int]
    first_code: list[int]
    first_idx: list[int]
    count_at: list[int]
    min_len: int
    max_len: int

    def __init__(self, lens: list[int], alpha_size: int) -> None:
        self.count_at = [0] * (_MAX_CODE_LEN + 1)
        self.first_code = [0] * (_MAX_CODE_LEN + 1)
        self.first_idx = [0] * (_MAX_CODE_LEN + 1)
        self.perm = []
        min_l: int = _MAX_CODE_LEN + 1
        max_l: int = 0
        s: int = 0
        while s < alpha_size:
            ln: int = lens[s]
            if ln < 1 or ln > _MAX_CODE_LEN:
                raise OSError("Invalid Huffman code length in bzip2 stream")
            self.count_at[ln] += 1
            if ln < min_l:
                min_l = ln
            if ln > max_l:
                max_l = ln
            s += 1
        if max_l == 0:
            raise OSError("Empty Huffman table in bzip2 stream")
        self.min_len = min_l
        self.max_len = max_l

        code: int = 0
        idx: int = 0
        ln = 1
        while ln <= _MAX_CODE_LEN:
            self.first_code[ln] = code
            self.first_idx[ln] = idx
            c_at: int = self.count_at[ln]
            if c_at > 0:
                s = 0
                while s < alpha_size:
                    if lens[s] == ln:
                        self.perm.append(s)
                    s += 1
                code += c_at
                idx += c_at
            code = code << 1
            ln += 1

    def decode(self, br: _BitReader) -> int:
        ln: int = self.min_len
        code: int = br.read_bits(ln)
        while ln <= self.max_len:
            c_at: int = self.count_at[ln]
            if c_at > 0:
                fc: int = self.first_code[ln]
                if code >= fc and code < fc + c_at:
                    return self.perm[self.first_idx[ln] + (code - fc)]
            if ln >= self.max_len:
                raise OSError("Invalid Huffman code in bzip2 stream")
            code = (code << 1) | br.read_bit()
            ln += 1
        raise OSError("Invalid Huffman code in bzip2 stream")


def _decode_stream(data: bytes, start_pos: int) -> tuple[list[int], int]:
    n_data: int = len(data)
    if start_pos + 4 > n_data:
        raise OSError("Invalid data stream")
    if data[start_pos] != 0x42 or data[start_pos + 1] != 0x5A or data[start_pos + 2] != 0x68:
        raise OSError("Invalid data stream")
    lvl_ch: int = data[start_pos + 3]
    if lvl_ch < 0x31 or lvl_ch > 0x39:
        raise OSError("Invalid data stream")
    level: int = lvl_ch - 0x30
    block_limit: int = level * 100000 + 64

    br: _BitReader = _BitReader(data, start_pos + 4, n_data)
    combined_crc: int = 0
    stream_out: list[int] = []

    while True:
        m_hi: int = br.read_bits(24)
        m_lo: int = br.read_bits(24)
        if m_hi == _EOS_MAGIC_HI and m_lo == _EOS_MAGIC_LO:
            stored_combined: int = br.read_bits(32)
            if stored_combined != combined_crc:
                raise OSError("bzip2 stream CRC mismatch")
            br.align_byte()
            return (stream_out, br.pos)
        if m_hi != _BLOCK_MAGIC_HI or m_lo != _BLOCK_MAGIC_LO:
            raise OSError("Invalid bzip2 block magic")

        stored_blk_crc: int = br.read_bits(32)
        randomised: int = br.read_bit()
        if randomised != 0:
            raise OSError("Randomised bzip2 blocks are not supported")
        orig_ptr: int = br.read_bits(24)

        in_use16: int = br.read_bits(16)
        seq_to_unseq: list[int] = []
        r: int = 0
        while r < 16:
            if (in_use16 & (1 << (15 - r))) != 0:
                rmask: int = br.read_bits(16)
                c: int = 0
                while c < 16:
                    if (rmask & (1 << (15 - c))) != 0:
                        seq_to_unseq.append(r * 16 + c)
                    c += 1
            r += 1

        n_in_use: int = len(seq_to_unseq)
        if n_in_use < 1:
            raise OSError("Invalid symbol map in bzip2 block")
        alpha_size: int = n_in_use + 2
        eob: int = n_in_use + 1

        n_groups: int = br.read_bits(3)
        if n_groups < 2 or n_groups > 6:
            raise OSError("Invalid Huffman group count in bzip2 block")
        n_selectors: int = br.read_bits(15)
        if n_selectors < 1:
            raise OSError("Invalid selector count in bzip2 block")

        sel_mtf: list[int] = []
        gi: int = 0
        while gi < n_groups:
            sel_mtf.append(gi)
            gi += 1
        selectors: list[int] = []
        si: int = 0
        while si < n_selectors:
            sel_j: int = 0
            while br.read_bit() == 1:
                sel_j += 1
                if sel_j >= n_groups:
                    raise OSError("Invalid Huffman selector in bzip2 block")
            chosen: int = sel_mtf[sel_j]
            sh: int = sel_j
            while sh > 0:
                sel_mtf[sh] = sel_mtf[sh - 1]
                sh -= 1
            sel_mtf[0] = chosen
            selectors.append(chosen)
            si += 1

        tables: list[_HuffTable] = []
        gi = 0
        while gi < n_groups:
            curr: int = br.read_bits(5)
            lens: list[int] = []
            sym_i: int = 0
            while sym_i < alpha_size:
                while br.read_bit() == 1:
                    if br.read_bit() == 0:
                        curr += 1
                    else:
                        curr -= 1
                    if curr < 1 or curr > _MAX_CODE_LEN:
                        raise OSError("Invalid Huffman code length delta in bzip2 block")
                if curr < 1 or curr > _MAX_CODE_LEN:
                    raise OSError("Invalid Huffman code length in bzip2 block")
                lens.append(curr)
                sym_i += 1
            tables.append(_HuffTable(lens, alpha_size))
            gi += 1

        mtf: list[int] = list(seq_to_unseq)
        l_col: list[int] = []
        group_idx: int = -1
        group_pos: int = 0
        cur_tbl: _HuffTable = tables[selectors[0]]
        while True:
            if group_pos == 0:
                group_idx += 1
                if group_idx >= n_selectors:
                    raise OSError("Exhausted Huffman selectors in bzip2 block")
                cur_tbl = tables[selectors[group_idx]]
                group_pos = 50
            group_pos -= 1
            sym: int = cur_tbl.decode(br)
            if sym == eob:
                break
            if sym == 0 or sym == 1:
                run_acc: int = 0
                run_wt: int = 1
                while sym == 0 or sym == 1:
                    run_acc += (1 if sym == 0 else 2) * run_wt
                    run_wt = run_wt << 1
                    if len(l_col) + run_acc > block_limit:
                        raise OSError("bzip2 block exceeds maximum size")
                    if group_pos == 0:
                        group_idx += 1
                        if group_idx >= n_selectors:
                            raise OSError("Exhausted Huffman selectors in bzip2 block")
                        cur_tbl = tables[selectors[group_idx]]
                        group_pos = 50
                    group_pos -= 1
                    sym = cur_tbl.decode(br)
                m0: int = mtf[0]
                rk: int = 0
                while rk < run_acc:
                    l_col.append(m0)
                    rk += 1
                if sym == eob:
                    break
            mtf_idx: int = sym - 1
            if mtf_idx < 0 or mtf_idx >= n_in_use:
                raise OSError("Invalid MTF symbol in bzip2 block")
            bv: int = mtf[mtf_idx]
            ms: int = mtf_idx
            while ms > 0:
                mtf[ms] = mtf[ms - 1]
                ms -= 1
            mtf[0] = bv
            l_col.append(bv)
            if len(l_col) > block_limit:
                raise OSError("bzip2 block exceeds maximum size")

        n_l: int = len(l_col)
        blk_crc: int = 0xFFFFFFFF
        if n_l > 0:
            if orig_ptr < 0 or orig_ptr >= n_l:
                raise OSError("Invalid origPtr in bzip2 block")
            counts: list[int] = [0] * 256
            i: int = 0
            while i < n_l:
                counts[l_col[i]] += 1
                i += 1
            bases: list[int] = [0] * 256
            acc: int = 0
            b_i: int = 0
            while b_i < 256:
                bases[b_i] = acc
                acc += counts[b_i]
                b_i += 1
            tt: list[int] = [0] * n_l
            i = 0
            while i < n_l:
                cv: int = l_col[i]
                pos_t: int = bases[cv]
                tt[pos_t] = i
                bases[cv] = pos_t + 1
                i += 1

            t_pos: int = tt[orig_ptr]
            rle_state: int = 0
            rle_last: int = -1
            emitted: int = 0
            while emitted < n_l:
                out_b: int = l_col[t_pos]
                t_pos = tt[t_pos]
                emitted += 1
                if rle_state == 4:
                    rep: int = 0
                    while rep < out_b:
                        stream_out.append(rle_last)
                        blk_crc = _crc_update(blk_crc, rle_last)
                        rep += 1
                    rle_state = 0
                    rle_last = -1
                else:
                    stream_out.append(out_b)
                    blk_crc = _crc_update(blk_crc, out_b)
                    if out_b == rle_last:
                        rle_state += 1
                    else:
                        rle_last = out_b
                        rle_state = 1
            if rle_state == 4:
                raise OSError("Truncated RLE1 run in bzip2 block")

        final_blk_crc: int = (blk_crc ^ 0xFFFFFFFF) & 0xFFFFFFFF
        if final_blk_crc != stored_blk_crc:
            raise OSError("bzip2 block CRC mismatch")
        combined_crc = _combine_crc(combined_crc, final_blk_crc)
    raise OSError("Unexpected end of bzip2 stream")


def decompress(data: bytes) -> bytes:
    """Decompress one or more concatenated bzip2 streams (ignores trailing junk)."""
    n: int = len(data)
    if n == 0:
        return b""
    out: list[int] = []
    pos: int = 0
    first: bool = True
    while pos < n:
        if (
            not first
            and (
                pos + 4 > n
                or data[pos] != 0x42
                or data[pos + 1] != 0x5A
                or data[pos + 2] != 0x68
                or data[pos + 3] < 0x31
                or data[pos + 3] > 0x39
            )
        ):
            break
        chunk, next_pos = _decode_stream(data, pos)
        i: int = 0
        nc: int = len(chunk)
        while i < nc:
            out.append(chunk[i])
            i += 1
        pos = next_pos
        first = False
    return bytes_from_list(out)


class BZ2Compressor:
    """Incremental bzip2 compressor (emits full stream on `flush()`)."""

    _level: int
    _buf: list[int]
    _flushed: bool

    def __init__(self, compresslevel: int = 9) -> None:
        if compresslevel < 1 or compresslevel > 9:
            raise ValueError("compresslevel must be between 1 and 9")
        self._level = compresslevel
        self._buf = []
        self._flushed = False

    def compress(self, data: bytes) -> bytes:
        if self._flushed:
            raise ValueError("Compressor has been flushed")
        i: int = 0
        n: int = len(data)
        while i < n:
            self._buf.append(data[i])
            i += 1
        return b""

    def flush(self) -> bytes:
        if self._flushed:
            raise ValueError("Repeated call to flush()")
        self._flushed = True
        return compress(bytes_from_list(self._buf), self._level)


class BZ2Decompressor:
    """Incremental bzip2 decompressor for complete streams."""

    eof: bool
    needs_input: bool
    unused_data: bytes
    _buf: list[int]

    def __init__(self) -> None:
        self.eof = False
        self.needs_input = True
        self.unused_data = b""
        self._buf = []

    def decompress(self, data: bytes) -> bytes:
        if self.eof:
            raise OSError("End of stream already reached")
        i: int = 0
        n: int = len(data)
        while i < n:
            self._buf.append(data[i])
            i += 1
        full: bytes = bytes_from_list(self._buf)
        if len(full) < 4:
            return b""
        chunk, next_pos = _decode_stream(full, 0)
        self.eof = True
        self.needs_input = False
        if next_pos < len(full):
            self.unused_data = _slice_bytes(full, next_pos, len(full) - next_pos)
        self._buf = []
        return bytes_from_list(chunk)


class BZ2File:
    """Context-managed binary bzip2 file reader/writer."""

    _path: str
    _mode: str
    _level: int
    _buf: list[int]
    _rdata: bytes
    _rpos: int
    _rloaded: bool
    _closed: bool

    def __init__(self, filename: str, mode: str = "rb", compresslevel: int = 9) -> None:
        if compresslevel < 1 or compresslevel > 9:
            raise ValueError("compresslevel must be between 1 and 9")
        self._path = filename
        self._mode = mode
        self._level = compresslevel
        self._buf = []
        self._rdata = b""
        self._rpos = 0
        self._rloaded = False
        self._closed = False

    def __enter__(self) -> BZ2File:
        return self

    def __exit__(self) -> None:
        self.close()

    def _ensure_loaded(self) -> None:
        if not self._rloaded:
            raw: bytes = Path(self._path).read_bytes()
            self._rdata = decompress(raw)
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
        i: int = 0
        n: int = len(data)
        while i < n:
            self._buf.append(data[i])
            i += 1
        return n

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if "w" in self._mode or "a" in self._mode:
            payload: bytes = bytes_from_list(self._buf)
            if "a" in self._mode and Path(self._path).exists():
                prev_raw: bytes = Path(self._path).read_bytes()
                prev_dec: bytes = decompress(prev_raw)
                payload = _concat_bytes(prev_dec, payload)
            bz: bytes = compress(payload, self._level)
            Path(self._path).write_bytes(bz)


def open(filename: str, mode: str = "rb", compresslevel: int = 9) -> BZ2File:
    """Open a bzip2-compressed binary file for reading (`rb`) or writing (`wb`)."""
    return BZ2File(filename, mode, compresslevel)
