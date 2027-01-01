"""Pure-FASM compiled `json` module (RFC 8259 recursive-descent parser & serializer)."""

from __future__ import annotations

from typing import TextIO

from _pyfasmc_native import bytes_from_list


class JSONDecodeError(ValueError):
    """Exception marker for `json.JSONDecodeError` (subclass of `ValueError` in Python)."""

    msg: str
    doc: str
    pos: int

    def __init__(self, msg: str = "JSON decode error", doc: str = "", pos: int = 0) -> None:
        self.msg = msg
        self.doc = doc
        self.pos = pos


def _chr_codepoint(cp: int) -> str:
    if cp < 0 or cp > 1114111 or (55296 <= cp <= 57343):
        return "\ufffd"
    if cp < 128:
        return bytes_from_list([cp]).decode("utf-8")
    if cp < 2048:
        return bytes_from_list([192 | (cp >> 6), 128 | (cp & 63)]).decode("utf-8")
    if cp < 65536:
        return bytes_from_list(
            [224 | (cp >> 12), 128 | ((cp >> 6) & 63), 128 | (cp & 63)]
        ).decode("utf-8")
    return bytes_from_list(
        [
            240 | (cp >> 18),
            128 | ((cp >> 12) & 63),
            128 | ((cp >> 6) & 63),
            128 | (cp & 63),
        ]
    ).decode("utf-8")


def _parse_hex4(src: str, pos: int) -> int:
    if pos + 4 > len(src):
        raise JSONDecodeError("Truncated \\uXXXX escape", src, pos)
    digits: str = "0123456789abcdef"
    val: int = 0
    k: int = 0
    while k < 4:
        d: int = digits.find(src[pos + k].lower())
        if d < 0:
            raise JSONDecodeError("Invalid hex digit in \\uXXXX escape", src, pos + k)
        val = (val << 4) | d
        k += 1
    return val


class JsonValue:
    """Typed JSON DOM node with kind in {'null','bool','int','float','str','array','object'}."""

    kind: str
    str_val: str
    int_val: int
    float_val: float
    bool_val: bool
    bytes_val: bytes
    arr_val: list[JsonValue]
    obj_val: dict[str, JsonValue]

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.str_val = ""
        self.int_val = 0
        self.float_val = 0.0
        self.bool_val = False
        self.bytes_val = b""
        self.arr_val = []
        self.obj_val = {}

    def as_bytes(self) -> bytes:
        return self.bytes_val

    def as_str(self) -> str:
        return self.str_val

    def as_int(self) -> int:
        return self.int_val

    def as_float(self) -> float:
        if self.kind == "int":
            return float(self.int_val)
        return self.float_val

    def to_float(self) -> float:
        if self.kind == "float":
            return self.float_val
        if self.kind == "int":
            return float(self.int_val)
        if self.kind == "bool":
            return 1.0 if self.bool_val else 0.0
        if self.kind == "str":
            return _parse_float_strict(self.str_val)
        raise TypeError("float() argument must be a string or a real number")

    def as_bool(self) -> bool:
        return self.bool_val

    def at(self, idx: int) -> JsonValue:
        return self.arr_val[idx]

    def get(self, key: str) -> JsonValue:
        if key in self.obj_val:
            return self.obj_val[key]
        return JsonValue("null")

    def get_int(self, key: str, default: int) -> int:
        if key in self.obj_val:
            return self.obj_val[key].as_int()
        return default

    def get_str(self, key: str, default: str) -> str:
        if key in self.obj_val:
            return self.obj_val[key].as_str()
        return default

    def get_float(self, key: str, default: float) -> float:
        if key in self.obj_val:
            return self.obj_val[key].as_float()
        return default

    def get_bool(self, key: str, default: bool) -> bool:
        if key in self.obj_val:
            return self.obj_val[key].as_bool()
        return default

    def get_obj(self, key: str) -> JsonValue:
        if key in self.obj_val:
            return self.obj_val[key]
        return JsonValue("object")

    def has_key(self, key: str) -> bool:
        return key in self.obj_val

    def keys(self) -> list[str]:
        return [k for k in self.obj_val]

    def values(self) -> list[JsonValue]:
        return [v for v in self.obj_val.values()]

    def items(self) -> list[tuple[str, JsonValue]]:
        return [(k, v) for k, v in self.obj_val.items()]

    def __bool__(self) -> bool:
        if self.kind == "null":
            return False
        if self.kind == "bool":
            return self.bool_val
        if self.kind == "int":
            return self.int_val != 0
        if self.kind == "float":
            return self.float_val != 0.0
        if self.kind == "str":
            return len(self.str_val) > 0
        if self.kind == "bytes":
            return len(self.bytes_val) > 0
        if self.kind == "array":
            return len(self.arr_val) > 0
        if self.kind == "object":
            return len(self.obj_val) > 0
        return False

    def __len__(self) -> int:
        if self.kind == "array":
            return len(self.arr_val)
        if self.kind == "object":
            return len(self.obj_val)
        if self.kind == "bytes":
            return len(self.bytes_val)
        return len(self.str_val)

    def __str__(self) -> str:
        if self.kind == "str":
            return self.str_val
        if self.kind == "bytes":
            return self.bytes_val.hex()
        if self.kind == "int":
            return str(self.int_val)
        if self.kind == "float":
            return str(self.float_val)
        if self.kind == "bool":
            return "True" if self.bool_val else "False"
        if self.kind == "null":
            return "None"
        return dumps_value(self)

    def __getitem__(self, key: str) -> JsonValue:
        return self.obj_val[key]

    def __setitem__(self, key: str, value: JsonValue) -> None:
        self.obj_val[key] = value

    def __delitem__(self, key: str) -> None:
        del self.obj_val[key]


