"""Deterministic comparison primitives (transforms + operators + composite) used by the
binding's assertion and branch evaluation, with color normalization backed by the static
NAMED_COLORS map instead of webcolors. Stdlib-only — safe to import without playwright/aiohttp."""
import json
import math
import re as _re_mod

from ._colors import NAMED_COLORS


def _normalize_color(value: str) -> str:
    """Normalize a CSS color value to canonical rgb(R, G, B) format."""
    value = value.strip().lower()
    rgb_match = _re_mod.match(
        r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*[\d.]+\s*)?\)",
        value,
    )
    if rgb_match:
        r, g, b = int(rgb_match.group(1)), int(rgb_match.group(2)), int(rgb_match.group(3))
        return f"rgb({r}, {g}, {b})"
    hex_match = _re_mod.match(r"#([0-9a-f]{6})$", value)
    if hex_match:
        hex_str = hex_match.group(1)
        r, g, b = int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16)
        return f"rgb({r}, {g}, {b})"
    hex3_match = _re_mod.match(r"#([0-9a-f]{3})$", value)
    if hex3_match:
        hex_str = hex3_match.group(1)
        r = int(hex_str[0] * 2, 16)
        g = int(hex_str[1] * 2, 16)
        b = int(hex_str[2] * 2, 16)
        return f"rgb({r}, {g}, {b})"
    # Named color via static CSS map (parity with webcolors.name_to_hex)
    hexval = NAMED_COLORS.get(value)
    if hexval is not None:
        return _normalize_color(hexval)
    return value


def apply_transforms(value: str, transforms: list[str], json_path: str | None) -> str:
    """Apply ordered transforms to a stored value before comparison."""
    for t in transforms:
        if t == "strip":
            value = value.strip()
        elif t == "lowercase":
            value = value.lower()
        elif t == "string_to_float":
            cleaned = _re_mod.sub(r"[^\d,.\-]", "", value)
            cleaned = cleaned.replace(",", "")
            match = _re_mod.search(r"-?\d+\.?\d*", cleaned)
            if match:
                value = str(float(match.group()))
        elif t == "extract_number":
            cleaned = _re_mod.sub(r"[^\d,.\-]", "", value)
            cleaned = cleaned.replace(",", "")
            match = _re_mod.search(r"-?\d+(?:\.\d+)?", cleaned)
            if match:
                value = match.group()
        elif t == "json_path" and json_path:
            try:
                data = json.loads(value)
                for segment in json_path.split("."):
                    if isinstance(data, dict):
                        data = data[segment]
                    elif isinstance(data, list):
                        data = data[int(segment)]
                value = str(data)
            except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
                pass
        elif t == "color_normalize":
            value = _normalize_color(value)
    return value


# Binary floats cannot hold most decimal fractions exactly, so a computed operand
# (condition_compute / derive run the recorded JS via page.evaluate) can land one
# float away from the authored value: 1.0+0.07+11.0+0.0+47.7+3.34+19.95+1.4 is
# 84.46000000000001, not 84.46. That noise is ~1e-15 relative; UI values never
# legitimately differ by less than 1e-9, so anything inside it counts as equal.
# The absolute part covers values near 0, where a relative tolerance shrinks to
# nothing (0.1+0.2-0.3 is 5.55e-17). Same formula as playwright-ts floatsClose.
_FLOAT_REL_TOL = 1e-9
_FLOAT_ABS_TOL = 1e-9


def _floats_close(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=_FLOAT_REL_TOL, abs_tol=_FLOAT_ABS_TOL)


# Integer literals (ASCII digits, optional sign, surrounding whitespace) compare
# exactly: the float tolerance above is for fractional values only.
_INT_LITERAL = _re_mod.compile(r"\s*[+-]?[0-9]+\s*")


def _int_pair(a, b):
    """``(int(a), int(b))`` when both operands are integer literals, else None."""
    if (isinstance(a, str) and isinstance(b, str)
            and _INT_LITERAL.fullmatch(a) and _INT_LITERAL.fullmatch(b)):
        return int(a), int(b)
    return None


