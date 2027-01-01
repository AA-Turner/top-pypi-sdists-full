"""Pure-FASM SQLite3 Format 3 binary `.db` reader/writer with WAL overlay.

Strict-mode `pyfasmc` module (no `bytearray`, no `**kwargs`, explicit types).
Supports:
- Page size 512..65536 (writer emits standard 4096-byte UTF-8 format 3 files)
- WAL v3007000 overlay with header/frame checksum & salt verification
- Multi-page interior/leaf table B-trees (0x05/0x0D) and index B-trees (0x02/0x0A)
- Payload overflow chains (exact SQLite3 X/M/K formulas)
- Serial types 0..9, BLOB (>=12 even), TEXT (>=13 odd) in UTF-8 / UTF-16LE / UTF-16BE
- `sqlite_master` (Page 1, including multi-page overflow), `sqlite_sequence`,
  `sqlite_autoindex_*`, and explicit `CREATE [UNIQUE] INDEX` (ASC/DESC).
"""

from __future__ import annotations

from json import JsonValue  # type: ignore[attr-defined]

from _pyfasmc_native import bits_to_float, bytes_from_list, float_to_bits

SQLITE_MAGIC: bytes = b"SQLite format 3\x00"
_PAGE_SIZE: int = 4096
_U32_MASK: int = 0xFFFFFFFF


class RawTable:
    name: str
    rootpage: int
    sql: str
    rowids: list[int]
    rows: list[list[JsonValue]]

    def __init__(self, name: str, rootpage: int, sql: str) -> None:
        self.name = name
        self.rootpage = rootpage
        self.sql = sql
        self.rowids = []
        self.rows = []


class RawIndex:
    name: str
    tbl_name: str
    rootpage: int
    sql: str

    def __init__(self, name: str, tbl_name: str, rootpage: int, sql: str) -> None:
        self.name = name
        self.tbl_name = tbl_name
        self.rootpage = rootpage
        self.sql = sql


class RawDb:
    page_size: int
    encoding: int
    change_counter: int
    tables: list[RawTable]
    indexes: list[RawIndex]
    sequences: dict[str, int]

    def __init__(self) -> None:
        self.page_size = _PAGE_SIZE
        self.encoding = 1
        self.change_counter = 0
        self.tables = []
        self.indexes = []
        self.sequences = {}


class WriteTable:
    name: str
    sql: str
    rowids: list[int]
    rows: list[list[JsonValue]]
    autoinc: bool
    seq_val: int

    def __init__(self, name: str, sql: str, autoinc: bool, seq_val: int) -> None:
        self.name = name
        self.sql = sql
        self.rowids = []
        self.rows = []
        self.autoinc = autoinc
        self.seq_val = seq_val


class WriteIndex:
    name: str
    tbl_name: str
    sql: str
    is_auto: bool
    descs: list[bool]
    keys: list[list[JsonValue]]
    rowids: list[int]

    def __init__(self, name: str, tbl_name: str, sql: str, is_auto: bool) -> None:
        self.name = name
        self.tbl_name = tbl_name
        self.sql = sql
        self.is_auto = is_auto
        self.descs = []
        self.keys = []
        self.rowids = []


def _jv_null() -> JsonValue:
    return JsonValue("null")


def _jv_int(v: int) -> JsonValue:
    j: JsonValue = JsonValue("int")
    j.int_val = v
    return j


def _jv_float(v: float) -> JsonValue:
    j: JsonValue = JsonValue("float")
    j.float_val = v
    return j


def _jv_str(v: str) -> JsonValue:
    j: JsonValue = JsonValue("str")
    j.str_val = v
    return j


def _jv_bytes(v: bytes) -> JsonValue:
    j: JsonValue = JsonValue("bytes")
    j.bytes_val = v
    return j


def _u16_be(buf: bytes, off: int) -> int:
    return (buf[off] << 8) | buf[off + 1]


def _u32_be(buf: bytes, off: int) -> int:
    return (
        (buf[off] << 24)
        | (buf[off + 1] << 16)
        | (buf[off + 2] << 8)
        | buf[off + 3]
    )


def _u32_le(buf: bytes, off: int) -> int:
    return (
        buf[off]
        | (buf[off + 1] << 8)
        | (buf[off + 2] << 16)
        | (buf[off + 3] << 24)
    )


def _i_be(buf: bytes, off: int, nbytes: int) -> int:
    val: int = 0
    i: int = 0
    while i < nbytes:
        val = (val << 8) | buf[off + i]
        i += 1
    if nbytes > 0 and nbytes < 8:
        sign_bit: int = 1 << (nbytes * 8 - 1)
        if (val & sign_bit) != 0:
            val = val - (1 << (nbytes * 8))
    return val


def _read_u32_endian(buf: bytes, off: int, big_endian: bool) -> int:
    if big_endian:
        return _u32_be(buf, off)
    return _u32_le(buf, off)


def _put_u16_be(buf: list[int], off: int, val: int) -> None:
    buf[off] = (val >> 8) & 0xFF
    buf[off + 1] = val & 0xFF


def _put_u32_be(buf: list[int], off: int, val: int) -> None:
    buf[off] = (val >> 24) & 0xFF
    buf[off + 1] = (val >> 16) & 0xFF
    buf[off + 2] = (val >> 8) & 0xFF
    buf[off + 3] = val & 0xFF


def _append_u16_be(out: list[int], val: int) -> None:
    out.append((val >> 8) & 0xFF)
    out.append(val & 0xFF)


def _append_u32_be(out: list[int], val: int) -> None:
    out.append((val >> 24) & 0xFF)
    out.append((val >> 16) & 0xFF)
    out.append((val >> 8) & 0xFF)
    out.append(val & 0xFF)