class _Parser:
    src: str
    pos: int
    length: int

    def __init__(self, src: str) -> None:
        self.src = src
        self.pos = 0
        self.length = len(src)

    def skip_ws(self) -> None:
        while self.pos < self.length:
            ch: str = self.src[self.pos]
            if ch == " " or ch == "\t" or ch == "\n" or ch == "\r":
                self.pos += 1
            else:
                return

    def parse_str(self) -> str:
        if self.pos >= self.length or self.src[self.pos] != '"':
            raise JSONDecodeError("Expected '\"'", self.src, self.pos)
        self.pos += 1
        parts: list[str] = []
        while self.pos < self.length:
            ch: str = self.src[self.pos]
            self.pos += 1
            if ch == '"':
                return "".join(parts)
            if ch == "\\":
                if self.pos >= self.length:
                    raise JSONDecodeError("Unterminated escape", self.src, self.pos)
                esc: str = self.src[self.pos]
                self.pos += 1
                if esc == '"':
                    parts.append('"')
                elif esc == "\\":
                    parts.append("\\")
                elif esc == "/":
                    parts.append("/")
                elif esc == "n":
                    parts.append("\n")
                elif esc == "r":
                    parts.append("\r")
                elif esc == "t":
                    parts.append("\t")
                elif esc == "b":
                    parts.append("\b")
                elif esc == "f":
                    parts.append("\f")
                elif esc == "u":
                    cp: int = _parse_hex4(self.src, self.pos)
                    self.pos += 4
                    if 55296 <= cp <= 56319:
                        if (
                            self.pos + 6 <= self.length
                            and self.src[self.pos] == "\\"
                            and self.src[self.pos + 1] == "u"
                        ):
                            low_cp: int = _parse_hex4(self.src, self.pos + 2)
                            if 56320 <= low_cp <= 57343:
                                cp = 65536 + ((cp - 55296) << 10) + (low_cp - 56320)
                                self.pos += 6
                            else:
                                cp = 65533
                        else:
                            cp = 65533
                    elif 56320 <= cp <= 57343:
                        cp = 65533
                    parts.append(_chr_codepoint(cp))
                else:
                    raise JSONDecodeError("Unsupported JSON escape", self.src, self.pos)
            else:
                if ord(ch) < 32:
                    raise JSONDecodeError(
                        "Invalid control character in JSON string", self.src, self.pos - 1
                    )
                parts.append(ch)
        raise JSONDecodeError("Unterminated JSON string", self.src, self.pos)

    def parse_number(self) -> JsonValue:
        start: int = self.pos
        is_float: bool = False
        if self.pos < self.length and self.src[self.pos] == "-":
            self.pos += 1
        if self.pos >= self.length:
            raise JSONDecodeError("Expected digit in JSON number", self.src, self.pos)
        d0: str = self.src[self.pos]
        if d0 == "0":
            self.pos += 1
            if self.pos < self.length and "0" <= self.src[self.pos] <= "9":
                raise JSONDecodeError(
                    "Leading zeros are not allowed in JSON numbers", self.src, self.pos
                )
        elif "1" <= d0 <= "9":
            self.pos += 1
            while self.pos < self.length and "0" <= self.src[self.pos] <= "9":
                self.pos += 1
        else:
            raise JSONDecodeError("Invalid JSON number", self.src, self.pos)
        if self.pos < self.length and self.src[self.pos] == ".":
            is_float = True
            self.pos += 1
            if self.pos >= self.length or not ("0" <= self.src[self.pos] <= "9"):
                raise JSONDecodeError(
                    "Expected digit after decimal point in JSON number", self.src, self.pos
                )
            while self.pos < self.length and "0" <= self.src[self.pos] <= "9":
                self.pos += 1
        if self.pos < self.length and (self.src[self.pos] == "e" or self.src[self.pos] == "E"):
            is_float = True
            self.pos += 1
            if self.pos < self.length and (self.src[self.pos] == "+" or self.src[self.pos] == "-"):
                self.pos += 1
            if self.pos >= self.length or not ("0" <= self.src[self.pos] <= "9"):
                raise JSONDecodeError(
                    "Expected digit in exponent of JSON number", self.src, self.pos
                )
            while self.pos < self.length and "0" <= self.src[self.pos] <= "9":
                self.pos += 1
        token: str = self.src[start : self.pos]
        if not is_float:
            node: JsonValue = JsonValue("int")
            node.int_val = int(token)
            node.float_val = float(node.int_val)
            return node
        node = JsonValue("float")
        node.float_val = _parse_float(token)
        return node

    def parse_value(self) -> JsonValue:
        self.skip_ws()
        if self.pos >= self.length:
            raise JSONDecodeError("Unexpected end of JSON", self.src, self.pos)
        ch: str = self.src[self.pos]
        if ch == '"':
            snode: JsonValue = JsonValue("str")
            snode.str_val = self.parse_str()
            return snode
        if ch == "{":
            self.pos += 1
            onode: JsonValue = JsonValue("object")
            self.skip_ws()
            if self.pos < self.length and self.src[self.pos] == "}":
                self.pos += 1
                return onode
            while True:
                self.skip_ws()
                key: str = self.parse_str()
                self.skip_ws()
                if self.pos >= self.length or self.src[self.pos] != ":":
                    raise JSONDecodeError("Expected ':' in JSON object", self.src, self.pos)
                self.pos += 1
                onode.obj_val[key] = self.parse_value()
                self.skip_ws()
                if self.pos >= self.length:
                    raise JSONDecodeError("Unterminated JSON object", self.src, self.pos)
                sep: str = self.src[self.pos]
                if sep == ",":
                    self.pos += 1
                    continue
                if sep == "}":
                    self.pos += 1
                    return onode
                raise JSONDecodeError("Expected ',' or '}' in JSON object", self.src, self.pos)
        if ch == "[":
            self.pos += 1
            anode: JsonValue = JsonValue("array")
            self.skip_ws()
            if self.pos < self.length and self.src[self.pos] == "]":
                self.pos += 1
                return anode
            while True:
                anode.arr_val.append(self.parse_value())
                self.skip_ws()
                if self.pos >= self.length:
                    raise JSONDecodeError("Unterminated JSON array", self.src, self.pos)
                sep = self.src[self.pos]
                if sep == ",":
                    self.pos += 1
                    continue
                if sep == "]":
                    self.pos += 1
                    return anode
                raise JSONDecodeError("Expected ',' or ']' in JSON array", self.src, self.pos)
        if ch == "t" and self.src[self.pos : self.pos + 4] == "true":
            self.pos += 4
            bnode: JsonValue = JsonValue("bool")
            bnode.bool_val = True
            return bnode
        if ch == "f" and self.src[self.pos : self.pos + 5] == "false":
            self.pos += 5
            return JsonValue("bool")
        if ch == "n" and self.src[self.pos : self.pos + 4] == "null":
            self.pos += 4
            return JsonValue("null")
        if ch == "-" or ("0" <= ch <= "9"):
            return self.parse_number()
        raise JSONDecodeError("Invalid JSON value", self.src, self.pos)


