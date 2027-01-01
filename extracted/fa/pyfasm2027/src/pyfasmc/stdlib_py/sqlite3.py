"""Pure-FASM compiled `sqlite3` SQL engine with binary SQLite3 Format 3 persistence.

Zero CPython / zero DLLs. Reads and writes real SQLite3 Format 3 `.db` files (with WAL
overlay, multi-page B-trees, overflow chains, auto/explicit indexes, and OS-level
`LockFileEx` / `flock` transactional locking), with transparent read fallback for legacy
JSON `.db` files.
"""

from __future__ import annotations

import json
from json import JsonValue  # type: ignore[attr-defined]
from pathlib import Path

from _pyfasmc_native import file_lock, file_unlock, os_exists, os_remove, os_replace
from _sqlite3_bin import (  # type: ignore[import-not-found]
    SQLITE_MAGIC,
    RawDb,
    RawIndex,
    RawTable,
    WriteIndex,
    WriteTable,
    read_sqlite3_db,
    write_sqlite3_db,
)


class Error(Exception):
    msg: str

    def __init__(self, msg: str = "sqlite3 error") -> None:
        self.msg = msg


class DatabaseError(Error):
    pass


class IntegrityError(DatabaseError):
    pass


class OperationalError(DatabaseError):
    pass


class Row:
    """Dict-like and index-like row wrapper returned by `Cursor.fetchone`/`fetchall`."""

    cols: list[str]
    vals: list[JsonValue]
    mapping: dict[str, JsonValue]

    def __init__(self, cols: list[str], vals: list[JsonValue]) -> None:
        self.cols = cols
        self.vals = vals
        self.mapping = {}
        i: int = 0
        while i < len(cols) and i < len(vals):
            self.mapping[cols[i]] = vals[i]
            i += 1

    def keys(self) -> list[str]:
        return list(self.cols)

    def to_dict(self) -> dict[str, JsonValue]:
        out: dict[str, JsonValue] = {}
        i: int = 0
        while i < len(self.cols) and i < len(self.vals):
            out[self.cols[i]] = self.vals[i]
            i += 1
        return out

    def __getitem__(self, key: str) -> JsonValue:
        if key in self.mapping:
            return self.mapping[key]
        return JsonValue("null")

    def at(self, index: int) -> JsonValue:
        return self.vals[index]

    def get_str(self, key: str, default: str = "") -> str:
        if key in self.mapping:
            v: JsonValue = self.mapping[key]
            if v.kind == "null":
                return default
            return str(v)
        return default

    def get_int(self, key: str, default: int = 0) -> int:
        if key in self.mapping:
            v: JsonValue = self.mapping[key]
            if v.kind == "int":
                iv: int = v.int_val
                return iv
            if v.kind == "bool":
                return 1 if v.bool_val else 0
            if v.kind == "str":
                return _parse_int_safe(v.str_val, default)
        return default

    def get_float(self, key: str, default: float = 0.0) -> float:
        if key in self.mapping:
            v: JsonValue = self.mapping[key]
            if v.kind == "float":
                fl: float = v.float_val
                return fl
            if v.kind == "int":
                return float(v.int_val)
        return default


class Cursor:
    rows: list[Row]
    pos: int
    lastrowid: int
    rowcount: int

    def __init__(
        self,
        rows: list[Row] | None = None,
        lastrowid: int = 0,
        rowcount: int = 0,
    ) -> None:
        self.rows = rows if rows is not None else []
        self.pos = 0
        self.lastrowid = lastrowid
        self.rowcount = rowcount

    def fetchone(self) -> Row | None:
        if self.pos < len(self.rows):
            r: Row = self.rows[self.pos]
            self.pos += 1
            return r
        return None

    def fetchall(self) -> list[Row]:
        out: list[Row] = []
        while self.pos < len(self.rows):
            out.append(self.rows[self.pos])
            self.pos += 1
        return out


class _IndexSchema:
    name: str
    tbl_name: str
    sql: str
    cols: list[str]
    descs: list[bool]
    is_unique: bool
    is_auto: bool

    def __init__(self, name: str, tbl_name: str, sql: str, is_unique: bool, is_auto: bool) -> None:
        self.name = name
        self.tbl_name = tbl_name
        self.sql = sql
        self.cols = []
        self.descs = []
        self.is_unique = is_unique
        self.is_auto = is_auto


class _TableSchema:
    name: str
    raw_sql: str
    cols: list[str]
    types: list[str]
    pk_col: str
    autoinc: bool
    unique_cols: list[str]
    comp_uniques: list[list[str]]
    auto_indexes: list[_IndexSchema]
    defaults: dict[str, JsonValue]
    next_id: int
    rowids: list[int]
    rows: list[dict[str, JsonValue]]

    def __init__(self, name: str) -> None:
        self.name = name
        self.raw_sql = ""
        self.cols = []
        self.types = []
        self.pk_col = ""
        self.autoinc = False
        self.unique_cols = []
        self.comp_uniques = []
        self.auto_indexes = []
        self.defaults = {}
        self.next_id = 1
        self.rowids = []
        self.rows = []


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


def _is_ws(ch: str) -> bool:
    return ch == " " or ch == "\t" or ch == "\r" or ch == "\n"


def _is_ident_ch(ch: str) -> bool:
    if len(ch) != 1:
        return False
    return (
        ("a" <= ch <= "z")
        or ("A" <= ch <= "Z")
        or ("0" <= ch <= "9")
        or ch == "_"
    )