def _values_equal(a: str, b: str) -> bool:
    """Smart equality: numeric, then JSON structural, then string."""
    if a == b:
        return True
    # A sandbox returns str(bool) ("True"/"False"); authoring records "true"/"false" (TE-37026).
    la, lb = str(a).strip().lower(), str(b).strip().lower()
    if la in ("true", "false") and la == lb:
        return True
    ints = _int_pair(a, b)
    if ints is not None:
        return ints[0] == ints[1]
    try:
        if _floats_close(float(a), float(b)):
            return True
    except (ValueError, TypeError):
        pass
    try:
        ja = json.loads(a)
        jb = json.loads(b)
        if ja == jb:
            return True
    except (json.JSONDecodeError, ValueError, TypeError):
        pass
    return False


def _try_parse_collection(value):
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        return None
    """Try to parse a string as a JSON/Python list or dict."""
    stripped = value.strip()
    if not stripped:
        return None
    if not ((stripped.startswith("[") and stripped.endswith("]")) or
            (stripped.startswith("{") and stripped.endswith("}"))):
        return None
    try:
        parsed = json.loads(stripped)
        if isinstance(parsed, (list, dict)):
            return parsed
    except (json.JSONDecodeError, ValueError):
        pass
    try:
        import ast as _ast_mod
        parsed = _ast_mod.literal_eval(stripped)
        if isinstance(parsed, (list, dict)):
            return parsed
    except (ValueError, SyntaxError):
        pass
    try:
        converted = stripped.replace("'", '"')
        parsed = json.loads(converted)
        if isinstance(parsed, (list, dict)):
            return parsed
    except (json.JSONDecodeError, ValueError):
        pass
    if stripped.startswith("[") and stripped.endswith("]"):
        inner = stripped[1:-1].strip()
        if inner:
            items = [item.strip() for item in inner.split(",")]
            return items
    return None


def _deep_contains(needle: str, haystack) -> bool:
    """Recursively check if needle exists as a value in a collection."""
    if isinstance(haystack, dict):
        for value in haystack.values():
            if _deep_contains(needle, value):
                return True
        return False
    elif isinstance(haystack, list):
        for item in haystack:
            if _deep_contains(needle, item):
                return True
        return False
    else:
        return _values_equal(needle, str(haystack))


def _compare(actual: str, expected: str, operator: str) -> bool:
    """Deterministic comparison of actual vs expected using operator."""
    if operator == "equals":
        return _values_equal(actual, expected)
    elif operator == "contains":
        parsed = _try_parse_collection(actual)
        if parsed is not None:
            return _deep_contains(expected, parsed)
        return expected in actual
    elif operator == "not_contains":
        parsed = _try_parse_collection(actual)
        if parsed is not None:
            return not _deep_contains(expected, parsed)
        return expected not in actual
    elif operator == "not_equals":
        return not _values_equal(actual, expected)
    elif operator == "gt":
        ints = _int_pair(actual, expected)
        if ints is not None:
            return ints[0] > ints[1]
        try:
            fa, fb = float(actual), float(expected)
            return fa > fb and not _floats_close(fa, fb)
        except (ValueError, TypeError):
            return False
    elif operator == "gte":
        ints = _int_pair(actual, expected)
        if ints is not None:
            return ints[0] >= ints[1]
        try:
            fa, fb = float(actual), float(expected)
            return fa >= fb or _floats_close(fa, fb)
        except (ValueError, TypeError):
            return False
    elif operator == "lt":
        ints = _int_pair(actual, expected)
        if ints is not None:
            return ints[0] < ints[1]
        try:
            fa, fb = float(actual), float(expected)
            return fa < fb and not _floats_close(fa, fb)
        except (ValueError, TypeError):
            return False
    elif operator == "lte":
        ints = _int_pair(actual, expected)
        if ints is not None:
            return ints[0] <= ints[1]
        try:
            fa, fb = float(actual), float(expected)
            return fa <= fb or _floats_close(fa, fb)
        except (ValueError, TypeError):
            return False
    elif operator == "matches":
        try:
            import re
            return re.search(expected, actual) is not None
        except re.error:
            return False
    elif operator == "not_matches":
        try:
            import re
            return re.search(expected, actual) is None
        except re.error:
            return False
    elif operator == "has_key":
        parsed = _try_parse_collection(actual)
        if isinstance(parsed, dict):
            return expected in parsed
        return False
    elif operator == "true":
        return actual.lower() in ("true", "yes", "1")
    elif operator == "false":
        return actual.lower() in ("false", "no", "0")
    return False