def _parse_float(tok: str) -> float:
    exp_idx: int = tok.find("e")
    if exp_idx < 0:
        exp_idx = tok.find("E")
    exp_val: int = 0
    mant_tok: str = tok
    if exp_idx >= 0:
        mant_tok = tok[:exp_idx]
        exp_val = int(tok[exp_idx + 1 :])
    dot: int = mant_tok.find(".")
    val: float = 0.0
    if dot < 0:
        val = float(int(mant_tok))
    else:
        int_s: str = mant_tok[:dot]
        frac_s: str = mant_tok[dot + 1 :]
        neg: bool = int_s.startswith("-")
        if neg:
            int_s = int_s[1:]
        whole: float = float(int(int_s)) if len(int_s) > 0 else 0.0
        frac: float = 0.0
        scale: float = 1.0
        for ch in frac_s:
            if "0" <= ch <= "9":
                scale *= 10.0
                frac = frac * 10.0 + float(int(ch))
            else:
                break
        val = whole + frac / scale
        if neg:
            val = -val
    if exp_val > 0:
        p: int = 0
        while p < exp_val:
            val *= 10.0
            p += 1
    elif exp_val < 0:
        p = 0
        limit: int = -exp_val
        while p < limit:
            val /= 10.0
            p += 1
    return val