def _append_be(out: list[int], val: int, nbytes: int) -> None:
    shift: int = (nbytes - 1) * 8
    while shift >= 0:
        out.append((val >> shift) & 0xFF)
        shift -= 8


def _append_bytes(out: list[int], data: bytes) -> None:
    n: int = len(data)
    i: int = 0
    while i < n:
        out.append(data[i])
        i += 1


def _read_varint(buf: bytes, off: int) -> tuple[int, int]:
    val: int = 0
    i: int = 0
    n: int = len(buf)
    while i < 8 and off + i < n:
        b: int = buf[off + i]
        val = (val << 7) | (b & 0x7F)
        i += 1
        if (b & 0x80) == 0:
            return (val, off + i)
    if i == 8 and off + 8 < n:
        b9: int = buf[off + 8]
        val = (val << 8) | b9
        return (val, off + 9)
    return (val, off + i)


def _append_varint(out: list[int], val: int) -> None:
    if val < 0:
        # SQLite3 negative varints are always 9 bytes (unsigned 64-bit two's complement).
        b0: int = ((val >> 57) & 0x7F) | 0x80
        b1: int = ((val >> 50) & 0x7F) | 0x80
        b2: int = ((val >> 43) & 0x7F) | 0x80
        b3: int = ((val >> 36) & 0x7F) | 0x80
        b4: int = ((val >> 29) & 0x7F) | 0x80
        b5: int = ((val >> 22) & 0x7F) | 0x80
        b6: int = ((val >> 15) & 0x7F) | 0x80
        b7: int = ((val >> 8) & 0x7F) | 0x80
        b8: int = val & 0xFF
        out.append(b0)
        out.append(b1)
        out.append(b2)
        out.append(b3)
        out.append(b4)
        out.append(b5)
        out.append(b6)
        out.append(b7)
        out.append(b8)
        return
    if val <= 0x7F:
        out.append(val)
        return
    # Collect 7-bit groups LSB-first (max 8 bytes for non-negative < 2^56; 9 bytes >= 2^56).
    if val >= (1 << 56):
        out.append(((val >> 57) & 0x7F) | 0x80)
        out.append(((val >> 50) & 0x7F) | 0x80)
        out.append(((val >> 43) & 0x7F) | 0x80)
        out.append(((val >> 36) & 0x7F) | 0x80)
        out.append(((val >> 29) & 0x7F) | 0x80)
        out.append(((val >> 22) & 0x7F) | 0x80)
        out.append(((val >> 15) & 0x7F) | 0x80)
        out.append(((val >> 8) & 0x7F) | 0x80)
        out.append(val & 0xFF)
        return
    rev: list[int] = [val & 0x7F]
    v: int = val >> 7
    while v > 0:
        rev.append((v & 0x7F) | 0x80)
        v = v >> 7
    k: int = len(rev) - 1
    while k >= 0:
        out.append(rev[k])
        k -= 1


def _varint_len(val: int) -> int:
    tmp: list[int] = []
    _append_varint(tmp, val)
    return len(tmp)


def _wal_checksum(
    buf: bytes, start: int, end: int, s0: int, s1: int, big_endian: bool
) -> tuple[int, int]:
    off: int = start
    while off + 8 <= end:
        x0: int = _read_u32_endian(buf, off, big_endian)
        x1: int = _read_u32_endian(buf, off + 4, big_endian)
        s0 = (s0 + x0 + s1) & _U32_MASK
        s1 = (s1 + x1 + s0) & _U32_MASK
        off += 8
    return (s0, s1)


def _build_wal_overlay(wal_raw: bytes, db_page_size: int) -> dict[int, bytes]:
    overlay: dict[int, bytes] = {}
    wlen: int = len(wal_raw)
    if wlen < 32:
        return overlay
    magic: int = _u32_be(wal_raw, 0)
    big_endian: bool = False
    if magic == 0x377F0682:
        big_endian = False
    elif magic == 0x377F0683:
        big_endian = True
    else:
        return overlay
    fmt_ver: int = _u32_be(wal_raw, 4)
    if fmt_ver != 3007000:
        return overlay
    wal_ps: int = _u32_be(wal_raw, 8)
    page_size: int = wal_ps if wal_ps >= 512 else db_page_size
    salt1: int = _u32_be(wal_raw, 16)
    salt2: int = _u32_be(wal_raw, 20)
    hdr_c0: int = _u32_be(wal_raw, 24)
    hdr_c1: int = _u32_be(wal_raw, 28)
    s0, s1 = _wal_checksum(wal_raw, 0, 24, 0, 0, big_endian)
    if s0 != hdr_c0 or s1 != hdr_c1:
        return overlay
    pending: dict[int, bytes] = {}
    off: int = 32
    frame_sz: int = 24 + page_size
    while off + frame_sz <= wlen:
        pgno: int = _u32_be(wal_raw, off)
        db_sz: int = _u32_be(wal_raw, off + 4)
        fs1: int = _u32_be(wal_raw, off + 8)
        fs2: int = _u32_be(wal_raw, off + 12)
        fc0: int = _u32_be(wal_raw, off + 16)
        fc1: int = _u32_be(wal_raw, off + 20)
        if pgno == 0 or fs1 != salt1 or fs2 != salt2:
            break
        ns0, ns1 = _wal_checksum(wal_raw, off, off + 8, s0, s1, big_endian)
        ns0, ns1 = _wal_checksum(
            wal_raw, off + 24, off + frame_sz, ns0, ns1, big_endian
        )
        if ns0 != fc0 or ns1 != fc1:
            break
        s0 = ns0
        s1 = ns1
        pending[pgno] = wal_raw[off + 24 : off + frame_sz]
        if db_sz > 0:
            for k_pg, v_pg in pending.items():
                overlay[k_pg] = v_pg
            pending = {}
        off += frame_sz
    return overlay


