"""Pure-FASM compiled `argparse` stdlib module."""

from __future__ import annotations

import sys

from _pyfasmc_native import sys_exit


def _parse_int_strict(raw: str) -> int:
    s: str = raw.strip()
    if len(s) == 0:
        raise ValueError("Invalid int argument")
    neg: bool = False
    i: int = 0
    if s[0] == "-":
        neg = True
        i = 1
    elif s[0] == "+":
        i = 1
    if i >= len(s):
        raise ValueError("Invalid int argument")
    val: int = 0
    while i < len(s):
        d: int = "0123456789".find(s[i])
        if d < 0:
            raise ValueError("Invalid int argument")
        val = val * 10 + d
        i += 1
    return -val if neg else val


def _parse_float_strict(raw: str) -> float:
    s: str = raw.strip()
    if len(s) == 0:
        raise ValueError("Invalid float argument")
    neg: bool = False
    i: int = 0
    if s[0] == "-":
        neg = True
        i = 1
    elif s[0] == "+":
        i = 1
    if i >= len(s):
        raise ValueError("Invalid float argument")
    int_part: float = 0.0
    frac_part: float = 0.0
    scale: float = 1.0
    seen_dot: bool = False
    digits: int = 0
    while i < len(s):
        ch: str = s[i]
        if ch == "." and not seen_dot:
            seen_dot = True
            i += 1
            continue
        d: int = "0123456789".find(ch)
        if d < 0:
            raise ValueError("Invalid float argument")
        digits += 1
        if not seen_dot:
            int_part = int_part * 10.0 + d
        else:
            scale = scale * 10.0
            frac_part = frac_part + d / scale
        i += 1
    if digits == 0:
        raise ValueError("Invalid float argument")
    res: float = int_part + frac_part
    return -res if neg else res


class _ArgSpec:
    dest: str
    short_flag: str
    long_flag: str
    action: str
    type_name: str
    default_str: str
    default_int: int
    default_float: float
    default_bool: bool
    required: bool
    help_text: str
    is_positional: bool
    nargs_count: int
    version_text: str

    def __init__(
        self,
        dest: str,
        short_flag: str,
        long_flag: str,
        action: str,
        type_name: str,
        default_str: str,
        default_int: int,
        default_float: float,
        default_bool: bool,
        required: bool,
        help_text: str,
        is_positional: bool,
        nargs_count: int = 1,
        version_text: str = "",
    ) -> None:
        self.dest = dest
        self.short_flag = short_flag
        self.long_flag = long_flag
        self.action = action
        self.type_name = type_name
        self.default_str = default_str
        self.default_int = default_int
        self.default_float = default_float
        self.default_bool = default_bool
        self.required = required
        self.help_text = help_text
        self.is_positional = is_positional
        self.nargs_count = nargs_count
        self.version_text = version_text


class Namespace:
    """Typed parsed argument container for pure-FASM `argparse`."""

    str_vals: dict[str, str]
    int_vals: dict[str, int]
    float_vals: dict[str, float]
    bool_vals: dict[str, bool]
    list_vals: dict[str, list[str]]

    def __init__(self) -> None:
        self.str_vals = {}
        self.int_vals = {}
        self.float_vals = {}
        self.bool_vals = {}
        self.list_vals = {}

    def get_str(self, name: str, default: str = "") -> str:
        return self.str_vals.get(name, default)

    def get_int(self, name: str, default: int = 0) -> int:
        return self.int_vals.get(name, default)

    def get_float(self, name: str, default: float = 0.0) -> float:
        return self.float_vals.get(name, default)

    def get_bool(self, name: str, default: bool = False) -> bool:
        return self.bool_vals.get(name, default)

    def get_list(self, name: str) -> list[str]:
        if name in self.list_vals:
            return self.list_vals[name]
        return []

    def has(self, name: str) -> bool:
        return (
            name in self.str_vals
            or name in self.int_vals
            or name in self.float_vals
            or name in self.bool_vals
            or name in self.list_vals
        )


HelpFormatter: int = 0
RawTextHelpFormatter: int = 1
RawDescriptionHelpFormatter: int = 2
ArgumentDefaultsHelpFormatter: int = 3