def _tokenize_sql(sql: str) -> list[str]:
    toks: list[str] = []
    n: int = len(sql)
    i: int = 0
    while i < n:
        ch: str = sql[i]
        if _is_ws(ch):
            i += 1
            continue
        if ch == "-" and i + 1 < n and sql[i + 1] == "-":
            while i < n and sql[i] != "\n":
                i += 1
            continue
        if ch == "'":
            j: int = i + 1
            buf: list[str] = []
            while j < n:
                c2: str = sql[j]
                if c2 == "'":
                    if j + 1 < n and sql[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    j += 1
                    break
                buf.append(c2)
                j += 1
            toks.append("'" + "".join(buf))
            i = j
            continue
        if ch == '"' or ch == "`":
            qc: str = ch
            jq: int = i + 1
            qbuf: list[str] = []
            while jq < n:
                c3: str = sql[jq]
                if c3 == qc:
                    if jq + 1 < n and sql[jq + 1] == qc:
                        qbuf.append(qc)
                        jq += 2
                        continue
                    jq += 1
                    break
                qbuf.append(c3)
                jq += 1
            toks.append("".join(qbuf))
            i = jq
            continue
        if ch == "[":
            jb: int = i + 1
            bbuf: list[str] = []
            while jb < n and sql[jb] != "]":
                bbuf.append(sql[jb])
                jb += 1
            if jb < n and sql[jb] == "]":
                jb += 1
            toks.append("".join(bbuf))
            i = jb
            continue
        if ch == "!" and i + 1 < n and sql[i + 1] == "=":
            toks.append("!=")
            i += 2
            continue
        if ch == "<" and i + 1 < n and (sql[i + 1] == "=" or sql[i + 1] == ">"):
            toks.append(sql[i : i + 2])
            i += 2
            continue
        if ch == ">" and i + 1 < n and sql[i + 1] == "=":
            toks.append(">=")
            i += 2
            continue
        if ch in "(),;=*<>?+-":
            if (
                (ch == "-" or ch == "+")
                and i + 1 < n
                and (
                    ("0" <= sql[i + 1] <= "9")
                    or (sql[i + 1] == "." and i + 2 < n and "0" <= sql[i + 2] <= "9")
                )
            ):
                is_unary: bool = len(toks) == 0
                if not is_unary:
                    prev_tk: str = toks[len(toks) - 1]
                    prev_up: str = prev_tk.upper()
                    if (
                        prev_tk
                        in (
                            "(",
                            ",",
                            "=",
                            "!=",
                            "<>",
                            "<",
                            "<=",
                            ">",
                            ">=",
                            "+",
                            "-",
                            "*",
                            "/",
                        )
                        or prev_up
                        in (
                            "VALUES",
                            "SET",
                            "WHERE",
                            "AND",
                            "OR",
                            "DEFAULT",
                            "LIMIT",
                            "OFFSET",
                            "ON",
                            "THEN",
                            "ELSE",
                            "WHEN",
                            "CASE",
                            "HAVING",
                            "SELECT",
                            "BY",
                            "IN",
                            "LIKE",
                        )
                    ):
                        is_unary = True
                if is_unary:
                    ju: int = i + 1
                    while ju < n and (("0" <= sql[ju] <= "9") or sql[ju] == "."):
                        ju += 1
                    toks.append(sql[i:ju])
                    i = ju
                    continue
            toks.append(ch)
            i += 1
            continue
        if _is_ident_ch(ch) or ch == ".":
            j2: int = i + 1
            while j2 < n and (_is_ident_ch(sql[j2]) or sql[j2] == "."):
                j2 += 1
            toks.append(sql[i:j2])
            i = j2
            continue
        i += 1
    return toks


def _split_sql_script(script: str) -> list[str]:
    stmts: list[str] = []
    cur: list[str] = []
    in_str: bool = False
    n: int = len(script)
    i: int = 0
    while i < n:
        ch: str = script[i]
        if in_str:
            cur.append(ch)
            if ch == "'":
                if i + 1 < n and script[i + 1] == "'":
                    cur.append("'")
                    i += 2
                    continue
                in_str = False
        elif ch == "'":
            in_str = True
            cur.append(ch)
        elif ch == ";":
            s: str = "".join(cur).strip()
            if len(s) > 0:
                stmts.append(s)
            cur = []
        else:
            cur.append(ch)
        i += 1
    tail: str = "".join(cur).strip()
    if len(tail) > 0:
        stmts.append(tail)
    return stmts


def _parse_int_safe(s: str, default: int = 0) -> int:
    t: str = s.strip()
    if len(t) == 0:
        return default
    neg: bool = False
    start: int = 0
    if t[0] == "-":
        neg = True
        start = 1
    elif t[0] == "+":
        start = 1
    if start >= len(t):
        return default
    val: int = 0
    i: int = start
    while i < len(t):
        c: str = t[i]
        if "0" <= c <= "9":
            val = val * 10 + ("0123456789".find(c))
        else:
            return default
        i += 1
    return -val if neg else val


def _is_int_text(s: str) -> bool:
    t: str = s.strip()
    if len(t) == 0:
        return False
    start: int = 1 if (t[0] == "-" or t[0] == "+") else 0
    if start >= len(t):
        return False
    i: int = start
    while i < len(t):
        if not ("0" <= t[i] <= "9"):
            return False
        i += 1
    return True


def _is_float_text(s: str) -> bool:
    t: str = s.strip()
    if len(t) == 0:
        return False
    if "." not in t and "e" not in t and "E" not in t:
        return False
    start: int = 1 if (t[0] == "-" or t[0] == "+") else 0
    dots: int = 0
    digits: int = 0
    seen_e: bool = False
    i: int = start
    while i < len(t):
        c: str = t[i]
        if "0" <= c <= "9":
            digits += 1
        elif c == "." and dots == 0 and not seen_e:
            dots = 1
        elif (c == "e" or c == "E") and not seen_e and digits > 0:
            seen_e = True
            if i + 1 < len(t) and (t[i + 1] == "-" or t[i + 1] == "+"):
                i += 1
        else:
            return False
        i += 1
    return digits > 0


def _like_match(text: str, pat: str) -> bool:
    ti: int = 0
    pi: int = 0
    star_pi: int = -1
    match_ti: int = 0
    tn: int = len(text)
    pn: int = len(pat)
    while ti < tn:
        if pi < pn and (pat[pi] == "_" or pat[pi] == text[ti]):
            ti += 1
            pi += 1
        elif pi < pn and pat[pi] == "%":
            star_pi = pi
            match_ti = ti
            pi += 1
        elif star_pi >= 0:
            pi = star_pi + 1
            match_ti += 1
            ti = match_ti
        else:
            return False
    while pi < pn and pat[pi] == "%":
        pi += 1
    return pi == pn


def _jv_clone(v: JsonValue) -> JsonValue:
    out: JsonValue = JsonValue(v.kind)
    out.int_val = v.int_val
    out.float_val = v.float_val
    out.bool_val = v.bool_val
    out.str_val = v.str_val
    out.bytes_val = v.bytes_val
    return out


def _coerce_bound_for_cmp(v: JsonValue, other: JsonValue) -> JsonValue:
    if v.kind == "str" and v.bool_val:
        if other.kind == "int" and _is_int_text(v.str_val):
            return _jv_int(_parse_int_safe(v.str_val, 0))
        if (other.kind == "float" or other.kind == "int") and _is_float_text(v.str_val):
            return _jv_float(float(v.str_val))
        if other.kind == "float" and _is_int_text(v.str_val):
            return _jv_float(float(v.str_val))
    return v


def _jv_to_num_float(v: JsonValue) -> float:
    if v.kind == "int":
        return float(v.int_val)
    if v.kind == "float":
        fv_n: float = v.float_val
        return fv_n
    if v.kind == "str" and (_is_float_text(v.str_val) or _is_int_text(v.str_val)):
        return float(v.str_val)
    return 0.0


def _strip_qual(col: str) -> str:
    dp: int = col.find(".")
    if dp >= 0:
        return col[dp + 1 :]
    return col


def _row_get(row: dict[str, JsonValue], key: str) -> JsonValue:
    if key in row:
        return row[key]
    base: str = _strip_qual(key)
    if base in row:
        return row[base]
    return _jv_null()


def _split_top_level_commas(toks: list[str]) -> list[list[str]]:
    parts: list[list[str]] = []
    cur: list[str] = []
    depth: int = 0
    i: int = 0
    while i < len(toks):
        tk: str = toks[i]
        if tk == "(":
            depth += 1
            cur.append(tk)
        elif tk == ")":
            depth -= 1
            cur.append(tk)
        elif tk == "," and depth == 0:
            if len(cur) > 0:
                parts.append(cur)
                cur = []
        else:
            cur.append(tk)
        i += 1
    if len(cur) > 0:
        parts.append(cur)
    return parts


def _find_matching_paren(toks: list[str], open_idx: int) -> int:
    depth: int = 0
    i: int = open_idx
    while i < len(toks):
        if toks[i] == "(":
            depth += 1
        elif toks[i] == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _is_sql_clause_kw(up: str) -> bool:
    return (
        up == "WHERE"
        or up == "ORDER"
        or up == "GROUP"
        or up == "LIMIT"
        or up == "JOIN"
        or up == "LEFT"
        or up == "INNER"
        or up == "ON"
    )


def _decode_token_val(tok: str, params: list[str], p_idx: list[int], col_type: str) -> JsonValue:
    if tok == "?":
        if p_idx[0] >= len(params):
            raise OperationalError("missing SQL parameter")
        raw: str = params[p_idx[0]]
        p_idx[0] = p_idx[0] + 1
        if raw == "__PYFASM_SQL_NULL__":
            return _jv_null()
        if col_type == "INTEGER" and _is_int_text(raw):
            return _jv_int(_parse_int_safe(raw, 0))
        if col_type == "REAL" and (_is_float_text(raw) or _is_int_text(raw)):
            return _jv_float(float(raw))
        if col_type == "" and _is_int_text(raw):
            return _jv_int(_parse_int_safe(raw, 0))
        return _jv_str(raw)
    if tok.startswith("'"):
        return _jv_str(tok[1:])
    up: str = tok.upper()
    if up == "NULL":
        return _jv_null()
    if _is_int_text(tok):
        return _jv_int(_parse_int_safe(tok, 0))
    if _is_float_text(tok):
        return _jv_float(float(tok))
    return _jv_str(tok)


def _jv_eq(a: JsonValue, b: JsonValue) -> bool:
    if a.kind == "null" or b.kind == "null":
        eq_n: bool = a.kind == b.kind
        return eq_n
    if (a.kind == "int" or a.kind == "float") and (b.kind == "int" or b.kind == "float"):
        eq_f: bool = a.as_float() == b.as_float()
        return eq_f
    if a.kind == "bytes" or b.kind == "bytes":
        eq_b: bool = a.kind == "bytes" and b.kind == "bytes" and a.bytes_val == b.bytes_val
        return eq_b
    return str(a) == str(b)


def _jv_cmp(a: JsonValue, b: JsonValue) -> int:
    if a.kind == "null" and b.kind == "null":
        return 0
    if a.kind == "null":
        return -1
    if b.kind == "null":
        return 1
    if (a.kind == "int" or a.kind == "float") and (b.kind == "int" or b.kind == "float"):
        fa: float = a.as_float()
        fb: float = b.as_float()
        if fa < fb:
            return -1
        if fa > fb:
            return 1
        return 0
    if a.kind == "bytes" or b.kind == "bytes":
        if a.kind == "bytes" and b.kind == "bytes":
            ba: bytes = a.bytes_val
            bb: bytes = b.bytes_val
            la: int = len(ba)
            lb: int = len(bb)
            lm: int = la if la < lb else lb
            bi: int = 0
            while bi < lm:
                if ba[bi] < bb[bi]:
                    return -1
                if ba[bi] > bb[bi]:
                    return 1
                bi += 1
            if la < lb:
                return -1
            if la > lb:
                return 1
            return 0
        return 1 if a.kind == "bytes" else -1
    sa: str = str(a)
    sb: str = str(b)
    if sa < sb:
        return -1
    if sa > sb:
        return 1
    return 0


def _match_cond(row: dict[str, JsonValue], col: str, op: str, rhs: JsonValue) -> bool:
    lv: JsonValue = row[col] if col in row else _jv_null()
    if op == "=":
        return _jv_eq(lv, rhs)
    if op == "!=" or op == "<>":
        return not _jv_eq(lv, rhs)
    c: int = _jv_cmp(lv, rhs)
    if op == "<":
        return c < 0
    if op == "<=":
        return c <= 0
    if op == ">":
        return c > 0
    if op == ">=":
        return c >= 0
    return False


def _col_type_of(tbl: _TableSchema, col: str) -> str:
    i: int = 0
    while i < len(tbl.cols):
        if tbl.cols[i] == col:
            return tbl.types[i]
        i += 1
    return ""


class Connection:
    """Binary SQLite3 Format 3 pure-FASM relational connection with OS-level file locking."""

    db_path: str
    row_factory: int
    tables: dict[str, _TableSchema]
    indexes: dict[str, _IndexSchema]
    change_counter: int
    timeout_ms: int
    _tx_lock: int
    _tx_lock_excl: bool
    _committed_snap: bytes
    dirty: bool
    closed: bool

    def __init__(self, database: str, timeout: float = 5.0) -> None:
        self.db_path = database
        self.row_factory = 0
        self.tables = {}
        self.indexes = {}
        self.change_counter = 0
        t_ms: int = int(timeout * 1000.0)
        self.timeout_ms = t_ms if t_ms >= 0 else 0
        self._tx_lock = -1
        self._tx_lock_excl = False
        self._committed_snap = b""
        self.dirty = False
        self.closed = False
        if database != ":memory:" and Path(database).exists():
            self._load_disk()
            if len(self.tables) > 0:
                self._committed_snap = self._build_binary_bytes()

    def _lock_path(self) -> str:
        return self.db_path + ".lock"

    def _acquire_lock(self, exclusive: bool) -> int:
        if self.db_path == ":memory:":
            return 0
        return file_lock(self._lock_path(), exclusive, self.timeout_ms)

    def _release_tx_lock(self) -> None:
        if self._tx_lock >= 0:
            file_unlock(self._tx_lock)
            self._tx_lock = -1
            self._tx_lock_excl = False

    def _make_auto_index(self, sch: _TableSchema, cols: list[str]) -> _IndexSchema:
        idx_num: int = len(sch.auto_indexes) + 1
        iname: str = "sqlite_autoindex_" + sch.name + "_" + str(idx_num)
        idx: _IndexSchema = _IndexSchema(iname, sch.name, "", True, True)
        for c in cols:
            idx.cols.append(c)
            idx.descs.append(False)
        sch.auto_indexes.append(idx)
        return idx

    def _parse_table_sql(self, tname: str, raw_sql: str) -> _TableSchema:
        sch: _TableSchema = _TableSchema(tname)
        sch.raw_sql = raw_sql
        toks: list[str] = _tokenize_sql(raw_sql)
        n: int = len(toks)
        i: int = 0
        while i < n and toks[i] != "(":
            i += 1
        if i >= n:
            return sch
        i += 1
        depth: int = 1
        cur_def: list[str] = []
        while i < n and depth > 0:
            tk: str = toks[i]
            if tk == "(":
                depth += 1
                cur_def.append(tk)
            elif tk == ")":
                depth -= 1
                if depth == 0:
                    self._add_col_def(sch, cur_def)
                    break
                cur_def.append(tk)
            elif tk == "," and depth == 1:
                self._add_col_def(sch, cur_def)
                cur_def = []
            else:
                cur_def.append(tk)
            i += 1
        return sch

    def _parse_create_index_sql(self, sql: str) -> _IndexSchema | None:
        toks: list[str] = _tokenize_sql(sql)
        n: int = len(toks)
        if n < 6 or toks[0].upper() != "CREATE":
            return None
        i: int = 1
        is_uniq: bool = False
        if i < n and toks[i].upper() == "UNIQUE":
            is_uniq = True
            i += 1
        if i >= n or toks[i].upper() != "INDEX":
            return None
        i += 1
        if i + 2 < n and toks[i].upper() == "IF" and toks[i + 1].upper() == "NOT":
            i += 3
        if i + 2 >= n:
            return None
        iname: str = toks[i]
        i += 1
        if toks[i].upper() != "ON":
            return None
        i += 1
        tbl_name: str = toks[i]
        i += 1
        if i >= n or toks[i] != "(":
            return None
        i += 1
        idx: _IndexSchema = _IndexSchema(iname, tbl_name, sql.strip(), is_uniq, False)
        while i < n and toks[i] != ")":
            if toks[i] == ",":
                i += 1
                continue
            cname: str = toks[i]
            i += 1
            is_desc: bool = False
            if i < n and toks[i].upper() == "COLLATE":
                i += 2
            if i < n and toks[i].upper() == "DESC":
                is_desc = True
                i += 1
            elif i < n and toks[i].upper() == "ASC":
                i += 1
            idx.cols.append(cname)
            idx.descs.append(is_desc)
        return idx

    def _deserialize_root(self, root: JsonValue) -> None:
        if root.kind != "object":
            return
        self.tables = {}
        self.indexes = {}
        for tname, tobj in root.obj_val.items():
            if tobj.kind != "object":
                continue
            sch: _TableSchema = _TableSchema(tname)
            sch.pk_col = tobj.get_str("pk", "")
            sch.autoinc = tobj.get_bool("autoinc", False)
            sch.next_id = tobj.get_int("next_id", 1)
            cols_j: JsonValue = tobj.get("cols")
            if cols_j.kind == "array":
                for cj in cols_j.arr_val:
                    sch.cols.append(cj.as_str())
            types_j: JsonValue = tobj.get("types")
            if types_j.kind == "array":
                for tj in types_j.arr_val:
                    sch.types.append(tj.as_str())
            uniq_j: JsonValue = tobj.get("unique")
            if uniq_j.kind == "array":
                for uj in uniq_j.arr_val:
                    sch.unique_cols.append(uj.as_str())
            cu_j: JsonValue = tobj.get("comp_unique")
            if cu_j.kind == "array":
                for grp_j in cu_j.arr_val:
                    if grp_j.kind == "array":
                        grp: list[str] = []
                        for col_j in grp_j.arr_val:
                            grp.append(col_j.as_str())
                        if len(grp) > 0:
                            sch.comp_uniques.append(grp)
            defs_j: JsonValue = tobj.get("defaults")
            if defs_j.kind == "object":
                for dk, dv in defs_j.obj_val.items():
                    sch.defaults[dk] = dv
            # Rebuild synthetic CREATE TABLE SQL & auto-indexes for binary upgrades.
            col_defs: list[str] = []
            ci: int = 0
            while ci < len(sch.cols):
                cn: str = sch.cols[ci]
                ct: str = sch.types[ci] if ci < len(sch.types) else "TEXT"
                cdef: str = cn + " " + ct
                if cn == sch.pk_col:
                    cdef += " PRIMARY KEY"
                    if sch.autoinc and ct == "INTEGER":
                        cdef += " AUTOINCREMENT"
                if cn in sch.unique_cols:
                    cdef += " UNIQUE"
                col_defs.append(cdef)
                ci += 1
            for grp2 in sch.comp_uniques:
                col_defs.append("UNIQUE (" + ", ".join(grp2) + ")")
            sch.raw_sql = "CREATE TABLE " + tname + " (" + ", ".join(col_defs) + ")"
            if len(sch.pk_col) > 0 and _col_type_of(sch, sch.pk_col) != "INTEGER":
                self._make_auto_index(sch, [sch.pk_col])
            for uc in sch.unique_cols:
                self._make_auto_index(sch, [uc])
            for grp3 in sch.comp_uniques:
                self._make_auto_index(sch, grp3)
            rows_j: JsonValue = tobj.get("rows")
            rid_seq: int = 1
            if rows_j.kind == "array":
                for rj in rows_j.arr_val:
                    if rj.kind == "object":
                        rmap: dict[str, JsonValue] = {}
                        for rk, rv in rj.obj_val.items():
                            rmap[rk] = rv
                        rid_val: int = rid_seq
                        if (
                            len(sch.pk_col) > 0
                            and _col_type_of(sch, sch.pk_col) == "INTEGER"
                            and sch.pk_col in rmap
                            and rmap[sch.pk_col].kind == "int"
                        ):
                            rid_val = rmap[sch.pk_col].int_val
                        if rid_val >= rid_seq:
                            rid_seq = rid_val + 1
                        sch.rowids.append(rid_val)
                        sch.rows.append(rmap)
            if rid_seq > sch.next_id:
                sch.next_id = rid_seq
            self.tables[tname] = sch

    def _load_binary_bytes(self, raw: bytes, wal_raw: bytes) -> None:
        db: RawDb = read_sqlite3_db(raw, wal_raw)
        self.change_counter = db.change_counter
        self.tables = {}
        self.indexes = {}
        ti: int = 0
        while ti < len(db.tables):
            rt: RawTable = db.tables[ti]
            sch: _TableSchema = self._parse_table_sql(rt.name, rt.sql)
            is_int_pk: bool = (
                len(sch.pk_col) > 0 and _col_type_of(sch, sch.pk_col) == "INTEGER"
            )
            max_rid: int = 0
            ri: int = 0
            while ri < len(rt.rows):
                rid: int = rt.rowids[ri]
                if rid > max_rid:
                    max_rid = rid
                rvals: list[JsonValue] = rt.rows[ri]
                rmap: dict[str, JsonValue] = {}
                ci: int = 0
                while ci < len(sch.cols):
                    cname: str = sch.cols[ci]
                    val: JsonValue = (
                        rvals[ci]
                        if ci < len(rvals)
                        else (
                            _jv_clone(sch.defaults[cname])
                            if cname in sch.defaults
                            else _jv_null()
                        )
                    )
                    if is_int_pk and cname == sch.pk_col and val.kind == "null":
                        val = _jv_int(rid)
                    rmap[cname] = val
                    ci += 1
                sch.rowids.append(rid)
                sch.rows.append(rmap)
                ri += 1
            if rt.name in db.sequences and db.sequences[rt.name] > max_rid:
                max_rid = db.sequences[rt.name]
            sch.next_id = max_rid + 1
            self.tables[rt.name] = sch
            ti += 1
        ii: int = 0
        while ii < len(db.indexes):
            ridx: RawIndex = db.indexes[ii]
            if not ridx.name.startswith("sqlite_autoindex_") and len(ridx.sql) > 0:
                parsed: _IndexSchema | None = self._parse_create_index_sql(ridx.sql)
                if parsed is not None:
                    self.indexes[parsed.name] = parsed
            ii += 1

    def _build_write_index(self, sch: _TableSchema, idx: _IndexSchema) -> WriteIndex:
        wi: WriteIndex = WriteIndex(idx.name, idx.tbl_name, idx.sql, idx.is_auto)
        for d in idx.descs:
            wi.descs.append(d)
        is_int_pk: bool = len(sch.pk_col) > 0 and _col_type_of(sch, sch.pk_col) == "INTEGER"
        ri: int = 0
        while ri < len(sch.rows):
            row: dict[str, JsonValue] = sch.rows[ri]
            rid: int = sch.rowids[ri]
            kvals: list[JsonValue] = []
            for cname in idx.cols:
                if is_int_pk and cname == sch.pk_col:
                    kvals.append(_jv_int(rid))
                elif cname in row:
                    kvals.append(row[cname])
                else:
                    kvals.append(_jv_null())
            wi.keys.append(kvals)
            wi.rowids.append(rid)
            ri += 1
        return wi

    def _build_binary_bytes(self) -> bytes:
        wtables: list[WriteTable] = []
        windexes: list[WriteIndex] = []
        for tname, sch in self.tables.items():
            seq_val: int = sch.next_id - 1 if sch.next_id > 1 else 0
            raw_sql: str = sch.raw_sql
            if len(raw_sql) == 0:
                raw_sql = "CREATE TABLE " + tname + " (" + ", ".join(sch.cols) + ")"
            wt: WriteTable = WriteTable(tname, raw_sql, sch.autoinc, seq_val)
            is_int_pk: bool = len(sch.pk_col) > 0 and _col_type_of(sch, sch.pk_col) == "INTEGER"
            ri: int = 0
            while ri < len(sch.rows):
                row: dict[str, JsonValue] = sch.rows[ri]
                rid: int = sch.rowids[ri]
                rec: list[JsonValue] = []
                for cname in sch.cols:
                    if is_int_pk and cname == sch.pk_col:
                        # SQLite3 stores INTEGER PRIMARY KEY alias column as NULL in the record.
                        rec.append(_jv_null())
                    elif cname in row:
                        rec.append(row[cname])
                    else:
                        rec.append(_jv_null())
                wt.rowids.append(rid)
                wt.rows.append(rec)
                ri += 1
            wtables.append(wt)
            for aidx in sch.auto_indexes:
                windexes.append(self._build_write_index(sch, aidx))
        for _iname, eidx in self.indexes.items():
            if eidx.tbl_name in self.tables:
                windexes.append(self._build_write_index(self.tables[eidx.tbl_name], eidx))
        out_bytes: bytes = write_sqlite3_db(wtables, windexes, self.change_counter)
        return out_bytes

    def _load_disk(self) -> None:
        hold_lk: int = -1
        if self.db_path != ":memory:" and self._tx_lock < 0:
            hold_lk = self._acquire_lock(False)
            if hold_lk < 0:
                raise OperationalError("database is locked")
        try:
            raw: bytes = Path(self.db_path).read_bytes()
            if len(raw) == 0:
                return
            if len(raw) >= 16 and raw[:16] == SQLITE_MAGIC:
                wal_path: str = self.db_path + "-wal"
                wal_raw: bytes = Path(wal_path).read_bytes() if os_exists(wal_path) else b""
                self._load_binary_bytes(raw, wal_raw)
                return
            txt: str = raw.decode("utf-8")
            if len(txt.strip()) == 0:
                return
            self._deserialize_root(json.loads(txt))
        finally:
            if hold_lk >= 0:
                file_unlock(hold_lk)

    def _save_disk(self) -> None:
        if self.db_path == ":memory:":
            return
        hold_lk: int = -1
        if not (self._tx_lock >= 0 and self._tx_lock_excl):
            hold_lk = self._acquire_lock(True)
            if hold_lk < 0:
                raise OperationalError("database is locked")
        try:
            self.change_counter += 1
            data: bytes = self._build_binary_bytes()
            tmp_path: str = self.db_path + ".pyfasm.tmp"
            Path(tmp_path).write_bytes(data)
            os_replace(tmp_path, self.db_path)
            wal_p: str = self.db_path + "-wal"
            shm_p: str = self.db_path + "-shm"
            if os_exists(wal_p):
                os_remove(wal_p)
            if os_exists(shm_p):
                os_remove(shm_p)
        finally:
            if hold_lk >= 0:
                file_unlock(hold_lk)

    def backup(self, target: Connection) -> None:
        snap: bytes = self._build_binary_bytes()
        target._load_binary_bytes(snap, b"")
        target.dirty = True
        target.commit()

    def executemany(self, sql: str, seq_params: list[list[str]]) -> Cursor:
        total: int = 0
        last_id: int = 0
        for row_p in seq_params:
            c: Cursor = self.execute(sql, row_p)
            total += c.rowcount
            last_id = c.lastrowid
        return Cursor(None, last_id, total)

    def commit(self) -> None:
        try:
            if self.dirty:
                if self.db_path == ":memory:":
                    self._committed_snap = self._build_binary_bytes()
                else:
                    self._save_disk()
                self.dirty = False
        finally:
            self._release_tx_lock()

    def rollback(self) -> None:
        try:
            if self.db_path != ":memory:":
                if Path(self.db_path).exists():
                    self._load_disk()
                else:
                    self.tables = {}
                    self.indexes = {}
            elif len(self._committed_snap) > 0:
                self._load_binary_bytes(self._committed_snap, b"")
            else:
                self.tables = {}
                self.indexes = {}
            self.dirty = False
        finally:
            self._release_tx_lock()

    def close(self) -> None:
        self._release_tx_lock()
        self.closed = True

    def __enter__(self) -> Connection:
        return self

    def __exit__(self) -> None:
        self.commit()

    def __exit_exc__(self) -> None:
        self.rollback()

    def executescript(self, script: str) -> Cursor:
        last: Cursor = Cursor()
        for stmt in _split_sql_script(script):
            last = self.execute(stmt)
        return last

    def execute(self, sql: str, params: list[str] | None = None) -> Cursor:
        toks: list[str] = _tokenize_sql(sql)
        if len(toks) == 0:
            return Cursor()
        bind: list[str] = params if params is not None else []
        p_idx: list[int] = [0]
        head: str = toks[0].upper()
        if head == "PRAGMA":
            return Cursor()
        if head == "BEGIN":
            if self.db_path != ":memory:":
                want_excl: bool = False
                if len(toks) >= 2:
                    bmode: str = toks[1].upper()
                    if bmode == "IMMEDIATE" or bmode == "EXCLUSIVE":
                        want_excl = True
                if self._tx_lock >= 0 and want_excl and not self._tx_lock_excl:
                    self._release_tx_lock()
                if self._tx_lock < 0:
                    lk: int = self._acquire_lock(want_excl)
                    if lk < 0:
                        raise OperationalError("database is locked")
                    self._tx_lock = lk
                    self._tx_lock_excl = want_excl
                    if not self.dirty and Path(self.db_path).exists():
                        self._load_disk()
            return Cursor()
        if head == "COMMIT" or head == "END":
            self.commit()
            return Cursor()
        if head == "ROLLBACK":
            self.rollback()
            return Cursor()
        if head == "CREATE":
            return self._exec_create(toks, sql.strip())
        if head == "DROP":
            return self._exec_drop(toks)
        if head == "INSERT":
            return self._exec_insert(toks, bind, p_idx)
        if head == "SELECT":
            return self._exec_select(toks, bind, p_idx)
        if head == "UPDATE":
            return self._exec_update(toks, bind, p_idx)
        if head == "DELETE":
            return self._exec_delete(toks, bind, p_idx)
        raise OperationalError("unsupported SQL statement: " + head)

    def _exec_drop(self, toks: list[str]) -> Cursor:
        n: int = len(toks)
        if n < 3:
            return Cursor()
        kind: str = toks[1].upper()
        i: int = 2
        if_exists: bool = False
        if i + 1 < n and toks[i].upper() == "IF" and toks[i + 1].upper() == "EXISTS":
            if_exists = True
            i += 2
        if i >= n:
            return Cursor()
        name: str = toks[i]
        if kind == "TABLE":
            if name in self.tables:
                del self.tables[name]
                drop_idxs: list[str] = []
                for iname, idx_obj in self.indexes.items():
                    if idx_obj.tbl_name == name:
                        drop_idxs.append(iname)
                for di in drop_idxs:
                    del self.indexes[di]
                self.dirty = True
            elif not if_exists:
                raise OperationalError("no such table: " + name)
            return Cursor()
        if kind == "INDEX":
            if name in self.indexes:
                del self.indexes[name]
                self.dirty = True
            elif not if_exists:
                raise OperationalError("no such index: " + name)
            return Cursor()
        return Cursor()

    def _exec_create(self, toks: list[str], raw_sql: str) -> Cursor:
        n: int = len(toks)
        if n >= 2 and (
            toks[1].upper() == "INDEX"
            or (toks[1].upper() == "UNIQUE" and n >= 3 and toks[2].upper() == "INDEX")
        ):
            idx_obj: _IndexSchema | None = self._parse_create_index_sql(raw_sql)
            if idx_obj is None:
                return Cursor()
            if_not: bool = False
            k: int = 1
            while k + 2 < n and k < 5:
                if toks[k].upper() == "IF" and toks[k + 1].upper() == "NOT":
                    if_not = True
                    break
                k += 1
            if idx_obj.name in self.indexes:
                if if_not:
                    return Cursor()
                raise OperationalError("index already exists: " + idx_obj.name)
            self.indexes[idx_obj.name] = idx_obj
            self.dirty = True
            return Cursor()
        if n < 4 or toks[1].upper() != "TABLE":
            return Cursor()
        i: int = 2
        if_not_exists: bool = False
        if i + 2 < n and toks[i].upper() == "IF" and toks[i + 1].upper() == "NOT":
            if_not_exists = True
            i += 3
        tname: str = toks[i]
        i += 1
        if tname in self.tables:
            if if_not_exists:
                return Cursor()
            raise OperationalError("table already exists: " + tname)
        if i >= n or toks[i] != "(":
            raise OperationalError("malformed CREATE TABLE")
        sch: _TableSchema = self._parse_table_sql(tname, raw_sql)
        self.tables[tname] = sch
        self.dirty = True
        return Cursor()

    def _add_col_def(self, sch: _TableSchema, toks: list[str]) -> None:
        if len(toks) == 0:
            return
        lead: str = toks[0].upper()
        if lead == "UNIQUE" or lead == "PRIMARY":
            is_pk: bool = lead == "PRIMARY"
            open_p: int = 2 if (is_pk and len(toks) >= 3 and toks[1].upper() == "KEY") else 1
            if open_p < len(toks) and toks[open_p] == "(":
                grp: list[str] = []
                ui: int = open_p + 1
                while ui < len(toks) and toks[ui] != ")":
                    if toks[ui] != ",":
                        grp.append(toks[ui])
                    ui += 1
                if len(grp) == 1:
                    col0: str = grp[0]
                    if is_pk:
                        sch.pk_col = col0
                        if _col_type_of(sch, col0) != "INTEGER":
                            self._make_auto_index(sch, grp)
                    else:
                        sch.unique_cols.append(col0)
                        self._make_auto_index(sch, grp)
                elif len(grp) > 1:
                    sch.comp_uniques.append(grp)
                    self._make_auto_index(sch, grp)
            return
        if lead == "FOREIGN" or lead == "CHECK" or lead == "CONSTRAINT":
            return
        cname: str = toks[0]
        ctype: str = "TEXT"
        if len(toks) >= 2:
            t_up: str = toks[1].upper()
            if (
                t_up
                in (
                    "NOT",
                    "NULL",
                    "PRIMARY",
                    "UNIQUE",
                    "DEFAULT",
                    "CHECK",
                    "REFERENCES",
                    "COLLATE",
                    "CONSTRAINT",
                )
            ):
                ctype = "TEXT"
            elif "INT" in t_up:
                ctype = "INTEGER"
            elif "REAL" in t_up or "FLOAT" in t_up or "NUM" in t_up:
                ctype = "REAL"
            else:
                ctype = "TEXT"
        sch.cols.append(cname)
        sch.types.append(ctype)
        is_col_pk: bool = False
        is_col_uniq: bool = False
        j: int = 1
        while j < len(toks):
            u: str = toks[j].upper()
            if u == "PRIMARY" and j + 1 < len(toks) and toks[j + 1].upper() == "KEY":
                sch.pk_col = cname
                is_col_pk = True
                j += 1
            elif u == "AUTOINCREMENT":
                sch.autoinc = True
            elif u == "UNIQUE":
                sch.unique_cols.append(cname)
                is_col_uniq = True
            elif u == "DEFAULT" and j + 1 < len(toks):
                dv: str = toks[j + 1]
                sch.defaults[cname] = _decode_token_val(dv, [], [0], ctype)
                j += 1
            j += 1
        if is_col_pk and ctype != "INTEGER":
            self._make_auto_index(sch, [cname])
        if is_col_uniq:
            self._make_auto_index(sch, [cname])

    def _find_conflict_in_rows(
        self,
        sch: _TableSchema,
        rows_list: list[dict[str, JsonValue]],
        cand: dict[str, JsonValue],
        skip_idx: int,
        conflict_cols: list[str],
    ) -> int:
        ri: int = 0
        while ri < len(rows_list):
            if ri == skip_idx:
                ri += 1
                continue
            ex: dict[str, JsonValue] = rows_list[ri]
            hit: bool = False
            if (
                len(sch.pk_col) > 0
                and sch.pk_col in ex
                and sch.pk_col in cand
                and cand[sch.pk_col].kind != "null"
                and _jv_eq(ex[sch.pk_col], cand[sch.pk_col])
            ):
                hit = True
            if not hit:
                for ucol in sch.unique_cols:
                    if (
                        ucol in cand
                        and ucol in ex
                        and cand[ucol].kind != "null"
                        and _jv_eq(ex[ucol], cand[ucol])
                    ):
                        hit = True
                        break
            if not hit:
                for grp_u in sch.comp_uniques:
                    all_match: bool = True
                    for gc in grp_u:
                        if (
                            gc not in cand
                            or gc not in ex
                            or cand[gc].kind == "null"
                            or not _jv_eq(ex[gc], cand[gc])
                        ):
                            all_match = False
                            break
                    if all_match:
                        hit = True
                        break
            if not hit:
                for _inm, eidx in self.indexes.items():
                    if eidx.tbl_name != sch.name or not eidx.is_unique or len(eidx.cols) == 0:
                        continue
                    idx_match: bool = True
                    for ic_n in eidx.cols:
                        if (
                            ic_n not in cand
                            or ic_n not in ex
                            or cand[ic_n].kind == "null"
                            or not _jv_eq(ex[ic_n], cand[ic_n])
                        ):
                            idx_match = False
                            break
                    if idx_match:
                        hit = True
                        break
            if not hit and len(conflict_cols) > 0:
                cc_match: bool = True
                for cc_name in conflict_cols:
                    if (
                        cc_name not in cand
                        or cc_name not in ex
                        or not _jv_eq(ex[cc_name], cand[cc_name])
                    ):
                        cc_match = False
                        break
                if cc_match:
                    hit = True
            if hit:
                return ri
            ri += 1
        return -1

    def _exec_insert(self, toks: list[str], bind: list[str], p_idx: list[int]) -> Cursor:
        n: int = len(toks)
        i: int = 1
        mode: str = "PLAIN"
        if i + 1 < n and toks[i].upper() == "OR":
            mode = toks[i + 1].upper()
            i += 2
        if i >= n or toks[i].upper() != "INTO":
            raise OperationalError("expected INTO")
        i += 1
        tname: str = toks[i]
        i += 1
        if tname not in self.tables:
            raise OperationalError("no such table: " + tname)
        sch: _TableSchema = self.tables[tname]
        ins_cols: list[str] = []
        if i < n and toks[i] == "(":
            i += 1
            while i < n and toks[i] != ")":
                if toks[i] != ",":
                    ins_cols.append(toks[i])
                i += 1
            i += 1
        else:
            ins_cols = list(sch.cols)
        if i >= n or toks[i].upper() != "VALUES":
            raise OperationalError("expected VALUES")
        i += 1
        if i >= n or toks[i] != "(":
            raise OperationalError("expected '(' after VALUES")
        value_tuples: list[list[str]] = []
        while i < n and toks[i] == "(":
            end_tup: int = _find_matching_paren(toks, i)
            if end_tup < 0:
                raise OperationalError("unterminated VALUES tuple")
            value_tuples.append(toks[i + 1 : end_tup])
            i = end_tup + 1
            if i < n and toks[i] == ",":
                i += 1
                continue
            break
        # Optional `ON CONFLICT (cols) DO NOTHING | DO UPDATE SET ...`
        conflict_cols: list[str] = []
        do_nothing: bool = False
        do_update: list[tuple[str, str]] = []
        if i + 1 < n and toks[i].upper() == "ON" and toks[i + 1].upper() == "CONFLICT":
            i += 2
            if i < n and toks[i] == "(":
                i += 1
                while i < n and toks[i] != ")":
                    if toks[i] != ",":
                        conflict_cols.append(toks[i])
                    i += 1
                if i < n and toks[i] == ")":
                    i += 1
            if i + 1 < n and toks[i].upper() == "DO" and toks[i + 1].upper() == "NOTHING":
                do_nothing = True
                i += 2
            elif (
                i + 2 < n
                and toks[i].upper() == "DO"
                and toks[i + 1].upper() == "UPDATE"
                and toks[i + 2].upper() == "SET"
            ):
                i += 3
                while i + 2 < n:
                    if toks[i] == ",":
                        i += 1
                        continue
                    if toks[i + 1] != "=":
                        break
                    do_update.append((toks[i], toks[i + 2]))
                    i += 3
        is_int_pk: bool = len(sch.pk_col) > 0 and _col_type_of(sch, sch.pk_col) == "INTEGER"
        orig_len: int = len(sch.rows)
        orig_next_id: int = sch.next_id
        orig_dirty: bool = self.dirty
        orig_snapshots: list[tuple[int, dict[str, JsonValue], int]] = []
        total_rc: int = 0
        last_id: int = 0
        ti_tup: int = 0
        while ti_tup < len(value_tuples):
            vt: list[str] = value_tuples[ti_tup]
            new_row: dict[str, JsonValue] = {}
            for cn in sch.cols:
                if cn in sch.defaults:
                    new_row[cn] = _jv_clone(sch.defaults[cn])
                else:
                    new_row[cn] = _jv_null()
            ci: int = 0
            vi: int = 0
            while vi < len(vt):
                if vt[vi] == ",":
                    vi += 1
                    continue
                if ci < len(ins_cols):
                    cn2: str = ins_cols[ci]
                    ct2: str = _col_type_of(sch, cn2)
                    new_row[cn2] = _decode_token_val(vt[vi], bind, p_idx, ct2)
                ci += 1
                vi += 1
            assigned_id: int = 0
            if is_int_pk:
                pkv: JsonValue = new_row[sch.pk_col]
                if pkv.kind == "null":
                    assigned_id = sch.next_id
                    sch.next_id += 1
                    new_row[sch.pk_col] = _jv_int(assigned_id)
                else:
                    assigned_id = pkv.int_val
                    if assigned_id >= sch.next_id:
                        sch.next_id = assigned_id + 1
            else:
                assigned_id = sch.next_id
                sch.next_id += 1
            arbiter_idx: int = -1
            if len(conflict_cols) > 0 and (do_nothing or len(do_update) > 0):
                ai_r: int = 0
                while ai_r < len(sch.rows):
                    ex_a: dict[str, JsonValue] = sch.rows[ai_r]
                    all_arb: bool = True
                    for ac_nm in conflict_cols:
                        if (
                            ac_nm not in new_row
                            or ac_nm not in ex_a
                            or new_row[ac_nm].kind == "null"
                            or not _jv_eq(ex_a[ac_nm], new_row[ac_nm])
                        ):
                            all_arb = False
                            break
                    if all_arb:
                        arbiter_idx = ai_r
                        break
                    ai_r += 1
            fallback_cols: list[str] = (
                []
                if (len(conflict_cols) > 0 and (do_nothing or len(do_update) > 0))
                else conflict_cols
            )
            conflict_idx: int = (
                arbiter_idx
                if arbiter_idx >= 0
                else self._find_conflict_in_rows(
                    sch, sch.rows, new_row, -1, fallback_cols
                )
            )
            if conflict_idx >= 0:
                matched_arbiter: bool = arbiter_idx >= 0 or (len(conflict_cols) == 0)
                if mode == "IGNORE" or (do_nothing and matched_arbiter):
                    ti_tup += 1
                    continue
                if len(do_update) > 0 and matched_arbiter:
                    cur_tr: dict[str, JsonValue] = sch.rows[conflict_idx]
                    cand_upd: dict[str, JsonValue] = {}
                    for ek, ev in cur_tr.items():
                        cand_upd[ek] = _jv_clone(ev)
                    cand_rid_u: int = sch.rowids[conflict_idx]
                    for u_col, u_rhs in do_update:
                        if u_rhs.lower().startswith("excluded."):
                            src_c: str = u_rhs[9:]
                            cand_upd[u_col] = (
                                _jv_clone(new_row[src_c]) if src_c in new_row else _jv_null()
                            )
                        else:
                            cand_upd[u_col] = _decode_token_val(
                                u_rhs, bind, p_idx, _col_type_of(sch, u_col)
                            )
                        if is_int_pk and u_col == sch.pk_col and cand_upd[u_col].kind == "int":
                            cand_rid_u = cand_upd[u_col].int_val
                            if cand_rid_u >= sch.next_id:
                                sch.next_id = cand_rid_u + 1
                    if self._find_conflict_in_rows(sch, sch.rows, cand_upd, conflict_idx, []) >= 0:
                        for si_r, srow, srid in orig_snapshots:
                            sch.rows[si_r] = srow
                            sch.rowids[si_r] = srid
                        sch.rows = sch.rows[:orig_len]
                        sch.rowids = sch.rowids[:orig_len]
                        sch.next_id = orig_next_id
                        self.dirty = orig_dirty
                        raise IntegrityError("UNIQUE constraint failed on table " + tname)
                    if conflict_idx < orig_len:
                        orig_snapshots.append(
                            (conflict_idx, cur_tr, sch.rowids[conflict_idx])
                        )
                    sch.rows[conflict_idx] = cand_upd
                    sch.rowids[conflict_idx] = cand_rid_u
                    self.dirty = True
                    total_rc += 1
                    last_id = assigned_id
                    ti_tup += 1
                    continue
                if mode == "REPLACE":
                    if conflict_idx < orig_len:
                        orig_snapshots.append(
                            (conflict_idx, sch.rows[conflict_idx], sch.rowids[conflict_idx])
                        )
                    sch.rows[conflict_idx] = new_row
                    sch.rowids[conflict_idx] = assigned_id
                    self.dirty = True
                    total_rc += 1
                    last_id = assigned_id
                    ti_tup += 1
                    continue
                for si_r2, srow2, srid2 in orig_snapshots:
                    sch.rows[si_r2] = srow2
                    sch.rowids[si_r2] = srid2
                sch.rows = sch.rows[:orig_len]
                sch.rowids = sch.rowids[:orig_len]
                sch.next_id = orig_next_id
                self.dirty = orig_dirty
                raise IntegrityError("UNIQUE constraint failed on table " + tname)
            sch.rowids.append(assigned_id)
            sch.rows.append(new_row)
            self.dirty = True
            total_rc += 1
            last_id = assigned_id
            ti_tup += 1
        return Cursor(None, last_id, total_rc)

    def _bind_param_values(
        self, toks: list[str], start: int, end: int, bind: list[str], p_idx: list[int]
    ) -> list[str]:
        out: list[str] = []
        i: int = start
        while i < end:
            tk: str = toks[i]
            if tk == "?":
                if p_idx[0] >= len(bind):
                    raise OperationalError("missing SQL parameter")
                raw: str = bind[p_idx[0]]
                p_idx[0] = p_idx[0] + 1
                if raw == "__PYFASM_SQL_NULL__":
                    out.append("\x02NULL")
                else:
                    out.append("\x01" + raw)
            else:
                out.append(tk)
            i += 1
        return out

    def _eval_atom_val(
        self, toks: list[str], idx: int, row: dict[str, JsonValue]
    ) -> tuple[JsonValue, int]:
        n: int = len(toks)
        if idx >= n:
            return (_jv_null(), idx)
        tk: str = toks[idx]
        if tk.startswith("\x02"):
            return (_jv_null(), idx + 1)
        if tk.startswith("\x01"):
            jp: JsonValue = _jv_str(tk[1:])
            jp.bool_val = True
            return (jp, idx + 1)
        up: str = tk.upper()
        if tk == "(" and idx + 1 < n and toks[idx + 1].upper() == "SELECT":
            end_p: int = _find_matching_paren(toks, idx)
            if end_p > idx:
                sub_toks: list[str] = toks[idx + 1 : end_p]
                sub_cur: Cursor = self._exec_select_bound(sub_toks, row)
                sub_r: Row | None = sub_cur.fetchone()
                if sub_r is not None and len(sub_r.vals) > 0:
                    return (sub_r.vals[0], end_p + 1)
                return (_jv_null(), end_p + 1)
        if up == "COALESCE" and idx + 1 < n and toks[idx + 1] == "(":
            end_c: int = _find_matching_paren(toks, idx + 1)
            if end_c > idx + 1:
                args_c: list[list[str]] = _split_top_level_commas(toks[idx + 2 : end_c])
                for a_toks in args_c:
                    av: JsonValue = self._eval_expr_val(a_toks, row)
                    if av.kind != "null":
                        return (av, end_c + 1)
                return (_jv_null(), end_c + 1)
        if up == "LOWER" and idx + 1 < n and toks[idx + 1] == "(":
            end_l: int = _find_matching_paren(toks, idx + 1)
            if end_l > idx + 1:
                lv: JsonValue = self._eval_expr_val(toks[idx + 2 : end_l], row)
                return (_jv_str(str(lv).lower()), end_l + 1)
        if up == "ABS" and idx + 1 < n and toks[idx + 1] == "(":
            end_a: int = _find_matching_paren(toks, idx + 1)
            if end_a > idx + 1:
                av2: JsonValue = self._eval_expr_val(toks[idx + 2 : end_a], row)
                fv: float = _jv_to_num_float(av2)
                if fv < 0.0:
                    fv = -fv
                return (_jv_float(fv), end_a + 1)
        if up == "NULL":
            return (_jv_null(), idx + 1)
        if tk.startswith("'"):
            return (_jv_str(tk[1:]), idx + 1)
        if _is_int_text(tk):
            return (_jv_int(_parse_int_safe(tk, 0)), idx + 1)
        if _is_float_text(tk):
            return (_jv_float(float(tk)), idx + 1)
        if tk in row:
            return (row[tk], idx + 1)
        base: str = _strip_qual(tk)
        if base in row:
            return (row[base], idx + 1)
        return (_jv_null(), idx + 1)

    def _eval_expr_val(self, toks: list[str], row: dict[str, JsonValue]) -> JsonValue:
        if len(toks) == 0:
            return _jv_null()
        val, idx = self._eval_atom_val(toks, 0, row)
        while idx < len(toks) and (toks[idx] == "+" or toks[idx] == "-"):
            op: str = toks[idx]
            rhs, nxt = self._eval_atom_val(toks, idx + 1, row)
            lf: float = _jv_to_num_float(val) if val.kind != "null" else 0.0
            rf: float = _jv_to_num_float(rhs) if rhs.kind != "null" else 0.0
            val = _jv_float(lf + rf if op == "+" else lf - rf)
            idx = nxt
        return val

    def _eval_cond_tokens(self, toks: list[str], row: dict[str, JsonValue]) -> bool:
        if len(toks) == 0:
            return True
        res, _ = self._eval_or_expr(toks, 0, row)
        return res

    def _eval_or_expr(
        self, toks: list[str], idx: int, row: dict[str, JsonValue]
    ) -> tuple[bool, int]:
        acc, i = self._eval_and_expr(toks, idx, row)
        while i < len(toks) and toks[i].upper() == "OR":
            rhs, i = self._eval_and_expr(toks, i + 1, row)
            acc = acc or rhs
        return (acc, i)

    def _eval_and_expr(
        self, toks: list[str], idx: int, row: dict[str, JsonValue]
    ) -> tuple[bool, int]:
        acc, i = self._eval_pred(toks, idx, row)
        while i < len(toks) and toks[i].upper() == "AND":
            rhs, i = self._eval_pred(toks, i + 1, row)
            acc = acc and rhs
        return (acc, i)

    def _eval_pred(
        self, toks: list[str], idx: int, row: dict[str, JsonValue]
    ) -> tuple[bool, int]:
        n: int = len(toks)
        if idx >= n:
            return (True, idx)
        if toks[idx] == "(":
            end_p: int = _find_matching_paren(toks, idx)
            if end_p > idx:
                inner_b: bool = self._eval_cond_tokens(toks[idx + 1 : end_p], row)
                return (inner_b, end_p + 1)
        lv, i = self._eval_atom_val(toks, idx, row)
        if i >= n:
            return (lv.kind != "null", i)
        op_tk: str = toks[i]
        op_up: str = op_tk.upper()
        if op_up == "IS":
            if i + 2 < n and toks[i + 1].upper() == "NOT" and toks[i + 2].upper() == "NULL":
                return (lv.kind != "null", i + 3)
            if i + 1 < n and toks[i + 1].upper() == "NULL":
                return (lv.kind == "null", i + 2)
        if op_up == "LIKE":
            rv, j = self._eval_atom_val(toks, i + 1, row)
            return (_like_match(str(lv), str(rv)), j)
        if op_tk in ("=", "!=", "<>", "<", "<=", ">", ">="):
            rv2, j2 = self._eval_atom_val(toks, i + 1, row)
            lv_c: JsonValue = _coerce_bound_for_cmp(lv, rv2)
            rv_c: JsonValue = _coerce_bound_for_cmp(rv2, lv)
            if op_tk == "=":
                return (_jv_eq(lv_c, rv_c), j2)
            if op_tk == "!=" or op_tk == "<>":
                return (not _jv_eq(lv_c, rv_c), j2)
            if lv_c.kind == "null" or rv_c.kind == "null":
                return (False, j2)
            cmp_v: int = _jv_cmp(lv_c, rv_c)
            if op_tk == "<":
                return (cmp_v < 0, j2)
            if op_tk == "<=":
                return (cmp_v <= 0, j2)
            if op_tk == ">":
                return (cmp_v > 0, j2)
            return (cmp_v >= 0, j2)
        return (lv.kind != "null", i)

    def _merge_row(
        self,
        base_map: dict[str, JsonValue],
        alias: str,
        src: dict[str, JsonValue],
        is_primary: bool,
    ) -> dict[str, JsonValue]:
        out: dict[str, JsonValue] = {}
        for bk, bv in base_map.items():
            out[bk] = bv
        for sk, sv in src.items():
            out[alias + "." + sk] = sv
            if is_primary:
                out[sk] = sv
        return out

    def _exec_select(self, toks: list[str], bind: list[str], p_idx: list[int]) -> Cursor:
        bound_toks: list[str] = self._bind_param_values(toks, 0, len(toks), bind, p_idx)
        empty_outer: dict[str, JsonValue] = {}
        return self._exec_select_bound(bound_toks, empty_outer)

    def _eval_agg_item(
        self, item_toks: list[str], bucket: list[dict[str, JsonValue]]
    ) -> tuple[str, JsonValue]:
        alias: str = ""
        expr_toks: list[str] = item_toks
        if len(item_toks) >= 3 and item_toks[len(item_toks) - 2].upper() == "AS":
            alias = item_toks[len(item_toks) - 1]
            expr_toks = item_toks[: len(item_toks) - 2]
        if len(alias) == 0:
            alias = _strip_qual(expr_toks[0]) if len(expr_toks) == 1 else " ".join(expr_toks)
        if len(expr_toks) >= 1 and expr_toks[0].upper() == "COUNT":
            if len(expr_toks) >= 4 and expr_toks[1] == "(" and expr_toks[2] != "*":
                end_c: int = _find_matching_paren(expr_toks, 1)
                if end_c > 2:
                    arg_c: list[str] = expr_toks[2:end_c]
                    cnt_nn: int = 0
                    for br_c in bucket:
                        cv_c: JsonValue = self._eval_expr_val(arg_c, br_c)
                        if cv_c.kind != "null":
                            cnt_nn += 1
                    return (alias, _jv_int(cnt_nn))
            return (alias, _jv_int(len(bucket)))
        if (
            len(expr_toks) >= 3
            and expr_toks[0].upper() == "SUM"
            and expr_toks[1] == "("
        ):
            end_s: int = _find_matching_paren(expr_toks, 1)
            if end_s > 2:
                arg_s: list[str] = expr_toks[2:end_s]
                total_i: int = 0
                total_f: float = 0.0
                has_float: bool = False
                any_val: bool = False
                for br in bucket:
                    bv: JsonValue = self._eval_expr_val(arg_s, br)
                    if bv.kind == "int":
                        total_i += bv.int_val
                        total_f += float(bv.int_val)
                        any_val = True
                    elif bv.kind == "float":
                        total_f += bv.as_float()
                        has_float = True
                        any_val = True
                if not any_val:
                    return (alias, _jv_null())
                if has_float:
                    return (alias, _jv_float(total_f))
                return (alias, _jv_int(total_i))
        if (
            len(expr_toks) >= 5
            and expr_toks[0].upper() == "COALESCE"
            and expr_toks[1] == "("
        ):
            end_co: int = _find_matching_paren(expr_toks, 1)
            if end_co > 2:
                args_co: list[list[str]] = _split_top_level_commas(expr_toks[2:end_co])
                if len(args_co) >= 2 and len(args_co[0]) >= 3 and args_co[0][0].upper() == "SUM":
                    _al, sv = self._eval_agg_item(args_co[0], bucket)
                    if sv.kind != "null":
                        return (alias, sv)
                    fb: JsonValue = (
                        self._eval_expr_val(args_co[1], bucket[0])
                        if len(bucket) > 0
                        else self._eval_expr_val(args_co[1], {})
                    )
                    return (alias, fb)
        if len(bucket) > 0:
            return (alias, self._eval_expr_val(expr_toks, bucket[0]))
        return (alias, _jv_null())

    def _is_agg_expr(self, expr_toks: list[str]) -> bool:
        depth: int = 0
        i: int = 0
        while i < len(expr_toks):
            tk: str = expr_toks[i]
            up: str = tk.upper()
            if tk == "(":
                depth += 1
            elif tk == ")":
                depth -= 1
            elif up == "SELECT":
                # Skip correlated scalar subqueries — those are per-row, not outer aggregates.
                return False
            elif (up == "COUNT" or up == "SUM") and (
                depth == 0 or (i >= 2 and expr_toks[0].upper() == "COALESCE")
            ):
                return True
            i += 1
        return False

    def _exec_select_bound(
        self, toks: list[str], outer_row: dict[str, JsonValue]
    ) -> Cursor:
        n: int = len(toks)
        from_idx: int = -1
        depth: int = 0
        i: int = 1
        while i < n:
            if toks[i] == "(":
                depth += 1
            elif toks[i] == ")":
                depth -= 1
            elif depth == 0 and toks[i].upper() == "FROM":
                from_idx = i
                break
            i += 1
        if from_idx < 0 or from_idx + 1 >= n:
            raise OperationalError("SELECT missing FROM")
        sel_toks: list[str] = toks[1:from_idx]
        cur_i: int = from_idx + 1
        tname: str = toks[cur_i]
        cur_i += 1
        tlow: str = tname.lower()
        sch: _TableSchema = _TableSchema(tname)
        if tlow == "sqlite_master" or tlow == "sqlite_schema":
            sch.cols = ["type", "name", "tbl_name", "rootpage", "sql"]
            sch.types = ["TEXT", "TEXT", "TEXT", "INTEGER", "TEXT"]
            rp_seq: int = 2
            has_seq: bool = False
            for mtname, msch in self.tables.items():
                mr: dict[str, JsonValue] = {}
                mr["type"] = _jv_str("table")
                mr["name"] = _jv_str(mtname)
                mr["tbl_name"] = _jv_str(mtname)
                mr["rootpage"] = _jv_int(rp_seq)
                mr["sql"] = _jv_str(msch.raw_sql)
                sch.rows.append(mr)
                rp_seq += 1
                if msch.autoinc and len(msch.rows) > 0:
                    has_seq = True
                for aidx in msch.auto_indexes:
                    ar: dict[str, JsonValue] = {}
                    ar["type"] = _jv_str("index")
                    ar["name"] = _jv_str(aidx.name)
                    ar["tbl_name"] = _jv_str(mtname)
                    ar["rootpage"] = _jv_int(rp_seq)
                    ar["sql"] = _jv_null()
                    sch.rows.append(ar)
                    rp_seq += 1
            if has_seq:
                sqr: dict[str, JsonValue] = {}
                sqr["type"] = _jv_str("table")
                sqr["name"] = _jv_str("sqlite_sequence")
                sqr["tbl_name"] = _jv_str("sqlite_sequence")
                sqr["rootpage"] = _jv_int(rp_seq)
                sqr["sql"] = _jv_str("CREATE TABLE sqlite_sequence(name,seq)")
                sch.rows.append(sqr)
                rp_seq += 1
            for _ein, eidx in self.indexes.items():
                er: dict[str, JsonValue] = {}
                er["type"] = _jv_str("index")
                er["name"] = _jv_str(eidx.name)
                er["tbl_name"] = _jv_str(eidx.tbl_name)
                er["rootpage"] = _jv_int(rp_seq)
                er["sql"] = _jv_str(eidx.sql)
                sch.rows.append(er)
                rp_seq += 1
        elif tname not in self.tables:
            raise OperationalError("no such table: " + tname)
        else:
            sch = self.tables[tname]
        p_alias: str = tname
        if cur_i < n and not _is_sql_clause_kw(toks[cur_i].upper()):
            if toks[cur_i].upper() == "AS" and cur_i + 1 < n:
                p_alias = toks[cur_i + 1]
                cur_i += 2
            else:
                p_alias = toks[cur_i]
                cur_i += 1
        rows: list[dict[str, JsonValue]] = []
        for pr in sch.rows:
            rows.append(self._merge_row(outer_row, p_alias, pr, True))
        # Parse optional JOIN / LEFT JOIN / INNER JOIN clauses.
        while cur_i < n:
            j_up: str = toks[cur_i].upper()
            is_left: bool = False
            if j_up == "LEFT" and cur_i + 1 < n and toks[cur_i + 1].upper() == "JOIN":
                is_left = True
                cur_i += 2
            elif j_up == "INNER" and cur_i + 1 < n and toks[cur_i + 1].upper() == "JOIN":
                cur_i += 2
            elif j_up == "JOIN":
                cur_i += 1
            else:
                break
            if cur_i >= n:
                break
            jt_name: str = toks[cur_i]
            cur_i += 1
            if jt_name not in self.tables:
                raise OperationalError("no such table: " + jt_name)
            j_sch: _TableSchema = self.tables[jt_name]
            j_alias: str = jt_name
            if cur_i < n and not _is_sql_clause_kw(toks[cur_i].upper()):
                if toks[cur_i].upper() == "AS" and cur_i + 1 < n:
                    j_alias = toks[cur_i + 1]
                    cur_i += 2
                else:
                    j_alias = toks[cur_i]
                    cur_i += 1
            on_toks: list[str] = []
            if cur_i < n and toks[cur_i].upper() == "ON":
                cur_i += 1
                od: int = 0
                while cur_i < n:
                    tk_o: str = toks[cur_i]
                    if tk_o == "(":
                        od += 1
                    elif tk_o == ")":
                        od -= 1
                    elif od == 0 and _is_sql_clause_kw(tk_o.upper()):
                        break
                    on_toks.append(tk_o)
                    cur_i += 1
            joined: list[dict[str, JsonValue]] = []
            for lr in rows:
                matched_any: bool = False
                for rr in j_sch.rows:
                    cand: dict[str, JsonValue] = self._merge_row(lr, j_alias, rr, False)
                    if self._eval_cond_tokens(on_toks, cand):
                        joined.append(cand)
                        matched_any = True
                if is_left and not matched_any:
                    null_r: dict[str, JsonValue] = {}
                    for jcol in j_sch.cols:
                        null_r[jcol] = _jv_null()
                    joined.append(self._merge_row(lr, j_alias, null_r, False))
            rows = joined
        # Parse optional WHERE
        where_toks: list[str] = []
        if cur_i < n and toks[cur_i].upper() == "WHERE":
            cur_i += 1
            wd: int = 0
            while cur_i < n:
                tk_w: str = toks[cur_i]
                if tk_w == "(":
                    wd += 1
                elif tk_w == ")":
                    wd -= 1
                elif wd == 0 and (
                    tk_w.upper() == "GROUP" or tk_w.upper() == "ORDER" or tk_w.upper() == "LIMIT"
                ):
                    break
                where_toks.append(tk_w)
                cur_i += 1
        # Parse optional GROUP BY
        group_cols: list[str] = []
        if cur_i + 1 < n and toks[cur_i].upper() == "GROUP" and toks[cur_i + 1].upper() == "BY":
            cur_i += 2
            while cur_i < n and toks[cur_i].upper() != "ORDER" and toks[cur_i].upper() != "LIMIT":
                if toks[cur_i] != ",":
                    group_cols.append(toks[cur_i])
                cur_i += 1
        # Parse optional ORDER BY
        order_cols: list[tuple[str, bool]] = []
        if cur_i + 1 < n and toks[cur_i].upper() == "ORDER" and toks[cur_i + 1].upper() == "BY":
            cur_i += 2
            while cur_i < n and toks[cur_i].upper() != "LIMIT":
                if toks[cur_i] == ",":
                    cur_i += 1
                    continue
                oc: str = toks[cur_i]
                desc: bool = False
                if cur_i + 1 < n and toks[cur_i + 1].upper() == "DESC":
                    desc = True
                    cur_i += 1
                elif cur_i + 1 < n and toks[cur_i + 1].upper() == "ASC":
                    cur_i += 1
                order_cols.append((oc, desc))
                cur_i += 1
        limit_n: int = -1
        if cur_i + 1 < n and toks[cur_i].upper() == "LIMIT":
            lv_lim, _ = self._eval_atom_val(toks, cur_i + 1, {})
            limit_n = (
                lv_lim.int_val
                if lv_lim.kind == "int"
                else _parse_int_safe(lv_lim.str_val, -1)
            )
        matched: list[dict[str, JsonValue]] = []
        for r_w in rows:
            if len(where_toks) == 0 or self._eval_cond_tokens(where_toks, r_w):
                matched.append(r_w)
        sel_items: list[list[str]] = _split_top_level_commas(sel_toks)
        has_agg: bool = len(group_cols) > 0
        if not has_agg:
            for si_t in sel_items:
                if self._is_agg_expr(si_t):
                    has_agg = True
                    break
        out_dicts: list[dict[str, JsonValue]] = []
        out_cols: list[str] = []
        if has_agg:
            buckets: list[list[dict[str, JsonValue]]] = []
            if len(group_cols) > 0:
                bucket_map: dict[str, int] = {}
                for mr in matched:
                    k_parts: list[str] = []
                    for gc in group_cols:
                        gv: JsonValue = _row_get(mr, gc)
                        k_parts.append(gv.kind + ":" + str(gv))
                    gk: str = "\x1f".join(k_parts)
                    if gk in bucket_map:
                        buckets[bucket_map[gk]].append(mr)
                    else:
                        bucket_map[gk] = len(buckets)
                        buckets.append([mr])
            else:
                buckets.append(matched)
            for bkt in buckets:
                rd: dict[str, JsonValue] = {}
                cur_cols: list[str] = []
                for it_t in sel_items:
                    cname, cval = self._eval_agg_item(it_t, bkt)
                    rd[cname] = cval
                    cur_cols.append(cname)
                if len(out_cols) == 0:
                    out_cols = cur_cols
                out_dicts.append(rd)
        else:
            for mr2 in matched:
                rd2: dict[str, JsonValue] = {}
                cur_cols2: list[str] = []
                for it2 in sel_items:
                    if len(it2) == 1 and (it2[0] == "*" or it2[0].endswith(".*")):
                        for pc in sch.cols:
                            rd2[pc] = mr2[pc] if pc in mr2 else _jv_null()
                            cur_cols2.append(pc)
                    else:
                        al2: str = ""
                        et2: list[str] = it2
                        if len(it2) >= 3 and it2[len(it2) - 2].upper() == "AS":
                            al2 = it2[len(it2) - 1]
                            et2 = it2[: len(it2) - 2]
                        if len(al2) == 0:
                            al2 = _strip_qual(et2[0]) if len(et2) == 1 else " ".join(et2)
                        val2: JsonValue = self._eval_expr_val(et2, mr2)
                        rd2[al2] = val2
                        for raw_t in et2:
                            if "." in raw_t and raw_t in mr2 and raw_t not in rd2:
                                rd2[raw_t] = mr2[raw_t]
                        cur_cols2.append(al2)
                if len(out_cols) == 0:
                    out_cols = cur_cols2
                out_dicts.append(rd2)
        if len(order_cols) > 0:
            si: int = 1
            while si < len(out_dicts):
                cur_r: dict[str, JsonValue] = out_dicts[si]
                sj: int = si - 1
                while sj >= 0:
                    prev_r: dict[str, JsonValue] = out_dicts[sj]
                    swap: bool = False
                    for oc, desc in order_cols:
                        pv: JsonValue = _row_get(prev_r, oc)
                        cv: JsonValue = _row_get(cur_r, oc)
                        cmp_v: int = _jv_cmp(pv, cv)
                        if cmp_v != 0:
                            swap = (cmp_v < 0) if desc else (cmp_v > 0)
                            break
                    if not swap:
                        break
                    out_dicts[sj + 1] = prev_r
                    sj -= 1
                out_dicts[sj + 1] = cur_r
                si += 1
        if limit_n >= 0 and len(out_dicts) > limit_n:
            out_dicts = out_dicts[:limit_n]
        out_rows: list[Row] = []
        for od_r in out_dicts:
            rv_list: list[JsonValue] = []
            for oc2 in out_cols:
                rv_list.append(od_r[oc2] if oc2 in od_r else _jv_null())
            out_rows.append(Row(list(out_cols), rv_list))
        return Cursor(out_rows, 0, len(out_rows))

    def _exec_update(self, toks: list[str], bind: list[str], p_idx: list[int]) -> Cursor:
        n: int = len(toks)
        if n < 4 or toks[2].upper() != "SET":
            raise OperationalError("malformed UPDATE")
        tname: str = toks[1]
        if tname not in self.tables:
            raise OperationalError("no such table: " + tname)
        sch: _TableSchema = self.tables[tname]
        i: int = 3
        assigns: list[tuple[str, JsonValue]] = []
        inc_assigns: list[tuple[str, int]] = []
        while i < n and toks[i].upper() != "WHERE":
            if toks[i] == ",":
                i += 1
                continue
            if i + 2 >= n or toks[i + 1] != "=":
                break
            col: str = toks[i]
            if (
                i + 4 < n
                and toks[i + 2] == col
                and (toks[i + 3] == "+" or toks[i + 3] == "-")
            ):
                dv: JsonValue = _decode_token_val(toks[i + 4], bind, p_idx, "INTEGER")
                delta: int = dv.int_val if toks[i + 3] == "+" else -dv.int_val
                inc_assigns.append((col, delta))
                i += 5
                continue
            val: JsonValue = _decode_token_val(toks[i + 2], bind, p_idx, _col_type_of(sch, col))
            assigns.append((col, val))
            i += 3
        where_toks: list[str] = []
        if i < n and toks[i].upper() == "WHERE":
            where_toks = self._bind_param_values(toks, i + 1, n, bind, p_idx)
        is_int_pk_u: bool = len(sch.pk_col) > 0 and _col_type_of(sch, sch.pk_col) == "INTEGER"
        staged_rows: list[dict[str, JsonValue]] = list(sch.rows)
        staged_rids: list[int] = list(sch.rowids)
        touched_idxs: list[int] = []
        new_next_id: int = sch.next_id
        ui_r: int = 0
        while ui_r < len(sch.rows):
            r: dict[str, JsonValue] = sch.rows[ui_r]
            if len(where_toks) == 0 or self._eval_cond_tokens(where_toks, r):
                cand_r: dict[str, JsonValue] = {}
                for rk_u, rv_u in r.items():
                    cand_r[rk_u] = _jv_clone(rv_u)
                cand_rid: int = sch.rowids[ui_r]
                for ac, av in assigns:
                    cand_r[ac] = _jv_clone(av)
                    if is_int_pk_u and ac == sch.pk_col and av.kind == "int":
                        cand_rid = av.int_val
                        if av.int_val >= new_next_id:
                            new_next_id = av.int_val + 1
                for ic, idelta in inc_assigns:
                    cur_v: int = (
                        cand_r[ic].int_val if (ic in cand_r and cand_r[ic].kind == "int") else 0
                    )
                    nv: int = cur_v + idelta
                    cand_r[ic] = _jv_int(nv)
                    if is_int_pk_u and ic == sch.pk_col:
                        cand_rid = nv
                        if nv >= new_next_id:
                            new_next_id = nv + 1
                staged_rows[ui_r] = cand_r
                staged_rids[ui_r] = cand_rid
                touched_idxs.append(ui_r)
            ui_r += 1
        for ti_u in touched_idxs:
            if self._find_conflict_in_rows(sch, staged_rows, staged_rows[ti_u], ti_u, []) >= 0:
                raise IntegrityError("UNIQUE constraint failed on table " + tname)
        updated: int = len(touched_idxs)
        if updated > 0:
            sch.rows = staged_rows
            sch.rowids = staged_rids
            sch.next_id = new_next_id
            self.dirty = True
        return Cursor(None, 0, updated)

    def _exec_delete(self, toks: list[str], bind: list[str], p_idx: list[int]) -> Cursor:
        n: int = len(toks)
        if n < 3 or toks[1].upper() != "FROM":
            raise OperationalError("malformed DELETE")
        tname: str = toks[2]
        if tname not in self.tables:
            raise OperationalError("no such table: " + tname)
        sch: _TableSchema = self.tables[tname]
        where_toks: list[str] = []
        if n > 3 and toks[3].upper() == "WHERE":
            where_toks = self._bind_param_values(toks, 4, n, bind, p_idx)
        kept: list[dict[str, JsonValue]] = []
        kept_rids: list[int] = []
        deleted: int = 0
        di_r: int = 0
        while di_r < len(sch.rows):
            r: dict[str, JsonValue] = sch.rows[di_r]
            if len(where_toks) == 0 or self._eval_cond_tokens(where_toks, r):
                deleted += 1
            else:
                kept.append(r)
                kept_rids.append(sch.rowids[di_r])
            di_r += 1
        if deleted > 0:
            sch.rows = kept
            sch.rowids = kept_rids
            self.dirty = True
        return Cursor(None, 0, deleted)


def _row_at(row: Row | None, idx: int) -> JsonValue:
    if row is None:
        return _jv_null()
    return row.at(idx)


def connect(database: str, timeout: float = 5.0, check_same_thread: bool = True) -> Connection:
    _cst: bool = check_same_thread
    return Connection(database, timeout)