def _get_page(
    raw: bytes, overlay: dict[int, bytes], pgno: int, page_size: int
) -> bytes:
    if pgno in overlay:
        return overlay[pgno]
    start: int = (pgno - 1) * page_size
    end: int = start + page_size
    if start < 0 or end > len(raw):
        return b""
    return raw[start:end]


def _read_payload(
    raw: bytes,
    overlay: dict[int, bytes],
    page: bytes,
    local_off: int,
    payload_size: int,
    usable: int,
    max_local: int,
    min_local: int,
) -> bytes:
    if payload_size <= max_local:
        return page[local_off : local_off + payload_size]
    k_val: int = min_local + ((payload_size - min_local) % (usable - 4))
    local_sz: int = k_val if k_val <= max_local else min_local
    out: list[int] = []
    i: int = 0
    while i < local_sz and local_off + i < len(page):
        out.append(page[local_off + i])
        i += 1
    ov_pg: int = _u32_be(page, local_off + local_sz)
    rem: int = payload_size - local_sz
    page_size: int = len(page)
    steps: int = 0
    while rem > 0 and ov_pg > 0 and steps < 100000:
        ov: bytes = _get_page(raw, overlay, ov_pg, page_size)
        if len(ov) < 4:
            break
        nxt: int = _u32_be(ov, 0)
        take: int = rem if rem < usable - 4 else usable - 4
        j: int = 0
        while j < take and 4 + j < len(ov):
            out.append(ov[4 + j])
            j += 1
        rem -= take
        ov_pg = nxt
        steps += 1
    return bytes_from_list(out)


def _decode_text(bs: bytes, encoding: int) -> str:
    if len(bs) == 0:
        return ""
    if encoding == 2:
        return bs.decode("utf-16-le")
    if encoding == 3:
        return bs.decode("utf-16-be")
    return bs.decode("utf-8")


def _decode_record(payload: bytes, encoding: int) -> list[JsonValue]:
    if len(payload) == 0:
        return []
    hdr_sz, pos = _read_varint(payload, 0)
    serials: list[int] = []
    while pos < hdr_sz and pos < len(payload):
        st, pos = _read_varint(payload, pos)
        serials.append(st)
    data_pos: int = hdr_sz
    vals: list[JsonValue] = []
    si: int = 0
    while si < len(serials):
        st2: int = serials[si]
        if st2 == 0:
            vals.append(_jv_null())
        elif st2 == 1:
            vals.append(_jv_int(_i_be(payload, data_pos, 1)))
            data_pos += 1
        elif st2 == 2:
            vals.append(_jv_int(_i_be(payload, data_pos, 2)))
            data_pos += 2
        elif st2 == 3:
            vals.append(_jv_int(_i_be(payload, data_pos, 3)))
            data_pos += 3
        elif st2 == 4:
            vals.append(_jv_int(_i_be(payload, data_pos, 4)))
            data_pos += 4
        elif st2 == 5:
            vals.append(_jv_int(_i_be(payload, data_pos, 6)))
            data_pos += 6
        elif st2 == 6:
            vals.append(_jv_int(_i_be(payload, data_pos, 8)))
            data_pos += 8
        elif st2 == 7:
            bits: int = 0
            bi: int = 0
            while bi < 8:
                bits = (bits << 8) | payload[data_pos + bi]
                bi += 1
            vals.append(_jv_float(bits_to_float(bits)))
            data_pos += 8
        elif st2 == 8:
            vals.append(_jv_int(0))
        elif st2 == 9:
            vals.append(_jv_int(1))
        elif st2 >= 12 and (st2 & 1) == 0:
            blen: int = (st2 - 12) // 2
            vals.append(_jv_bytes(payload[data_pos : data_pos + blen]))
            data_pos += blen
        elif st2 >= 13 and (st2 & 1) == 1:
            tlen: int = (st2 - 13) // 2
            vals.append(_jv_str(_decode_text(payload[data_pos : data_pos + tlen], encoding)))
            data_pos += tlen
        else:
            vals.append(_jv_null())
        si += 1
    return vals