class ArgumentParser:
    """Command-line argument parser supporting flags, positionals, defaults, and help."""

    prog: str
    description: str
    epilog: str
    formatter_class: int
    specs: list[_ArgSpec]

    def __init__(
        self,
        prog: str = "app",
        description: str = "",
        epilog: str = "",
        formatter_class: int = 0,
    ) -> None:
        self.prog = prog
        self.description = description
        self.epilog = epilog
        self.formatter_class = formatter_class
        self.specs = []

    def add_argument(
        self,
        flag: str,
        long_flag: str = "",
        dest: str = "",
        action: str = "store",
        type_name: str = "str",
        default_str: str = "",
        default_int: int = 0,
        default_float: float = 0.0,
        default_bool: bool = False,
        required: bool = False,
        help_text: str = "",
        nargs: str = "",
        metavar: str = "",
        version: str = "",
    ) -> None:
        _mv: str = metavar
        is_pos: bool = not flag.startswith("-")
        sf: str = ""
        lf: str = ""
        if is_pos:
            dname: str = dest if len(dest) > 0 else flag.replace("-", "_")
        else:
            if flag.startswith("--"):
                lf = flag
                sf = long_flag if len(long_flag) > 0 and not long_flag.startswith("--") else ""
            else:
                sf = flag
                lf = long_flag
            if len(dest) > 0:
                dname = dest
            elif len(lf) > 2:
                dname = lf[2:].replace("-", "_")
            else:
                k_d: int = 0
                while k_d < len(sf) and sf[k_d] == "-":
                    k_d += 1
                dname = sf[k_d:].replace("-", "_")
        nc: int = 1
        if len(nargs) > 0 and nargs.isdigit():
            nc = int(nargs)
        self.specs.append(
            _ArgSpec(
                dname,
                sf,
                lf,
                action,
                type_name,
                default_str,
                default_int,
                default_float,
                default_bool,
                required,
                help_text,
                is_pos,
                nc,
                version,
            )
        )

    def _find_spec(self, tok: str) -> _ArgSpec | None:
        for sp in self.specs:
            if not sp.is_positional and (tok == sp.short_flag or tok == sp.long_flag):
                return sp
        return None

    def _assign_value(self, ns: Namespace, sp: _ArgSpec, raw: str) -> None:
        if sp.type_name == "int":
            ns.int_vals[sp.dest] = _parse_int_strict(raw)
        elif sp.type_name == "float":
            ns.float_vals[sp.dest] = _parse_float_strict(raw)
        elif sp.type_name == "bool":
            low: str = raw.lower()
            ns.bool_vals[sp.dest] = low == "1" or low == "true" or low == "yes"
        else:
            ns.str_vals[sp.dest] = raw

    def format_help(self) -> str:
        lines: list[str] = ["usage: " + self.prog]
        if len(self.description) > 0:
            lines.append(self.description)
        lines.append("options:")
        for sp in self.specs:
            if sp.is_positional:
                lines.append("  " + sp.dest + "    " + sp.help_text)
            else:
                label: str = sp.short_flag
                if len(sp.long_flag) > 0:
                    label = (label + ", " + sp.long_flag) if len(label) > 0 else sp.long_flag
                lines.append("  " + label + "    " + sp.help_text)
        if len(self.epilog) > 0:
            lines.append(self.epilog)
        return "\n".join(lines)

    def parse_args(self, args: list[str] | None = None) -> Namespace:
        eff_args: list[str] = args if args is not None else sys.argv[1:]
        ns: Namespace = Namespace()
        seen: dict[str, bool] = {}
        pos_specs: list[_ArgSpec] = []
        for sp in self.specs:
            if sp.is_positional:
                pos_specs.append(sp)
            if sp.action == "store_true":
                ns.bool_vals[sp.dest] = False
            elif sp.action == "store_false":
                ns.bool_vals[sp.dest] = True
            elif sp.nargs_count >= 2:
                ns.list_vals[sp.dest] = []
            elif sp.type_name == "int":
                ns.int_vals[sp.dest] = sp.default_int
            elif sp.type_name == "float":
                ns.float_vals[sp.dest] = sp.default_float
            elif sp.type_name == "bool":
                ns.bool_vals[sp.dest] = sp.default_bool
            else:
                ns.str_vals[sp.dest] = sp.default_str
        pos_idx: int = 0
        i: int = 0
        while i < len(eff_args):
            tok: str = eff_args[i]
            if tok.startswith("--") and "=" in tok:
                eq: int = tok.find("=")
                fk: str = tok[:eq]
                fv: str = tok[eq + 1 :]
                sp_eq: _ArgSpec | None = self._find_spec(fk)
                if sp_eq is None:
                    raise ValueError("Unrecognized argument: " + fk)
                self._assign_value(ns, sp_eq, fv)
                seen[sp_eq.dest] = True
                i += 1
                continue
            sp_hit: _ArgSpec | None = self._find_spec(tok)
            if sp_hit is not None:
                if sp_hit.action == "version":
                    ver_out: str = sp_hit.version_text.replace("%(prog)s", self.prog)
                    print(ver_out)
                    sys_exit(0)
                    return ns
                if sp_hit.action == "store_true":
                    ns.bool_vals[sp_hit.dest] = True
                elif sp_hit.action == "store_false":
                    ns.bool_vals[sp_hit.dest] = False
                elif sp_hit.nargs_count >= 2:
                    vals_m: list[str] = []
                    k_m: int = 0
                    while k_m < sp_hit.nargs_count:
                        if i + 1 >= len(eff_args):
                            raise ValueError("Missing value for argument: " + tok)
                        i += 1
                        vals_m.append(eff_args[i])
                        k_m += 1
                    ns.list_vals[sp_hit.dest] = vals_m
                else:
                    if i + 1 >= len(eff_args):
                        raise ValueError("Missing value for argument: " + tok)
                    i += 1
                    self._assign_value(ns, sp_hit, eff_args[i])
                seen[sp_hit.dest] = True
                i += 1
                continue
            if tok.startswith("-"):
                raise ValueError("Unrecognized argument: " + tok)
            if pos_idx >= len(pos_specs):
                raise ValueError("Unexpected positional argument: " + tok)
            psp: _ArgSpec = pos_specs[pos_idx]
            pos_idx += 1
            self._assign_value(ns, psp, tok)
            seen[psp.dest] = True
            i += 1
        for sp_chk in self.specs:
            if sp_chk.required and sp_chk.dest not in seen:
                raise ValueError("Missing required argument: " + sp_chk.dest)
        return ns