def _parse_float_strict(raw: str) -> float:
    tok: str = raw.strip()
    if len(tok) == 0:
        raise ValueError("could not convert string to float")
    low: str = tok.lower()
    if low == "inf" or low == "+inf" or low == "infinity" or low == "+infinity":
        return float("inf")
    if low == "-inf" or low == "-infinity":
        return float("-inf")
    if low == "nan" or low == "+nan" or low == "-nan":
        return float("nan")
    i: int = 0
    n: int = len(tok)
    if tok[i] == "+" or tok[i] == "-":
        i += 1
    int_digits: int = 0
    while i < n and "0" <= tok[i] <= "9":
        int_digits += 1
        i += 1
    frac_digits: int = 0
    if i < n and tok[i] == ".":
        i += 1
        while i < n and "0" <= tok[i] <= "9":
            frac_digits += 1
            i += 1
    if int_digits == 0 and frac_digits == 0:
        raise ValueError("could not convert string to float")
    if i < n and (tok[i] == "e" or tok[i] == "E"):
        i += 1
        if i < n and (tok[i] == "+" or tok[i] == "-"):
            i += 1
        exp_digits: int = 0
        while i < n and "0" <= tok[i] <= "9":
            exp_digits += 1
            i += 1
        if exp_digits == 0:
            raise ValueError("could not convert string to float")
    if i != n:
        raise ValueError("could not convert string to float")
    return _parse_float(tok[1:] if tok[0] == "+" else tok)


def loads(text: str) -> JsonValue:
    parser: _Parser = _Parser(text)
    val: JsonValue = parser.parse_value()
    parser.skip_ws()
    if parser.pos != parser.length:
        raise JSONDecodeError("Trailing data in JSON", text, parser.pos)
    return val


def dumps_str(s: str) -> str:
    hex_d: str = "0123456789abcdef"
    bs: bytes = s.encode("utf-8")
    out: list[int] = [34]
    n: int = len(bs)
    i: int = 0
    while i < n:
        b: int = bs[i]
        if b == 92:
            out.append(92)
            out.append(92)
        elif b == 34:
            out.append(92)
            out.append(34)
        elif b == 8:
            out.append(92)
            out.append(98)
        elif b == 12:
            out.append(92)
            out.append(102)
        elif b == 10:
            out.append(92)
            out.append(110)
        elif b == 13:
            out.append(92)
            out.append(114)
        elif b == 9:
            out.append(92)
            out.append(116)
        elif b < 32:
            out.append(92)
            out.append(117)
            out.append(48)
            out.append(48)
            out.append(ord(hex_d[(b >> 4) & 15]))
            out.append(ord(hex_d[b & 15]))
        else:
            out.append(b)
        i += 1
    out.append(34)
    return bytes_from_list(out).decode("utf-8")