def _walk_table_btree(
    raw: bytes,
    overlay: dict[int, bytes],
    pgno: int,
    page_size: int,
    usable: int,
    encoding: int,
    out_rowids: list[int],
    out_rows: list[list[JsonValue]],
    depth: int,
) -> None:
    if pgno <= 0 or depth > 64:
        return
    page: bytes = _get_page(raw, overlay, pgno, page_size)
    if len(page) < 12:
        return
    hdr_off: int = 100 if pgno == 1 else 0
    if hdr_off + 8 > len(page):
        return
    ptype: int = page[hdr_off]
    cell_cnt: int = _u16_be(page, hdr_off + 3)
    if ptype == 0x05:
        if hdr_off + 12 > len(page):
            return
        ptr_off: int = hdr_off + 12
        right_child: int = _u32_be(page, hdr_off + 8)
        ci: int = 0
        while ci < cell_cnt:
            coff: int = _u16_be(page, ptr_off + ci * 2)
            left_child: int = _u32_be(page, coff)
            _walk_table_btree(
                raw,
                overlay,
                left_child,
                page_size,
                usable,
                encoding,
                out_rowids,
                out_rows,
                depth + 1,
            )
            ci += 1
        _walk_table_btree(
            raw,
            overlay,
            right_child,
            page_size,
            usable,
            encoding,
            out_rowids,
            out_rows,
            depth + 1,
        )
    elif ptype == 0x0D:
        ptr_off2: int = hdr_off + 8
        max_local: int = usable - 35
        min_local: int = ((usable - 12) * 32 // 255) - 23
        ci2: int = 0
        while ci2 < cell_cnt:
            coff2: int = _u16_be(page, ptr_off2 + ci2 * 2)
            plen, p1 = _read_varint(page, coff2)
            rid, p2 = _read_varint(page, p1)
            pl: bytes = _read_payload(
                raw, overlay, page, p2, plen, usable, max_local, min_local
            )
            out_rowids.append(rid)
            out_rows.append(_decode_record(pl, encoding))
            ci2 += 1


def read_sqlite3_db(raw: bytes, wal_raw: bytes) -> RawDb:
    db: RawDb = RawDb()
    if len(raw) < 100:
        return db
    if raw[:16] != SQLITE_MAGIC:
        return db
    ps_raw: int = _u16_be(raw, 16)
    page_size: int = 65536 if ps_raw == 1 else ps_raw
    if page_size < 512:
        page_size = _PAGE_SIZE
    reserved: int = raw[20]
    usable: int = page_size - reserved
    db.page_size = page_size
    db.change_counter = _u32_be(raw, 24)
    enc: int = _u32_be(raw, 56)
    db.encoding = enc if (enc >= 1 and enc <= 3) else 1

    overlay: dict[int, bytes] = _build_wal_overlay(wal_raw, page_size)

    m_rids: list[int] = []
    m_rows: list[list[JsonValue]] = []
    _walk_table_btree(raw, overlay, 1, page_size, usable, db.encoding, m_rids, m_rows, 0)

    ri: int = 0
    while ri < len(m_rows):
        mrow: list[JsonValue] = m_rows[ri]
        if len(mrow) >= 5:
            mtype: str = mrow[0].str_val if mrow[0].kind == "str" else ""
            mname: str = mrow[1].str_val if mrow[1].kind == "str" else ""
            mtbl: str = mrow[2].str_val if mrow[2].kind == "str" else ""
            mroot: int = mrow[3].int_val if mrow[3].kind == "int" else 0
            msql: str = mrow[4].str_val if mrow[4].kind == "str" else ""
            if mtype == "table":
                if mname == "sqlite_sequence":
                    sq_rids: list[int] = []
                    sq_rows: list[list[JsonValue]] = []
                    _walk_table_btree(
                        raw, overlay, mroot, page_size, usable, db.encoding, sq_rids, sq_rows, 0
                    )
                    si: int = 0
                    while si < len(sq_rows):
                        srow: list[JsonValue] = sq_rows[si]
                        if len(srow) >= 2 and srow[0].kind == "str" and srow[1].kind == "int":
                            db.sequences[srow[0].str_val] = srow[1].int_val
                        si += 1
                else:
                    rt: RawTable = RawTable(mname, mroot, msql)
                    if mroot > 0:
                        _walk_table_btree(
                            raw,
                            overlay,
                            mroot,
                            page_size,
                            usable,
                            db.encoding,
                            rt.rowids,
                            rt.rows,
                            0,
                        )
                    db.tables.append(rt)
            elif mtype == "index":
                db.indexes.append(RawIndex(mname, mtbl, mroot, msql))
        ri += 1
    return db


def _encode_record(vals: list[JsonValue]) -> bytes:
    serials: list[int] = []
    body: list[int] = []
    i: int = 0
    while i < len(vals):
        v: JsonValue = vals[i]
        k: str = v.kind
        if k == "null":
            serials.append(0)
        elif k == "bool":
            serials.append(9 if v.bool_val else 8)
        elif k == "int":
            iv: int = v.int_val
            if iv == 0:
                serials.append(8)
            elif iv == 1:
                serials.append(9)
            elif -128 <= iv <= 127:
                serials.append(1)
                _append_be(body, iv & 0xFF, 1)
            elif -32768 <= iv <= 32767:
                serials.append(2)
                _append_be(body, iv & 0xFFFF, 2)
            elif -8388608 <= iv <= 8388607:
                serials.append(3)
                _append_be(body, iv & 0xFFFFFF, 3)
            elif -2147483648 <= iv <= 2147483647:
                serials.append(4)
                _append_be(body, iv & 0xFFFFFFFF, 4)
            elif -140737488355328 <= iv <= 140737488355327:
                serials.append(5)
                _append_be(body, iv & 0xFFFFFFFFFFFF, 6)
            else:
                serials.append(6)
                _append_be(body, iv, 8)
        elif k == "float":
            serials.append(7)
            _append_be(body, float_to_bits(v.float_val), 8)
        elif k == "bytes":
            bs: bytes = v.bytes_val
            serials.append(12 + len(bs) * 2)
            _append_bytes(body, bs)
        else:
            tbs: bytes = str(v).encode("utf-8")
            serials.append(13 + len(tbs) * 2)
            _append_bytes(body, tbs)
        i += 1

    hdr_serials: list[int] = []
    si: int = 0
    while si < len(serials):
        _append_varint(hdr_serials, serials[si])
        si += 1
    s_len: int = len(hdr_serials)
    h_sz_len: int = 1
    while _varint_len(s_len + h_sz_len) != h_sz_len:
        h_sz_len = _varint_len(s_len + h_sz_len)
    hdr_total: int = s_len + h_sz_len
    rec: list[int] = []
    _append_varint(rec, hdr_total)
    for b1 in hdr_serials:
        rec.append(b1)
    for b2 in body:
        rec.append(b2)
    return bytes_from_list(rec)


def _alloc_page(pages: list[list[int]]) -> int:
    pages.append([0] * _PAGE_SIZE)
    return len(pages)


def _write_overflow_chain(pages: list[list[int]], rem: bytes) -> int:
    chunk_max: int = _PAGE_SIZE - 4
    total: int = len(rem)
    if total == 0:
        return 0
    n_pages: int = (total + chunk_max - 1) // chunk_max
    pgnos: list[int] = []
    k: int = 0
    while k < n_pages:
        pgnos.append(_alloc_page(pages))
        k += 1
    pos: int = 0
    idx: int = 0
    while idx < n_pages:
        pg: list[int] = pages[pgnos[idx] - 1]
        nxt: int = pgnos[idx + 1] if idx + 1 < n_pages else 0
        _put_u32_be(pg, 0, nxt)
        take: int = total - pos
        if take > chunk_max:
            take = chunk_max
        j: int = 0
        while j < take:
            pg[4 + j] = rem[pos + j]
            j += 1
        pos += take
        idx += 1
    return pgnos[0]


def _make_payload_part(
    pages: list[list[int]], payload: bytes, max_local: int, min_local: int
) -> list[int]:
    plen: int = len(payload)
    out: list[int] = []
    if plen <= max_local:
        _append_bytes(out, payload)
        return out
    k_val: int = min_local + ((plen - min_local) % (_PAGE_SIZE - 4))
    local_sz: int = k_val if k_val <= max_local else min_local
    i: int = 0
    while i < local_sz:
        out.append(payload[i])
        i += 1
    ov_pg: int = _write_overflow_chain(pages, payload[local_sz:])
    _append_u32_be(out, ov_pg)
    return out


def _write_btree_page(
    pg: list[int], hdr_off: int, ptype: int, cells: list[bytes], right_child: int
) -> None:
    is_interior: bool = (ptype == 0x02 or ptype == 0x05)
    hdr_sz: int = 12 if is_interior else 8
    pg[hdr_off] = ptype
    _put_u16_be(pg, hdr_off + 1, 0)
    _put_u16_be(pg, hdr_off + 3, len(cells))
    pg[hdr_off + 7] = 0
    if is_interior:
        _put_u32_be(pg, hdr_off + 8, right_child)
    ptr_off: int = hdr_off + hdr_sz
    content: int = _PAGE_SIZE
    i: int = 0
    while i < len(cells):
        c: bytes = cells[i]
        clen: int = len(c)
        content -= clen
        j: int = 0
        while j < clen:
            pg[content + j] = c[j]
            j += 1
        _put_u16_be(pg, ptr_off + i * 2, content)
        i += 1
    _put_u16_be(pg, hdr_off + 5, content if content < 65536 else 0)


def _pack_leaf_cells(
    cells: list[bytes], max_first_bytes: int, max_bytes: int
) -> list[list[bytes]]:
    groups: list[list[bytes]] = []
    cur: list[bytes] = []
    used: int = 0
    limit: int = max_first_bytes
    i: int = 0
    while i < len(cells):
        need: int = 2 + len(cells[i])
        if len(cur) > 0 and used + need > limit:
            groups.append(cur)
            cur = [cells[i]]
            used = need
            limit = max_bytes
        else:
            cur.append(cells[i])
            used += need
        i += 1
    if len(cur) > 0 or len(groups) == 0:
        groups.append(cur)
    return groups


def _write_table_btree(
    pages: list[list[int]],
    rowids: list[int],
    rows: list[list[JsonValue]],
    fixed_root_pgno: int,
) -> int:
    # Sort rows by rowid ascending (stable insertion/merge using index array).
    n: int = len(rowids)
    order: list[int] = []
    k: int = 0
    while k < n:
        order.append(k)
        k += 1
    si: int = 1
    while si < n:
        cur_idx: int = order[si]
        cur_rid: int = rowids[cur_idx]
        sj: int = si - 1
        while sj >= 0 and rowids[order[sj]] > cur_rid:
            order[sj + 1] = order[sj]
            sj -= 1
        order[sj + 1] = cur_idx
        si += 1

    max_local: int = _PAGE_SIZE - 35
    min_local: int = ((_PAGE_SIZE - 12) * 32 // 255) - 23
    leaf_cells: list[bytes] = []
    leaf_max_keys: list[int] = []
    oi: int = 0
    while oi < n:
        r_idx: int = order[oi]
        rid: int = rowids[r_idx]
        pl: bytes = _encode_record(rows[r_idx])
        c_buf: list[int] = []
        _append_varint(c_buf, len(pl))
        _append_varint(c_buf, rid)
        part: list[int] = _make_payload_part(pages, pl, max_local, min_local)
        for b in part:
            c_buf.append(b)
        leaf_cells.append(bytes_from_list(c_buf))
        leaf_max_keys.append(rid)
        oi += 1

    hdr_root: int = 100 if fixed_root_pgno == 1 else 0
    leaf_avail_root: int = _PAGE_SIZE - hdr_root - 8
    leaf_avail: int = _PAGE_SIZE - 8

    # Check if all leaf cells fit directly in root page.
    total_need: int = 0
    for lc in leaf_cells:
        total_need += 2 + len(lc)
    if total_need <= leaf_avail_root:
        r_pgno: int = fixed_root_pgno if fixed_root_pgno > 0 else _alloc_page(pages)
        _write_btree_page(pages[r_pgno - 1], hdr_root, 0x0D, leaf_cells, 0)
        return r_pgno

    # Partition leaf cells into multiple leaf pages.
    groups: list[list[bytes]] = []
    g_keys: list[int] = []
    cur_g: list[bytes] = []
    used: int = 0
    last_k: int = 0
    li: int = 0
    while li < len(leaf_cells):
        need: int = 2 + len(leaf_cells[li])
        if len(cur_g) > 0 and used + need > leaf_avail:
            groups.append(cur_g)
            g_keys.append(last_k)
            cur_g = [leaf_cells[li]]
            used = need
        else:
            cur_g.append(leaf_cells[li])
            used += need
        last_k = leaf_max_keys[li]
        li += 1
    if len(cur_g) > 0:
        groups.append(cur_g)
        g_keys.append(last_k)

    level_pgnos: list[int] = []
    level_keys: list[int] = []
    gi: int = 0
    while gi < len(groups):
        pno: int = _alloc_page(pages)
        _write_btree_page(pages[pno - 1], 0, 0x0D, groups[gi], 0)
        level_pgnos.append(pno)
        level_keys.append(g_keys[gi])
        gi += 1

    # Build interior levels bottom-up until a single root page remains.
    int_avail_root: int = _PAGE_SIZE - hdr_root - 12
    int_avail: int = _PAGE_SIZE - 12
    while len(level_pgnos) > 1:
        # Build all interior cells (one for each child except the rightmost).
        icells: list[bytes] = []
        ikeys: list[int] = []
        ii: int = 0
        while ii < len(level_pgnos) - 1:
            ib: list[int] = []
            _append_u32_be(ib, level_pgnos[ii])
            _append_varint(ib, level_keys[ii])
            icells.append(bytes_from_list(ib))
            ikeys.append(level_keys[ii])
            ii += 1
        all_need: int = 0
        for ic in icells:
            all_need += 2 + len(ic)
        if all_need <= int_avail_root:
            r_pgno2: int = fixed_root_pgno if fixed_root_pgno > 0 else _alloc_page(pages)
            _write_btree_page(
                pages[r_pgno2 - 1],
                hdr_root,
                0x05,
                icells,
                level_pgnos[len(level_pgnos) - 1],
            )
            return r_pgno2
        # Split into multiple interior pages (each child list needs >= 2 children if possible).
        next_pgnos: list[int] = []
        next_keys: list[int] = []
        cur_ic: list[bytes] = []
        cur_used: int = 0
        ci: int = 0
        while ci < len(icells):
            c_need: int = 2 + len(icells[ci])
            if len(cur_ic) > 0 and cur_used + c_need > int_avail:
                if ci == len(icells) - 1 and len(cur_ic) >= 2:
                    cur_ic.pop()
                    split_idx: int = ci - 1
                    new_ip: int = _alloc_page(pages)
                    _write_btree_page(pages[new_ip - 1], 0, 0x05, cur_ic, level_pgnos[split_idx])
                    next_pgnos.append(new_ip)
                    next_keys.append(level_keys[split_idx])
                    cur_ic = [icells[ci]]
                    cur_used = c_need
                    ci += 1
                    continue
                # Close this interior page using level_pgnos[ci] as right child.
                new_ip = _alloc_page(pages)
                _write_btree_page(pages[new_ip - 1], 0, 0x05, cur_ic, level_pgnos[ci])
                next_pgnos.append(new_ip)
                next_keys.append(level_keys[ci])
                cur_ic = []
                cur_used = 0
                ci += 1
                continue
            cur_ic.append(icells[ci])
            cur_used += c_need
            ci += 1
        if len(next_pgnos) == 0 and fixed_root_pgno > 0 and len(cur_ic) >= 2:
            mid: int = len(cur_ic) // 2
            left_cells: list[bytes] = cur_ic[:mid]
            right_cells: list[bytes] = cur_ic[mid + 1 :]
            lp_i: int = _alloc_page(pages)
            _write_btree_page(pages[lp_i - 1], 0, 0x05, left_cells, level_pgnos[mid])
            next_pgnos.append(lp_i)
            next_keys.append(level_keys[mid])
            rp_i: int = _alloc_page(pages)
            _write_btree_page(
                pages[rp_i - 1], 0, 0x05, right_cells, level_pgnos[len(level_pgnos) - 1]
            )
            next_pgnos.append(rp_i)
            next_keys.append(level_keys[len(level_keys) - 1])
            level_pgnos = next_pgnos
            level_keys = next_keys
            continue
        # Final interior page gets the rightmost child.
        last_ip: int = _alloc_page(pages)
        _write_btree_page(
            pages[last_ip - 1],
            0,
            0x05,
            cur_ic,
            level_pgnos[len(level_pgnos) - 1],
        )
        next_pgnos.append(last_ip)
        next_keys.append(level_keys[len(level_keys) - 1])
        level_pgnos = next_pgnos
        level_keys = next_keys

    return level_pgnos[0]


def _sql_storage_class(v: JsonValue) -> int:
    k: str = v.kind
    if k == "null":
        return 0
    if k == "int" or k == "float" or k == "bool":
        return 1
    if k == "bytes":
        return 3
    return 2


def _cmp_bytes(a: bytes, b: bytes) -> int:
    na: int = len(a)
    nb: int = len(b)
    lim: int = na if na < nb else nb
    i: int = 0
    while i < lim:
        if a[i] < b[i]:
            return -1
        if a[i] > b[i]:
            return 1
        i += 1
    if na < nb:
        return -1
    if na > nb:
        return 1
    return 0


def _cmp_sqlite_val(a: JsonValue, b: JsonValue) -> int:
    ca: int = _sql_storage_class(a)
    cb: int = _sql_storage_class(b)
    if ca != cb:
        return -1 if ca < cb else 1
    if ca == 0:
        return 0
    if ca == 1:
        fa: float = a.as_float()
        fb: float = b.as_float()
        if a.kind == "int" and b.kind == "int":
            if a.int_val < b.int_val:
                return -1
            if a.int_val > b.int_val:
                return 1
            return 0
        if fa < fb:
            return -1
        if fa > fb:
            return 1
        return 0
    if ca == 3:
        return _cmp_bytes(a.bytes_val, b.bytes_val)
    return _cmp_bytes(str(a).encode("utf-8"), str(b).encode("utf-8"))


def _cmp_index_entry(
    ka: list[JsonValue],
    ra: int,
    kb: list[JsonValue],
    rb: int,
    descs: list[bool],
) -> int:
    n: int = len(ka) if len(ka) < len(kb) else len(kb)
    i: int = 0
    while i < n:
        c: int = _cmp_sqlite_val(ka[i], kb[i])
        if c != 0:
            is_desc: bool = descs[i] if i < len(descs) else False
            return -c if is_desc else c
        i += 1
    if ra < rb:
        return -1
    if ra > rb:
        return 1
    return 0


def _sort_index_order(idx: WriteIndex) -> list[int]:
    n: int = len(idx.rowids)
    order: list[int] = []
    k: int = 0
    while k < n:
        order.append(k)
        k += 1
    if n <= 1:
        return order
    # Bottom-up merge sort (O(n log n), stable, zero recursion depth risk).
    width: int = 1
    buf: list[int] = [0] * n
    while width < n:
        left: int = 0
        while left < n:
            mid: int = left + width
            if mid > n:
                mid = n
            right: int = mid + width
            if right > n:
                right = n
            i: int = left
            j: int = mid
            out_p: int = left
            while i < mid and j < right:
                ai: int = order[i]
                bi: int = order[j]
                if (
                    _cmp_index_entry(
                        idx.keys[ai], idx.rowids[ai], idx.keys[bi], idx.rowids[bi], idx.descs
                    )
                    <= 0
                ):
                    buf[out_p] = ai
                    i += 1
                else:
                    buf[out_p] = bi
                    j += 1
                out_p += 1
            while i < mid:
                buf[out_p] = order[i]
                i += 1
                out_p += 1
            while j < right:
                buf[out_p] = order[j]
                j += 1
                out_p += 1
            left += width * 2
        c: int = 0
        while c < n:
            order[c] = buf[c]
            c += 1
        width *= 2
    return order


def _make_index_payload(keys: list[JsonValue], rowid: int) -> bytes:
    rec_vals: list[JsonValue] = list(keys)
    rec_vals.append(_jv_int(rowid))
    return _encode_record(rec_vals)


def _write_index_btree(pages: list[list[int]], idx: WriteIndex) -> int:
    max_local: int = ((_PAGE_SIZE - 12) * 64 // 255) - 23  # 999
    min_local: int = ((_PAGE_SIZE - 12) * 32 // 255) - 23  # 489
    order: list[int] = _sort_index_order(idx)
    n: int = len(order)

    # Pre-encode all index payloads (sorted strictly ascending per SQLite3 index order).
    payloads: list[bytes] = []
    oi: int = 0
    while oi < n:
        pos: int = order[oi]
        payloads.append(_make_index_payload(idx.keys[pos], idx.rowids[pos]))
        oi += 1

    # Leaf cell format: varint(payload_size) + payload_part
    leaf_cells: list[bytes] = []
    li: int = 0
    while li < n:
        pl: bytes = payloads[li]
        cb: list[int] = []
        _append_varint(cb, len(pl))
        part: list[int] = _make_payload_part(pages, pl, max_local, min_local)
        for b in part:
            cb.append(b)
        leaf_cells.append(bytes_from_list(cb))
        li += 1

    leaf_avail: int = _PAGE_SIZE - 8
    total_need: int = 0
    for lc in leaf_cells:
        total_need += 2 + len(lc)
    if total_need <= leaf_avail:
        r_pgno: int = _alloc_page(pages)
        _write_btree_page(pages[r_pgno - 1], 0, 0x0A, leaf_cells, 0)
        return r_pgno

    # Multi-page index B-tree: promote exact separator cells into parent interior nodes.
    # Each leaf chunk keeps its entries; between chunk k and chunk k+1, the last entry of
    # chunk k is promoted out of the leaf into the parent interior node so every key in
    # left_child < separator < every key in right_child.
    leaf_pgnos: list[int] = []
    sep_payloads: list[bytes] = []
    cur_cells: list[bytes] = []
    cur_pls: list[bytes] = []
    used: int = 0
    ci: int = 0
    while ci < n:
        need: int = 2 + len(leaf_cells[ci])
        if len(cur_cells) >= 2 and used + need > leaf_avail:
            # Promote the last item of cur_cells as separator into parent.
            sep_pl: bytes = cur_pls.pop()
            cur_cells.pop()
            lp: int = _alloc_page(pages)
            _write_btree_page(pages[lp - 1], 0, 0x0A, cur_cells, 0)
            leaf_pgnos.append(lp)
            sep_payloads.append(sep_pl)
            cur_cells = [leaf_cells[ci]]
            cur_pls = [payloads[ci]]
            used = need
        else:
            cur_cells.append(leaf_cells[ci])
            cur_pls.append(payloads[ci])
            used += need
        ci += 1
    last_lp: int = _alloc_page(pages)
    _write_btree_page(pages[last_lp - 1], 0, 0x0A, cur_cells, 0)
    leaf_pgnos.append(last_lp)

    # Build interior index levels bottom-up.
    int_avail: int = _PAGE_SIZE - 12
    level_pgnos: list[int] = leaf_pgnos
    level_seps: list[bytes] = sep_payloads
    while len(level_pgnos) > 1:
        icells: list[bytes] = []
        ii: int = 0
        while ii < len(level_seps):
            spl: bytes = level_seps[ii]
            ib: list[int] = []
            _append_u32_be(ib, level_pgnos[ii])
            _append_varint(ib, len(spl))
            spart: list[int] = _make_payload_part(pages, spl, max_local, min_local)
            for sb in spart:
                ib.append(sb)
            icells.append(bytes_from_list(ib))
            ii += 1
        all_need: int = 0
        for ic in icells:
            all_need += 2 + len(ic)
        if all_need <= int_avail:
            rp: int = _alloc_page(pages)
            _write_btree_page(
                pages[rp - 1], 0, 0x02, icells, level_pgnos[len(level_pgnos) - 1]
            )
            return rp
        next_pgnos: list[int] = []
        next_seps: list[bytes] = []
        cur_ic: list[bytes] = []
        cur_used: int = 0
        k_i: int = 0
        while k_i < len(icells):
            c_need: int = 2 + len(icells[k_i])
            if len(cur_ic) > 0 and cur_used + c_need > int_avail:
                if k_i == len(icells) - 1 and len(cur_ic) >= 2:
                    cur_ic.pop()
                    split_k: int = k_i - 1
                    np: int = _alloc_page(pages)
                    _write_btree_page(pages[np - 1], 0, 0x02, cur_ic, level_pgnos[split_k])
                    next_pgnos.append(np)
                    next_seps.append(level_seps[split_k])
                    cur_ic = [icells[k_i]]
                    cur_used = c_need
                    k_i += 1
                    continue
                # Close interior node with right_child = level_pgnos[k_i], promote level_seps[k_i].
                np = _alloc_page(pages)
                _write_btree_page(pages[np - 1], 0, 0x02, cur_ic, level_pgnos[k_i])
                next_pgnos.append(np)
                next_seps.append(level_seps[k_i])
                cur_ic = []
                cur_used = 0
                k_i += 1
                continue
            cur_ic.append(icells[k_i])
            cur_used += c_need
            k_i += 1
        final_ip: int = _alloc_page(pages)
        _write_btree_page(
            pages[final_ip - 1], 0, 0x02, cur_ic, level_pgnos[len(level_pgnos) - 1]
        )
        next_pgnos.append(final_ip)
        level_pgnos = next_pgnos
        level_seps = next_seps

    return level_pgnos[0]


def write_sqlite3_db(
    tables: list[WriteTable],
    indexes: list[WriteIndex],
    change_counter: int,
) -> bytes:
    pages: list[list[int]] = []
    # Reserve Page 1 for sqlite_master.
    _alloc_page(pages)

    master_rowids: list[int] = []
    master_rows: list[list[JsonValue]] = []
    m_rid: int = 1

    # Write user tables.
    seq_names: list[str] = []
    seq_vals: list[int] = []
    ti: int = 0
    while ti < len(tables):
        wt: WriteTable = tables[ti]
        t_root: int = _write_table_btree(pages, wt.rowids, wt.rows, 0)
        master_rowids.append(m_rid)
        m_rid += 1
        master_rows.append(
            [_jv_str("table"), _jv_str(wt.name), _jv_str(wt.name), _jv_int(t_root), _jv_str(wt.sql)]
        )
        if wt.autoinc and wt.seq_val > 0:
            seq_names.append(wt.name)
            seq_vals.append(wt.seq_val)
        ti += 1

    # Write sqlite_sequence immediately after tables if any AUTOINCREMENT table has rows.
    if len(seq_names) > 0:
        sq_rids: list[int] = []
        sq_rows: list[list[JsonValue]] = []
        si: int = 0
        while si < len(seq_names):
            sq_rids.append(si + 1)
            sq_rows.append([_jv_str(seq_names[si]), _jv_int(seq_vals[si])])
            si += 1
        sq_root: int = _write_table_btree(pages, sq_rids, sq_rows, 0)
        master_rowids.append(m_rid)
        m_rid += 1
        master_rows.append(
            [
                _jv_str("table"),
                _jv_str("sqlite_sequence"),
                _jv_str("sqlite_sequence"),
                _jv_int(sq_root),
                _jv_str("CREATE TABLE sqlite_sequence(name,seq)"),
            ]
        )

    # Write auto-indexes and explicit indexes.
    ii: int = 0
    while ii < len(indexes):
        wi: WriteIndex = indexes[ii]
        i_root: int = _write_index_btree(pages, wi)
        sql_val: JsonValue = _jv_null() if wi.is_auto else _jv_str(wi.sql)
        master_rowids.append(m_rid)
        m_rid += 1
        master_rows.append(
            [_jv_str("index"), _jv_str(wi.name), _jv_str(wi.tbl_name), _jv_int(i_root), sql_val]
        )
        ii += 1

    # Write sqlite_master rooted at Page 1 (header offset 100).
    _write_table_btree(pages, master_rowids, master_rows, 1)

    # Populate 100-byte SQLite3 Format 3 header in Page 1.
    p1: list[int] = pages[0]
    mi: int = 0
    while mi < 16:
        p1[mi] = SQLITE_MAGIC[mi]
        mi += 1
    _put_u16_be(p1, 16, _PAGE_SIZE)
    p1[18] = 1  # write version: legacy rollback journal
    p1[19] = 1  # read version: legacy rollback journal
    p1[20] = 0  # reserved bytes per page
    p1[21] = 64  # max embedded payload fraction
    p1[22] = 32  # min embedded payload fraction
    p1[23] = 32  # leaf payload fraction
    _put_u32_be(p1, 24, change_counter & _U32_MASK)
    _put_u32_be(p1, 28, len(pages))
    _put_u32_be(p1, 32, 0)  # first freelist trunk page
    _put_u32_be(p1, 36, 0)  # total freelist pages
    _put_u32_be(p1, 40, 1)  # schema cookie
    _put_u32_be(p1, 44, 4)  # schema format number
    _put_u32_be(p1, 48, 0)  # default page cache size
    _put_u32_be(p1, 52, 0)  # largest root b-tree page
    _put_u32_be(p1, 56, 1)  # text encoding: UTF-8
    _put_u32_be(p1, 60, 0)  # user version
    _put_u32_be(p1, 64, 0)  # incremental vacuum
    _put_u32_be(p1, 68, 0)  # application id
    _put_u32_be(p1, 92, change_counter & _U32_MASK)
    _put_u32_be(p1, 96, 3045000)

    out: list[int] = []
    pi: int = 0
    while pi < len(pages):
        pg: list[int] = pages[pi]
        bj: int = 0
        while bj < _PAGE_SIZE:
            out.append(pg[bj])
            bj += 1
        pi += 1
    return bytes_from_list(out)