def dumps_bool(b: bool) -> str:
    return "true" if b else "false"


def dumps_int(n: int) -> str:
    return str(n)


def dumps_float(x: float) -> str:
    s: str = str(x)
    if s == "nan" or s == "-nan":
        return "NaN"
    if s == "inf":
        return "Infinity"
    if s == "-inf":
        return "-Infinity"
    return s


def dumps_list_str(xs: list[str]) -> str:
    return "[" + ", ".join([dumps_str(x) for x in xs]) + "]"


def dumps_list_int(xs: list[int]) -> str:
    return "[" + ", ".join([str(x) for x in xs]) + "]"


def dumps_dict_str_int(d: dict[str, int]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        pairs.append(f"{dumps_str(k)}: {v}")
    return "{" + ", ".join(pairs) + "}"


def dumps_dict_str_float(d: dict[str, float]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        pairs.append(f"{dumps_str(k)}: {dumps_float(v)}")
    return "{" + ", ".join(pairs) + "}"


def dumps_dict_str_opt_float(d: dict[str, float | None]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        if v is None:
            pairs.append(f"{dumps_str(k)}: null")
        else:
            pairs.append(f"{dumps_str(k)}: {dumps_float(v)}")
    return "{" + ", ".join(pairs) + "}"


def dumps_dict_str_opt_int(d: dict[str, int | None]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        if v is None:
            pairs.append(f"{dumps_str(k)}: null")
        else:
            pairs.append(f"{dumps_str(k)}: {v}")
    return "{" + ", ".join(pairs) + "}"


def dumps_dict_str_opt_str(d: dict[str, str | None]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        if v is None:
            pairs.append(f"{dumps_str(k)}: null")
        else:
            pairs.append(f"{dumps_str(k)}: {dumps_str(v)}")
    return "{" + ", ".join(pairs) + "}"


def dumps_dict_str_opt_bool(d: dict[str, bool | None]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        if v is None:
            pairs.append(f"{dumps_str(k)}: null")
        else:
            pairs.append(f"{dumps_str(k)}: {dumps_bool(v)}")
    return "{" + ", ".join(pairs) + "}"


def dumps_dict_str_str(d: dict[str, str]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        pairs.append(f"{dumps_str(k)}: {dumps_str(v)}")
    return "{" + ", ".join(pairs) + "}"


def dumps_dict_str_bool(d: dict[str, bool]) -> str:
    pairs: list[str] = []
    for k, v in d.items():
        pairs.append(f"{dumps_str(k)}: {dumps_bool(v)}")
    return "{" + ", ".join(pairs) + "}"


def dumps_value(v: JsonValue) -> str:
    if v.kind == "null":
        return "null"
    if v.kind == "bool":
        return dumps_bool(v.bool_val)
    if v.kind == "int":
        return dumps_int(v.int_val)
    if v.kind == "float":
        return dumps_float(v.float_val)
    if v.kind == "str":
        return dumps_str(v.str_val)
    if v.kind == "array":
        return "[" + ",".join([dumps_value(x) for x in v.arr_val]) + "]"
    if v.kind == "object":
        return (
            "{"
            + ",".join([dumps_str(k) + ":" + dumps_value(val) for k, val in v.obj_val.items()])
            + "}"
        )
    return "null"


def load(f: TextIO) -> JsonValue:
    return loads(f.read())


def dump_dict_str_int(d: dict[str, int], f: TextIO) -> int:
    return f.write(dumps_dict_str_int(d))


def dump_dict_str_str(d: dict[str, str], f: TextIO) -> int:
    return f.write(dumps_dict_str_str(d))


def dump_str(s: str, f: TextIO) -> int:
    return f.write(dumps_str(s))
