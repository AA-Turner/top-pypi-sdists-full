from __future__ import annotations

import datetime as dt
import inspect
import json
import re
from enum import Enum
from typing import Any, Callable, Literal, Mapping, Optional, Sequence, TypedDict, TypeVar, Union

import pyarrow as pa

from chalk.context import ServerContextVariable
from chalk.features._encoding.pyarrow import rich_to_pyarrow
from chalk.features.feature_field import Feature
from chalk.features.inference import generate_inference_resolver
from chalk.features.resolver import ResourceHint
from chalk.features.underscore import Underscore, UnderscoreCast, UnderscoreFunction
from chalk.functions._sort_order import normalize_sort, sort_order
from chalk.functions._window import (
    Frame,
    WindowSpec,
    centered,
    cum_count,
    cum_max,
    cum_mean,
    cum_min,
    cum_prod,
    cum_sum,
    cume_dist,
    cumulative,
    ntile,
    over,
    percent_rank,
    rank,
    row_number,
    rows_between,
    shift,
    trailing,
    whole_partition,
    window,
)
from chalk.functions.avro import avro_deserialize
from chalk.functions.holidays import DayOfWeek
from chalk.functions.http import http_delete, http_get, http_post, http_put, http_request
from chalk.functions.proto import (
    proto_deserialize,
    proto_enum_value_to_name,
    proto_serialize,
    proto_timestamp_to_datetime,
)
from chalk.ml.model_version import ModelVersion
from chalk.utils.duration import parse_chalk_duration_s

########################################################################################################################
# String Functions                                                                                                     #
########################################################################################################################


_SUPPORTED_UNDERSCORE_STRING_TO_BYTES = {
    "base64": "string_to_bytes_base64",
    "hex": "string_to_bytes_hex",
    "utf-8": "string_to_bytes_utf8",
}

_SUPPORTED_UNDERSCORE_BYTES_TO_STRING = {
    "base64": "bytes_to_string_base64",
    "hex": "bytes_to_string_hex",
    "utf-8": "bytes_to_string_utf8",
}


def replace(expr: Underscore | Any, old: str, new: str):
    """Replace all occurrences of a substring in a string with another substring.

    Parameters
    ----------
    expr
        The string to replace the substring in.
    old
        The substring to replace.
    new
        The substring to replace the old substring with.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    normalized_name: str = F.replace(_.name, " ", "_")
    """
    return UnderscoreFunction("replace", expr, old, new)


def like(expr: Underscore | Any, pattern: str):
    """
    Evaluates if the string matches the pattern.

    Patterns can contain regular characters as well as wildcards.
    Wildcard characters can be escaped using the single character
    specified for the escape parameter. Matching is case-sensitive.

    Note: The wildcard `%` represents 0, 1 or multiple characters
    and the wildcard `_` represents exactly one character.

    For example, the pattern `John%` will match any string that starts
    with `John`, such as `John`, `JohnDoe`, `JohnSmith`, etc.

    The pattern `John_` will match any string that starts with `John`
    and is followed by exactly one character, such as `JohnD`, `JohnS`, etc.
    but not `John`, `JohnDoe`, `JohnSmith`, etc.

    Parameters
    ----------
    expr
        The string to check against the pattern.
    pattern
        The pattern to check the string against.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    is_john: bool = F.like(_.name, "John%")
    """
    return UnderscoreFunction("like", expr, pattern)


def regexp_replace(expr: Underscore | Any, pattern: str, replacement: str | None = None):
    """
    Replaces every instance of `expr` matched by the regular expression pattern in
    `pattern` with `replacement`. Capturing groups can be referenced in replacement
    using `$1`, `$2`, etc. for a numbered group or `${name}` for a named group.
    A dollar sign (`$`) may be included in the replacement by escaping it with a
    backslash. If a backslash is followed by any character other than
    a digit or another backslash in the replacement, the preceding backslash
    will be ignored.

    If no replacement is provided, the matched pattern will be removed from the string.

    Parameters
    ----------
    expr
        The string to replace the pattern in.
    pattern
        The regular expression pattern to replace.
    replacement
        The string to replace the pattern with.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    normalize_regex: str
    ...    normalized_name: str = F.regexp_replace(_.name, _.normalize_regex, " ")
    """
    if replacement is not None:
        return UnderscoreFunction("regexp_replace", expr, pattern, replacement)
    return UnderscoreFunction("regexp_replace", expr, pattern)


def regexp_like(expr: Underscore | Any, pattern: Underscore | str | Any):
    """
    Evaluates the regular expression pattern and determines if it is contained within string.

    This function is similar to the `like` function, except that the pattern only needs to be
    contained within string, rather than needing to match all the string.
    In other words, this performs a contains operation rather than a match operation.
    You can match the entire string by anchoring the pattern using `^` and `$`.

    Parameters
    ----------
    expr
        The string to check against the pattern.
    pattern
        The regular expression pattern to check the string against.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    is_john: bool = F.regexp_like(_.name, "^John.*$")
    """
    return UnderscoreFunction("regexp_like", expr, pattern)


def regexp_extract(expr: Underscore | Any, pattern: str, group: int):
    """
    Finds the first occurrence of the regular expression pattern in the string and
    returns the capturing group number group.

    Parameters
    ----------
    expr
        The string to check against the pattern.
    pattern
        The regular expression pattern to check the string against.
    group
        The number of the capturing group to extract from the string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class HiddenNumber:
    ...    id: str
    ...    hidden_number: str = "O0OOO",
    ...    number: str = F.regexp_extract(_.time,  r"([0-9]+)", 1)
    """
    return UnderscoreFunction("regexp_extract", expr, pattern, group)


def regexp_extract_all(expr: Underscore | Any, pattern: str, group: int):
    """
    Finds all occurrences of the regular expression pattern in string and
    returns the capturing group number group.

    Parameters
    ----------
    expr
        The string to check against the pattern.
    pattern
        The regular expression pattern to check the string against.
    group
        The number of the capturing group to extract from the string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Time:
    ...    id: str
    ...    time: str = "1y 342d 20h 60m 6s",
    ...    processed_time: list[str] = F.regexp_extract_all(_.time, "([0-9]+)([ydhms])", 2)
    """
    return UnderscoreFunction("regexp_extract_all", expr, pattern, group)


def regexp_split(expr: Underscore | Any, pattern: str):
    """
    Splits the provided input on a given regular expression pattern.
    Returns a list of strings.

    Parameters
    ----------
    expr
        The string to split against the pattern.
    pattern
        The regular expression pattern to split the string on.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Text:
    ...    id: str
    ...    spacey_string: str = "a      b  c d",
    ...    text_list: list[str] = F.regexp_split(_.spacey_string, "\\s+")
    """
    return UnderscoreFunction("regexp_split", expr, pattern)


def trim(expr: Underscore | Any):
    """
    Remove leading and trailing whitespace from a string.

    Parameters
    ----------
    expr
        The string to trim.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    trimmed_name: str = F.trim(_.name)
    """
    return UnderscoreFunction("trim", expr)


def ltrim(expr: Underscore | Any):
    """
    Remove leading whitespace from a string.

    Parameters
    ----------
    expr
        The string to left trim.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    left_trimmed_name: str = F.ltrim(_.name)
    """
    return UnderscoreFunction("ltrim", expr)


def rtrim(expr: Underscore | Any):
    """
    Remove trailing whitespace from a string.

    Parameters
    ----------
    expr
        The string to right trim.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    right_trimmed_name: str = F.rtrim(_.name)
    """
    return UnderscoreFunction("rtrim", expr)


def starts_with(expr: Underscore | Any, prefix: Underscore | Any):
    """
    Evaluates if the string starts with the specified prefix.

    Parameters
    ----------
    expr
        The string to check against the prefix.
    prefix
        The prefix or feature to check if the string starts with.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    category: str
    ...    is_food: bool = F.starts_with(_.name, "Food")
    """
    return UnderscoreFunction("starts_with", expr, prefix)


def ends_with(expr: Underscore | Any, suffix: Underscore | Any):
    """
    Evaluates if the string ends with the specified suffix.

    Parameters
    ----------
    expr
        The string to check against the suffix.
    suffix
        The suffix or feature to check if the string ends with.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    category: str
    ...    is_food: bool = F.ends_with(_.name, "Food")
    """
    return UnderscoreFunction("ends_with", expr, suffix)


def substr(expr: Underscore | Any, start: int, length: int | None = None):
    """
    Extract a substring from a string.

    Parameters
    ----------
    expr
        The string to extract the substring from.
    start
        The starting index of the substring (0-indexed).
    length
        The length of the substring. If `None`, the substring will extend to the end of the string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    category: str
    ...    cat_first_three: str = F.substr(_.category, 0, 3)
    """
    adjusted_start = start + 1 if start >= 0 else start
    if length is None:
        return UnderscoreFunction("substr", expr, adjusted_start)
    return UnderscoreFunction("substr", expr, adjusted_start, length)


def str_slice(expr: Underscore | Any, start: int, end: int):
    """
    Extract a substring from a string using start and end indices.

    This is a convenience function that wraps `substr` with Python-style slicing semantics,
    where you provide start and end indices rather than start and length.

    Parameters
    ----------
    expr
        The string expression to slice.
    start
        The starting index (0-based, inclusive).
    end
        The ending index (0-based, exclusive).

    Returns
    -------
    A substring from index `start` to `end` (exclusive).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    first_three: str = F.str_slice(_.name, 0, 3)  # Extract first 3 characters
    ...    middle: str = F.str_slice(_.name, 2, 5)  # Extract characters from index 2 to 4
    """
    return substr(expr, start, end - start)


def reverse(expr: Underscore | Any):
    """
    Reverse the order of a string.

    Parameters
    ----------
    expr
        The string to reverse.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    reversed_name: str = F.reverse(_.name)
    """
    return UnderscoreFunction("reverse", expr)


def length(expr: Underscore | Any):
    """
    Compute the length of a string.

    Parameters
    ----------
    expr
        The string to compute the length of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction
    ...    id: str
    ...    category: str
    ...    category_length: int = F.length(_.category)
    """
    return UnderscoreFunction("length", expr)


def levenshtein_distance(a: Underscore | Any, b: Underscore | Any):
    """
    Compute the Levenshtein distance between two strings.

    Parameters
    ----------
    a
        The first string.
    b
        The second string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    name_email_sim: int = F.levenshtein_distance(_.name, _.email)
    """
    return UnderscoreFunction("levenshtein_distance", a, b)


def jaro_winkler_distance(a: Underscore | Any, b: Underscore | Any, prefix_weight: float = 0.1):
    """
    Compute the Jaro-Winkler distance between two strings.

    Parameters
    ----------
    a
        The first string.
    b
        The second string.
    prefix_weight
        The prefix weight parameter for the distance calculation. Should be between `0.0` and `0.25`.
        `0.1` by default.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    name_email_sim: int = F.jaro_winkler_distance(_.name, _.email)
    """
    return UnderscoreFunction("jaro_winkler_distance", a, b, prefix_weight)


def jaccard_similarity(a: Underscore | Any, b: Underscore | Any):
    """
    Compute the Jaccard similarity, character by character, between two strings.
    Returns a float in the range `[0, 1]`.

    Parameters
    ----------
    a
        The first string.
    b
        The second string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    name_email_sim: int = F.jaccard_similarity(_.name, _.email)
    """
    return UnderscoreFunction("jaccard_similarity", a, b)


def partial_ratio(a: Underscore | Any, b: Underscore | Any):
    """
    Compute the Fuzzy Wuzzy partial ratio between two strings. Returns a value in the range `[0, 100]`.

    Parameters
    ----------
    a
        The first string.
    b
        The second string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    name_email_sim: int = F.partial_ratio(_.name, _.email)
    """
    return UnderscoreFunction("partial_ratio", a, b)


def token_set_ratio(a: Underscore | Any, b: Underscore | Any):
    """
    Compute the Fuzzy Wuzzy token set ratio between two strings. Returns a value in the range `[0, 100]`.

    Parameters
    ----------
    a
        The first string.
    b
        The second string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    name_email_sim: int = F.token_set_ratio(_.name, _.email)
    """
    return UnderscoreFunction("token_set_ratio", a, b)


def token_sort_ratio(a: Underscore | Any, b: Underscore | Any):
    """
    Compute the Fuzzy Wuzzy token sort ratio between two strings. Returns a value in the range `[0, 100]`.

    Parameters
    ----------
    a
        The first string.
    b
        The second string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    name_email_sim: int = F.token_sort_ratio(_.name, _.email)
    """
    return UnderscoreFunction("token_sort_ratio", a, b)


def longest_common_subsequence(a: Underscore | Any, b: Underscore | Any):
    """
    Calculates the longest common subsequence between two strings.

    Parameters
    ----------
    a
        The first string.
    b
        The second string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    lcs_length: int = F.longest_common_subsequence(_.name, _.email)
    """
    return UnderscoreFunction("longest_common_subsequence", a, b)


def unidecode_normalize(a: Underscore | Any):
    """
    Normalizes an input utf8 string using NFKD normalization. Returns a normalized utf8 string.

    Parameters
    ----------
    a
        utf8 string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    input_string: str
    ...    normalized_string: str = F.unidecode_normalize(_.input_string)
    """
    return UnderscoreFunction("unidecode_normalize", a)


def unidecode_to_ascii(a: Underscore | Any):
    """
    Normalizes and transliterates an input utf8 string to ASCII. Returns a normalized string with only ASCII characters.

    Parameters
    ----------
    a
        utf8 string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    input_string: str
    ...    normalized_ascii_string: str = F.unidecode_to_ascii(_.input_string)
    """
    return UnderscoreFunction("unidecode_to_ascii", a)


def sequence_matcher_ratio(a: Underscore | Any, b: Underscore | Any):
    """
    Measure the similarity of two strings as by Python `difflib`.
    Equivalent to `difflib.SequenceMatcher(None, a, b).ratio()`.
    Returns a value in the range [0, 1].

    Parameters
    ----------
    a
        The first string.
    b
        The second string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    email: str
    ...    name_email_sim: int = F.sequence_matcher_ratio(_.name, _.email)
    """
    return UnderscoreFunction("sequence_matcher_ratio", a, b)


def lower(expr: Underscore | Any):
    """
    Convert a string to lowercase.

    Parameters
    ----------
    expr
        The string to convert to lowercase.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    normalized: str = F.trim(F.lower(_.name))
    """
    return UnderscoreFunction("lower", expr)


def upper(expr: Underscore | Any):
    """
    Convert a string to uppercase.

    Parameters
    ----------
    expr
        The string to convert to uppercase.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    category: str
    ...    normalized: str = F.trim(F.upper(_.category))
    """
    return UnderscoreFunction("upper", expr)


def string_to_bytes(expr: Any, encoding: Literal["utf-8", "hex", "base64"]):
    """
    Convert a string to bytes using the specified encoding.

    Parameters
    ----------
    expr
        An underscore expression for a feature to a
        string feature that should be converted to bytes.
    encoding
        The encoding to use when converting the string to bytes.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    hashed_name: bytes = F.string_to_bytes(_.name, encoding="utf-8")
    """
    return UnderscoreFunction(_SUPPORTED_UNDERSCORE_STRING_TO_BYTES[encoding], expr)


def bytes_to_string(expr: Any, encoding: Literal["utf-8", "hex", "base64"]):
    """
    Convert bytes to a string using the specified encoding.

    Parameters
    ----------
    expr
        A bytes feature to convert to a string.
    encoding
        The encoding to use when converting the bytes to a string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    hashed_name: bytes
    ...    decoded_name: str = F.bytes_to_string(_.hashed_name, encoding="utf-8")
    """
    return UnderscoreFunction(_SUPPORTED_UNDERSCORE_BYTES_TO_STRING[encoding], expr)


def from_big_endian_64(expr: Any):
    """
    Convert a 64-bit big-endian bytes value to an integer.

    Parameters
    ----------
    expr
        A bytes feature to convert.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class ByteData:
    ...    id: str
    ...    raw_bytes: bytes
    ...    value: int = F.from_big_endian_64(_.raw_bytes)
    """
    return UnderscoreFunction("from_big_endian_64", expr)


def from_big_endian_32(expr: Any):
    """
    Convert a 32-bit big-endian bytes value to an integer.

    Parameters
    ----------
    expr
        A bytes feature to convert.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class ByteData:
    ...    id: str
    ...    raw_bytes: bytes
    ...    value: int = F.from_big_endian_32(_.raw_bytes)
    """
    return UnderscoreFunction("from_big_endian_32", expr)


def split(expr: Any, delimiter: str, maxsplit: int | None = None):
    """
    Splits string by delimiter, returning a list of strings.
    If maxsplit is set, at most maxsplit splits are performed.

    Parameters
    ----------
    expr:
        The string to split.
    delimiter:
        The delimiter to split the string on.
    maxsplit:
        The maximum number of times to split the string. Once the string has been split "maxsplit" times (starting from the left), the rest of the string is left untouched.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class CSVRow:
    ...    id: str
    ...    data: str
    ...    data: list[str] = F.split(_.data, delimiter=",")
    """
    if maxsplit is None:
        return UnderscoreFunction("split", expr, delimiter)

    return UnderscoreFunction("split", expr, delimiter, maxsplit + 1)


def split_part(expr: Any, delimiter: str, index: int):
    """
    Splits string by delimiter and returns the index'th element (0-indexed).
    If the index is larger than the number of fields, returns None.

    Parameters
    ----------
    expr:
        The string to split.
    delimiter:
        The delimiter to split the string on.
    index:
        The index of the the split to return.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class CSVRow:
    ...    id: str
    ...    data: str
    ...    first_element: str = F.split_part(_.data, delimiter=",", index=0)
    """
    return UnderscoreFunction("split_part", expr, delimiter, index + 1)


def strpos(expr: Any, substring: Any):
    """
    Returns the position of the first occurrence of substring in string.
    Returns -1 if substring is not found.

    Parameters
    ----------
    expr:
        The string to search for the substring in.
    substring:
        The substring to search for in the string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Email:
    ...   email: str
    ...   username_length: int = F.strpos(_.email, "@")
    """
    return UnderscoreFunction("strpos", expr, substring) - 1


def strrpos(expr: Any, substring: Any):
    """
    Returns the position of the last occurrence of substring in string.
    Returns -1 if substring is not found.

    Parameters
    ----------
    expr:
        The string to search for the substring in.
    substring:
        The substring to search for in the string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Email:
    ...   email: str
    ...   domain_length: int = F.strrpos(_.email, "@")
    """
    return UnderscoreFunction("strrpos", expr, substring) - 1


def str_contains(expr: Any, substring: Any):
    """
    Check if a string contains a substring.

    This is a convenience function that checks whether `substring` appears anywhere
    within the string `expr`. It returns a boolean value.

    Parameters
    ----------
    expr
        The string expression to search within.
    substring
        The substring to search for.

    Returns
    -------
    Boolean indicating whether `substring` is found in `expr`.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    email: str
    ...    is_gmail: bool = F.str_contains(_.email, "@gmail.com")
    ...    has_admin: bool = F.str_contains(_.email, "admin")
    """
    return strpos(expr, substring) >= 0


def chr(code: Underscore | Any):
    """
    Convert Unicode code point to character.

    Parameters
    ----------
    code
        The Unicode code point as integer.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Unicode:
    ...    id: str
    ...    code_point: int
    ...    character: str = F.chr(_.code_point)
    """
    return UnderscoreFunction("chr", code)


def lpad(string: Underscore | Any, size: Underscore | Any, padstring: Underscore | Any):
    """
    Left-pad string to specified length with pad string.

    Parameters
    ----------
    string
        The string to pad.
    size
        The target length.
    padstring
        The string to pad with.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class AccountID:
    ...    id: str
    ...    account_number: str
    ...    padded_id: str = F.lpad(_.account_number, 10, "0")
    """
    return UnderscoreFunction("lpad", string, size, padstring)


def rpad(string: Underscore | Any, size: Underscore | Any, padstring: Underscore | Any):
    """
    Right-pad string to specified length with pad string.

    Parameters
    ----------
    string
        The string to pad.
    size
        The target length.
    padstring
        The string to pad with.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class ProductCode:
    ...    id: str
    ...    base_code: str
    ...    formatted_code: str = F.rpad(_.base_code, 15, "-")
    """
    return UnderscoreFunction("rpad", string, size, padstring)


def word_stem(string: Underscore | Any):
    """
    Extract the stem of a word using basic stemming rules.

    Parameters
    ----------
    string
        The word to stem.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class TextProcessing:
    ...    id: str
    ...    word: str
    ...    stemmed_word: str = F.word_stem(_.word)
    """
    return UnderscoreFunction("word_stem", string)


########################################################################################################################
# URLs                                                                                                                 #
########################################################################################################################


def url_extract_protocol(expr: Any):
    """
    Extract the protocol from a URL.

    For example, the protocol of `https://www.google.com/cats` is `https`.

    Parameters
    ----------
    expr
        The URL to extract the protocol from.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Company:
    ...     id: int
    ...     website: str
    ...     protocol: str = F.url_extract_protocol(_.website)
    """
    return UnderscoreFunction("url_extract_protocol", expr)


def url_extract_host(expr: Any):
    """
    Extract the host from a URL.

    For example, the host of `https://www.google.com/cats` is `www.google.com`.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Company:
    ...     id: int
    ...     website: str
    ...     host: str = F.url_extract_host(_.website)
    """
    return UnderscoreFunction("url_extract_host", expr)


def url_extract_path(expr: Any):
    """Extract the path from a URL.

    For example, the host of `https://www.google.com/cats` is `/cats`.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Company:
    ...     id: int
    ...     website: str
    ...     path: str = F.url_extract_path(_.website)
    """
    return UnderscoreFunction("url_extract_path", expr)


########################################################################################################################
# Hash functions                                                                                                       #
########################################################################################################################


def spooky_hash_v2_32(expr: Any):
    """
    Compute the SpookyHash V2 32-bit hash of a string.
    This hash function is not cryptographically secure,
    but it is deterministic and fast.

    Parameters
    ----------
    expr
        A string feature to hash.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    name_hash: bytes = F.spooky_hash_v2_32(
    ...        F.string_to_bytes(_.name, "utf-8")
    ...    )
    """
    return UnderscoreFunction("spooky_hash_v2_32", expr)


def spooky_hash_v2_64(expr: Any):
    """
    Compute the SpookyHash V2 64-bit hash of a string.
    This hash function is not cryptographically secure,
    but it is deterministic and fast.

    Parameters
    ----------
    expr
        A string feature to hash.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    name: str
    ...    name_hash: bytes = F.spooky_hash_v2_64(
    ...        F.string_to_bytes(_.name, "utf-8")
    ...    )
    """
    return UnderscoreFunction("spooky_hash_v2_64", expr)


def md5(expr: Any):
    """
    Compute the MD5 hash of some bytes.

    Parameters
    ----------
    expr
        A bytes feature to hash.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    bytes_feature: bytes
    ...    md5_bytes: bytes = F.md5(_.bytes_feature)
    """
    return UnderscoreFunction("md5", expr)


def sha1(expr: Any):
    """
    Compute the SHA-1 hash of some bytes.

    Parameters
    ----------
    expr
        A bytes feature to hash.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    bytes_feature: bytes
    ...    sha1_bytes: bytes = F.sha1(_.bytes_feature)
    """
    return UnderscoreFunction("sha1", expr)


def sha256(expr: Any):
    """
    Compute the SHA-256 hash of some bytes.

    Parameters
    ----------
    expr
        A bytes feature to hash.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    bytes_feature: bytes
    ...    sha256_bytes: bytes = F.sha256(_.bytes_feature)
    """
    return UnderscoreFunction("sha256", expr)


def sha512(expr: Any):
    """
    Compute the SHA-512 hash of some bytes.

    Parameters
    ----------
    expr
        A bytes feature to hash.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    bytes_feature: bytes
    ...    sha512_bytes: bytes = F.sha512(_.bytes_feature)
    """
    return UnderscoreFunction("sha512", expr)


########################################################################################################################
# Misc                                                                                                                 #
########################################################################################################################


def coalesce(*vals: Any):
    """
    Return the first non-null entry

    Parameters
    ----------
    vals
        Expressions to coalesce. They can be a combination of underscores and literals,
        though types must be compatible (ie do not coalesce int and string).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    nickname: str | None
    ...    name: str | None
    ...    name_or_nickname: str = F.coalesce(_.name, _.nickname, "")
    """
    return UnderscoreFunction("coalesce", *vals)


def recover(*vals: Any):
    """
    Return the first valid entry. Functions like coalesce, but allows recovering from an upstream failure

    Parameters
    ----------
    vals
        Expressions to recover. They can be a combination of underscores and literals,
        though types must be compatible (ie do not recover int and string).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    potentially_error_causing_name: str | None
    ...    fallback_name: str
    ...    name: str = F.recover(_.potentially_error_causing_name, _.fallback_name)
    """
    return UnderscoreFunction("recover", *vals)


def is_not_null(expr: Any):
    """
    Check if a value is not null.

    Parameters
    ----------
    expr
        The value to check for nullity.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    nickname: str | None
    ...    nickname_not_missing: bool = F.is_not_null(_.nickname)
    """
    return ~is_null(expr)


def is_null(expr: Any):
    """
    Check if a value is null.

    Parameters
    ----------
    expr
        The value to check for nullity.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    nickname: str | None
    ...    missing_nickname: bool = F.is_null(_.nickname)
    """
    return UnderscoreFunction("is_null", expr)


class When:
    def __init__(self, parent: Then | None, condition: Any):
        super().__init__()
        self._then = parent
        self._condition = condition

    def then(self, value: Any) -> "Then":
        """The value to return if the condition is met.
        This method *must* be called after `.when(...)`.

        Parameters
        ----------
        value
            The value to return if the condition is met.
        """
        return Then(parent=self, value=value)


class Then:
    def __init__(self, parent: When, value: Any):
        super().__init__()
        self._when = parent
        self._value = value

    def when(self, condition: Any) -> When:
        """Add another condition to the conditional expression.

        After this method is called, it is expected that you will
        call `.then(...)` to specify the value to return if the
        condition is met.

        Parameters
        ----------
        condition
            The condition to evaluate.
        """
        return When(parent=self, condition=condition)

    def otherwise(self, default: Any) -> Any:
        """The default value to return if no conditions are met.

        Parameters
        ----------
        default
            The default value to return if no conditions are met.

        Returns
        -------
        Any
            The underscore expression. After this method has been called,
            you cannot add more conditions to the conditional expression.
        """
        result = default
        current: Then | None = self
        while current is not None:
            result = if_then_else(
                condition=current._when._condition,  # pyright: ignore[reportPrivateUsage]
                if_true=current._value,
                if_false=result,
            )
            current = current._when._then  # pyright: ignore[reportPrivateUsage]
        return result


def when(condition: Any) -> When:
    """Build a conditional expression.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    age: float
    ...    age_group: str = (
    ...      F.when(_.age < 1)
    ...       .then("baby")
    ...       .when(_.age < 3)
    ...       .then("toddler")
    ...       .when(_.age < 13)
    ...       .then("child")
    ...       .when(_.age < 18)
    ...       .then("teen")
    ...       .otherwise(F.cast(F.cast(F.floor(_.age / 10), int), str) + "0s")
    ...   )
    """
    return When(parent=None, condition=condition)


def if_then_else(condition: Underscore, if_true: Any, if_false: Any) -> Underscore:
    """
    Create a conditional expression, roughly equivalent to:

    ```
    if condition:
        return if_true
    else:
        return if_false
    ```

    Unlike a Python if/else, all three inputs `(condition, if_true, if_false)` are evaluated
    in parallel for all rows, and then the correct side is selected based on the result of
    the condition expression.

    Examples
    --------
    >>> from chalk import _
    >>> from chalk.features import features
    >>> @features
    ... class Transaction:
    ...    id: int
    ...    amount: int
    ...    risk_score: float = _.if_then_else(
    ...      _.amount > 10_000,
    ...      _.amount * 0.1,
    ...      _.amount * 0.05,
    ...    )
    """
    return UnderscoreFunction("if_else", condition, if_true, if_false)


KeyType = TypeVar("KeyType")
ValueType = TypeVar("ValueType")


def map_dict(
    d: dict[KeyType, ValueType],
    key: Underscore,
    *,
    default: ValueType | None,
):
    """
    Map a key to a value in a dictionary.

    Parameters
    ----------
    d
        The dictionary to map the key to a value in.
    key
        The key to look up in the dictionary.
    default
        The default value to return if the key is not found in the dictionary.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: int
    ...    merchant: str
    ...    merchant_risk_score: float = F.map_dict(
    ...        {"Amazon": 0.1, "Walmart": 0.08},
    ...        _.merchant,
    ...        default=0.,
    ...    )
    """
    if default is not None:
        return coalesce(map_get(d, key), default)
    return map_get(d, key)


def map_get(mapping: Mapping[KeyType, ValueType], key: Any):
    """
    Get the value for a key in a mapping.

    Parameters
    ----------
    mapping
        The mapping to get the value from.
    key
        The key to get the value for.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: int
    ...    merchant: str
    ...    merchant_risk_score: float = F.map_get(
    ...        {"Amazon": 0.1, "Walmart": 0.08},
    ...        _.merchant,
    ...    )
    """
    if isinstance(mapping, Underscore):
        return UnderscoreFunction("map_get", mapping, key)

    key_type = pa.scalar([k for k in mapping.keys()]).type.value_type
    value_type = pa.scalar([v for v in mapping.values()]).type.value_type
    map_type = pa.map_(key_type, value_type)
    return UnderscoreFunction("map_get", pa.scalar(mapping, type=map_type), key)


def map_from_arrays(keys: Underscore | Any, values: Underscore | Any):
    """
    Create a map from separate arrays of keys and values.

    Parameters
    ----------
    keys
        The array of keys.
    values
        The array of values.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: int
    ...    key_list: list[str]
    ...    value_list: list[str]
    ...    metadata: dict[str, str] = F.map_from_arrays(_.key_list, _.value_list)
    """
    return UnderscoreFunction("map_from_arrays", keys, values)


def map_keys(mapping: Underscore):
    """
    Get the keys of a map as a list.

    Parameters
    ----------
    mapping
        The map to get the keys from.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: int
    ...    metadata: dict[str, str]
    ...    metadata_keys: list[str] = F.map_keys(_.metadata)
    """
    return UnderscoreFunction("map_keys", mapping)


def map_values(mapping: Underscore):
    """
    Get the values of a map as a list.

    Parameters
    ----------
    mapping
        The map to get the values from.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: int
    ...    metadata: dict[str, float]
    ...    metadata_values: list[float] = F.map_values(_.metadata)
    """
    return UnderscoreFunction("map_values", mapping)


def struct_pack(mapping: Mapping[str, Underscore | Any]):
    """
    Construct a struct from a mapping of field names to values.

    Parameters
    ----------
    mapping
        The mapping of names to features to construct the struct from.

    Examples
    --------
    >>> import dataclasses
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @dataclasses.dataclass
    ... class TransactionInfo:
    ...    id: int
    ...    merchant: str
    >>> @features
    ... class Transaction:
    ...    id: int
    ...    merchant: str
    ...    transaction_info: TransactionInfo = F.struct_pack({
    ...        "id": _.id,
    ...        "merchant": _.merchant,
    ...    })
    """
    return UnderscoreFunction("struct_pack", list(mapping.keys()), *mapping.values())


def vertex_predict(
    body: Underscore | Any,
    *,
    endpoint: str,
    content_type: str | None = None,
    gcp_credentials_override: str | None = None,
    dedicated_endpoint_dns: str | None = None,
    method: Literal["rawPredict", "embedContent", "generateContent"] | None = None,
    api_host: str | None = None,
):
    """
    Runs a Vertex AI prediction on the specified endpoint, passing serialized bytes as input.

    Parameters
    ----------
    body
        Bytes feature to pass as the input to the Vertex AI endpoint.
    endpoint
        Full Vertex AI endpoint resource name. For ``method="rawPredict"`` (default) this is
        a deployed endpoint resource: ``projects/{project}/locations/{location}/endpoints/{endpoint_id}``.
        For ``method="embedContent"`` or ``"generateContent"`` this is a publisher model
        resource: ``projects/{project}/locations/{location}/publishers/{publisher}/models/{model}``.
    content_type
        Content type of the input (e.g. "application/json"). Optional.
    gcp_credentials_override
        Service account JSON key string. Falls back to ``CHALK_FUNCTION_GCP_AUTH_KEY``
        (base64-encoded SA JSON) or Application Default Credentials if not set.
    dedicated_endpoint_dns
        Dedicated endpoint DNS domain for Vertex AI dedicated endpoints.
        Retrieve from the ``dedicatedEndpointDns`` field on your endpoint resource.
        Example: ``"1234567890.us-central1-123456789.prediction.vertexai.goog"``
        When set, the gRPC connection uses this domain instead of the shared Vertex AI
        domain. Only valid with ``method="rawPredict"``.
    method
        Which Vertex AI RPC to invoke. ``"rawPredict"`` (default) calls the gRPC
        ``PredictionService.RawPredict`` against a deployed endpoint. ``"embedContent"`` and
        ``"generateContent"`` call the publisher REST endpoints
        ``https://<host>/v1/<endpoint>:embedContent`` and ``:generateContent`` respectively,
        with a bearer token minted from the configured GCP credentials. Body and response
        are passed through as opaque JSON bytes.
    api_host
        Override the REST API host used when ``method`` is ``"embedContent"`` or
        ``"generateContent"``. If unset, the host is derived from the endpoint's location:
        multi-region locations (``us``, ``eu``, ``asia``, ``global``) use
        ``aiplatform.<loc>.rep.googleapis.com``; specific regions use
        ``<loc>-aiplatform.googleapis.com``.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    encoded_vertex_data: bytes
    ...    prediction: float = F.vertex_predict(
    ...        _.encoded_vertex_data,
    ...        endpoint="projects/my-project/locations/us-central1/endpoints/1234567890",
    ...        content_type="application/json"
    ...    )
    """
    return UnderscoreFunction(
        "vertex_predict",
        body,
        endpoint=endpoint,
        content_type=content_type,
        gcp_credentials_override=gcp_credentials_override,
        dedicated_endpoint_dns=dedicated_endpoint_dns,
        method=method,
        api_host=api_host,
    )


def sagemaker_predict(
    body: Underscore | Any,
    *,
    endpoint: str,
    content_type: str | None = None,
    target_model: str | None = None,
    target_variant: str | None = None,
    aws_access_key_id_override: str | None = None,
    aws_secret_access_key_override: str | None = None,
    aws_session_token_override: str | None = None,
    aws_role_arn_override: str | None = None,
    aws_region_override: str | None = None,
    aws_profile_name_override: str | None = None,
    inference_component: str | None = None,
):
    """
    Runs a sagemaker prediction on the specified endpoint, passing in the serialized bytes as a feature.

    Parameters
    ----------
    body
        Bytes feature to be passed as the serialized input to the sagemaker endpoint.
    endpoint
        The name of the sagemaker endpoint.
    content_type
        The content type of the input data. If not specified, the content type will be inferred from the endpoint.
    target_model
        An optional argument which specifies the target model for the prediction.
        This should only be used for multimodel sagemaker endpoints.
    target_variant
        An optional argument which specifies the target variant for the prediction.
        This should only be used for multi variant sagemaker endpoints.
    aws_access_key_id_override
        An optional argument which specifies the AWS access key ID to use for the prediction.
    aws_secret_access_key_override
        An optional argument which specifies the AWS secret access key to use for the prediction.
    aws_session_token_override
        An optional argument which specifies the AWS session token to use for the prediction.
    aws_role_arn_override
        An optional argument which specifies a AWS role ARN that will be assumed to generate credentials for the prediction.
    aws_region_override
        An optional argument which specifies the AWS region to use for the prediction.
    aws_profile_name_override
        An optional argument which specifies the AWS profile name to use for the prediction
    inference_component
        Specify the inference component to use for the prediction.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    encoded_sagemaker_data: bytes
    ...    prediction: float = F.sagemaker_predict(
    ...        _.encoded_sagemaker_data,
    ...        endpoint="prediction-model_1.0.1_2024-09-16",
    ...        target_model="model_v2.tar.gz",
    ...        target_variant="blue"
    ...    )
    """
    return UnderscoreFunction(
        "sagemaker_predict",
        body,
        endpoint=endpoint,
        content_type=content_type,
        target_model=target_model,
        target_variant=target_variant,
        aws_access_key_id_override=aws_access_key_id_override,
        aws_secret_access_key_override=aws_secret_access_key_override,
        aws_session_token_override=aws_session_token_override,
        aws_role_arn_override=aws_role_arn_override,
        aws_region_override=aws_region_override,
        aws_profile_name_override=aws_profile_name_override,
        inference_component=inference_component,
    )


def bedrock_predict(
    body: Underscore | Any,
    *,
    model_id: str,
    content_type: str | None = None,
    accept: str | None = None,
    aws_access_key_id_override: str | None = None,
    aws_secret_access_key_override: str | None = None,
    aws_session_token_override: str | None = None,
    aws_role_arn_override: str | None = None,
    aws_region_override: str | None = None,
    aws_profile_name_override: str | None = None,
):
    """
    Invokes an AWS Bedrock model via ``InvokeModel``, passing in the serialized request body as a
    feature and returning the raw response body. This is the low-level building block; for Amazon
    Titan text embeddings prefer :func:`bedrock_embed`.

    Parameters
    ----------
    body
        Bytes feature containing the serialized, model-specific request body to send to Bedrock.
    model_id
        The Bedrock model id (or provisioned/custom model ARN) to invoke,
        e.g. ``"amazon.titan-embed-text-v2:0"``.
    content_type
        The MIME type of the request body. Defaults to ``application/json``.
    accept
        The desired MIME type of the response body. Defaults to ``application/json``.
    aws_access_key_id_override
        An optional argument which specifies the AWS access key ID to use for the request.
    aws_secret_access_key_override
        An optional argument which specifies the AWS secret access key to use for the request.
    aws_session_token_override
        An optional argument which specifies the AWS session token to use for the request.
    aws_role_arn_override
        An optional argument which specifies an AWS role ARN that will be assumed to generate credentials.
    aws_region_override
        An optional argument which specifies the AWS region to use for the request.
    aws_profile_name_override
        An optional argument which specifies the AWS profile name to use for the request.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Document:
    ...    id: str
    ...    request_body: bytes
    ...    raw_response: bytes = F.bedrock_predict(
    ...        _.request_body,
    ...        model_id="amazon.titan-embed-text-v2:0",
    ...    )
    """
    return UnderscoreFunction(
        "bedrock_predict",
        body,
        model_id=model_id,
        content_type=content_type,
        accept=accept,
        aws_access_key_id_override=aws_access_key_id_override,
        aws_secret_access_key_override=aws_secret_access_key_override,
        aws_session_token_override=aws_session_token_override,
        aws_role_arn_override=aws_role_arn_override,
        aws_region_override=aws_region_override,
        aws_profile_name_override=aws_profile_name_override,
    )


def bedrock_embed(
    input: Underscore | Any,
    *,
    model_id: str,
    dimensions: int | None = None,
    normalize: bool | None = None,
    aws_access_key_id_override: str | None = None,
    aws_secret_access_key_override: str | None = None,
    aws_session_token_override: str | None = None,
    aws_role_arn_override: str | None = None,
    aws_region_override: str | None = None,
    aws_profile_name_override: str | None = None,
):
    """
    Computes an Amazon Titan text embedding for ``input`` via AWS Bedrock and returns it as a
    vector. Assign the result to a :class:`~chalk.features.Vector` feature; the vector size must
    match the model output (Titan v2 defaults to 1024, or ``dimensions`` if specified; Titan v1
    returns 1536).

    Parameters
    ----------
    input
        String feature to embed.
    model_id
        The Bedrock Titan embedding model id, e.g. ``"amazon.titan-embed-text-v2:0"``.
    dimensions
        Optional output dimensionality (Titan v2 supports ``256``, ``512``, or ``1024``).
        When omitted, the model default is used.
    normalize
        Optional flag (Titan v2) controlling whether the returned embedding is normalized.
    aws_access_key_id_override
        An optional argument which specifies the AWS access key ID to use for the request.
    aws_secret_access_key_override
        An optional argument which specifies the AWS secret access key to use for the request.
    aws_session_token_override
        An optional argument which specifies the AWS session token to use for the request.
    aws_role_arn_override
        An optional argument which specifies an AWS role ARN that will be assumed to generate credentials.
    aws_region_override
        An optional argument which specifies the AWS region to use for the request.
    aws_profile_name_override
        An optional argument which specifies the AWS profile name to use for the request.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features, Vector
    >>> @features
    ... class Document:
    ...    id: str
    ...    content: str
    ...    embedding: Vector[1024] = F.bedrock_embed(
    ...        _.content,
    ...        model_id="amazon.titan-embed-text-v2:0",
    ...    )
    """
    return UnderscoreFunction(
        "bedrock_embed",
        input,
        model_id=model_id,
        dimensions=dimensions,
        normalize=normalize,
        aws_access_key_id_override=aws_access_key_id_override,
        aws_secret_access_key_override=aws_secret_access_key_override,
        aws_session_token_override=aws_session_token_override,
        aws_role_arn_override=aws_role_arn_override,
        aws_region_override=aws_region_override,
        aws_profile_name_override=aws_profile_name_override,
    )


_AWS_REGION_RE = re.compile(r"[a-z0-9-]+")
_GCP_KMS_KEY_RE = re.compile(
    r"projects/[^/?#\s]+/locations/[^/?#\s]+/keyRings/[^/?#\s]+/cryptoKeys/[^/?#\s]+(/cryptoKeyVersions/[^/?#\s]+)?"
)


class _KmsKwargs(TypedDict):
    key_id: str | None
    encryption_context: str | None
    aws_region_override: str | None


def _kms_kwargs(
    key_id: str | None,
    encryption_context: Mapping[str, str] | None,
    aws_region_override: str | None,
) -> _KmsKwargs:
    if key_id is not None and not isinstance(key_id, str):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"F.kms_decrypt(): key_id must be a string or None, got {type(key_id)}")
    if key_id == "":
        raise ValueError("F.kms_decrypt(): key_id cannot be empty")
    if encryption_context is not None:
        if not isinstance(encryption_context, Mapping):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(
                f"F.kms_decrypt(): encryption_context must be a mapping of str to str, got {type(encryption_context)}"
            )
        for k, v in encryption_context.items():
            if not isinstance(k, str) or not isinstance(v, str):  # pyright: ignore[reportUnnecessaryIsInstance]
                raise TypeError(
                    f"F.kms_decrypt(): encryption_context must be a mapping of str to str, got key {k!r} with value {v!r}"
                )
        if key_id is not None and key_id.startswith("projects/"):
            raise ValueError("F.kms_decrypt(): encryption_context is only supported for AWS KMS keys")
    if key_id is not None and key_id.startswith("projects/") and not _GCP_KMS_KEY_RE.fullmatch(key_id):
        raise ValueError(
            f"F.kms_decrypt(): a Google Cloud KMS key_id must look like projects/<p>/locations/<l>/keyRings/<r>/cryptoKeys/<k>, got {key_id!r}"
        )
    if aws_region_override is not None and not _AWS_REGION_RE.fullmatch(aws_region_override):
        raise ValueError(f"F.kms_decrypt(): aws_region_override is not a valid AWS region: {aws_region_override!r}")
    # Canonical JSON so the plan is stable regardless of dict order.
    encryption_context_json = (
        json.dumps(dict(encryption_context), sort_keys=True, separators=(",", ":")) if encryption_context else None
    )
    return {
        "key_id": key_id,
        "encryption_context": encryption_context_json,
        "aws_region_override": aws_region_override,
    }


def kms_decrypt(
    ciphertext: Underscore | Any,
    *,
    key_id: str | None = None,
    encryption_context: Mapping[str, str] | None = None,
    aws_region_override: str | None = None,
):
    """
    Decrypts ``ciphertext`` with a cloud KMS key and returns the plaintext as ``bytes``.

    The call is authenticated as the identity the engine runs under (its service account or IAM
    role), which must be allowed to decrypt with the key. KMS is called once per row, so for
    high-volume features prefer :func:`kms_envelope_decrypt`.

    The provider is chosen from ``key_id``: a ``projects/.../cryptoKeys/...`` resource name selects
    Google Cloud KMS (where ``key_id`` is required); anything else, or no ``key_id``, selects AWS
    KMS (AWS symmetric ciphertexts embed their key).

    Parameters
    ----------
    ciphertext
        A ``bytes`` feature holding the ciphertext blob, or a ``str`` feature holding its standard
        base64 encoding.
    key_id
        The KMS key to decrypt with.
    encryption_context
        AWS only: the encryption context the ciphertext was encrypted with.
    aws_region_override
        AWS only: the region of the key. Defaults to the engine's ``AWS_REGION``.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Account:
    ...    id: str
    ...    encrypted_ssn: bytes
    ...    ssn: bytes = F.kms_decrypt(
    ...        _.encrypted_ssn,
    ...        key_id="arn:aws:kms:us-east-1:123456789012:key/11111111-2222-3333-4444-555555555555",
    ...    )
    """
    return UnderscoreFunction("kms_decrypt", ciphertext, **_kms_kwargs(key_id, encryption_context, aws_region_override))


def kms_envelope_decrypt(
    ciphertext: Underscore | Any,
    data_key_ciphertext: Underscore | Any,
    *,
    key_id: str | None = None,
    encryption_context: Mapping[str, str] | None = None,
    aws_region_override: str | None = None,
):
    """
    Decrypts an envelope-encrypted value and returns the plaintext as ``bytes``.

    Each row carries a ``ciphertext`` and the ``data_key_ciphertext`` it was encrypted with: a data
    key wrapped by a cloud KMS key. The engine unwraps each distinct data key through KMS once
    (cached in memory for an hour by default) and decrypts the row locally with AES-ECB/PKCS7, the
    scheme a JVM ``Cipher.getInstance("AES")`` produces. KMS traffic scales with the number of data
    keys, not rows.

    Both inputs are ``bytes`` features holding the raw blobs, or both are ``str`` features holding
    their standard base64 encodings. The keyword arguments describe the KMS key that wraps the
    data keys and behave as in :func:`kms_decrypt`. Use :func:`bytes_to_string` for text values.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Account:
    ...    id: str
    ...    encrypted_ssn: bytes
    ...    encrypted_data_key: bytes
    ...    ssn: str = F.bytes_to_string(
    ...        F.kms_envelope_decrypt(_.encrypted_ssn, _.encrypted_data_key),
    ...        "utf-8",
    ...    )
    """
    return UnderscoreFunction(
        "kms_envelope_decrypt",
        ciphertext,
        data_key_ciphertext,
        **_kms_kwargs(key_id, encryption_context, aws_region_override),
    )


def _openai_strict_json_schema(schema: Mapping[str, Any]) -> dict[str, Any]:
    """Recursively rewrite a JSON Schema (as produced by pydantic) to satisfy OpenAI's
    Structured Outputs strict mode, which pydantic does not enforce on its own: every object
    must set ``additionalProperties: false``, and every property must be listed in
    ``required`` — including ones pydantic considers optional, which strict mode instead
    expresses as a nullable type (pydantic already emits these as an ``anyOf`` with ``null``,
    so listing them in ``required`` doesn't change what values are actually accepted).
    """
    schema = dict(schema)
    if schema.get("type") == "object" and "properties" in schema:
        schema["additionalProperties"] = False
        schema["required"] = list(schema["properties"].keys())
        schema["properties"] = {k: _openai_strict_json_schema(v) for k, v in schema["properties"].items()}
    if "items" in schema:
        schema["items"] = _openai_strict_json_schema(schema["items"])
    if "anyOf" in schema:
        schema["anyOf"] = [_openai_strict_json_schema(s) for s in schema["anyOf"]]
    # pydantic v2 nests shared sub-model schemas under "$defs"; v1 used "definitions".
    for defs_key in ("$defs", "definitions"):
        if defs_key in schema:
            schema[defs_key] = {k: _openai_strict_json_schema(v) for k, v in schema[defs_key].items()}
    return schema


def _pydantic_model_response_format(model_cls: type) -> dict[str, Any]:
    """Build an OpenAI/vLLM `response_format` dict from a pydantic model class, supporting
    both pydantic v2 (`model_json_schema`) and v1 (`schema`) — chalkpy's own dependency range
    (`pydantic>=1.0.0,<3`) spans both, so this can't assume v2's newer method name exists.
    """
    if hasattr(model_cls, "model_json_schema"):  # pydantic v2
        raw_schema = model_cls.model_json_schema()
    elif hasattr(model_cls, "schema"):  # pydantic v1
        raw_schema = model_cls.schema()
    else:
        raise TypeError(
            f"response_format model {model_cls!r} has neither `model_json_schema` (pydantic v2) "
            + "nor `schema` (pydantic v1) — is this actually a pydantic BaseModel subclass?"
        )
    return {
        "type": "json_schema",
        "json_schema": {
            "name": model_cls.__name__,
            "schema": _openai_strict_json_schema(raw_schema),
            "strict": True,
        },
    }


def _coerce_response_format(response_format: Any) -> Underscore | str | None:
    """Accepts, in order of expected common use:
    - a pydantic BaseModel *class* (not instance) — mirrors OpenAI's own Python SDK convention
      of passing `response_format=SomeModel` directly; converted to a strict-mode JSON Schema.
    - a plain dict already shaped like an OpenAI/vLLM `response_format` value (e.g.
      `{"type": "json_object"}`), serialized as-is.
    - a raw JSON string, for full manual control — passed through unchanged.
    - an Underscore (a column reference), for a per-row value — passed through unchanged.
    """
    if response_format is None or isinstance(response_format, (Underscore, str)):
        return response_format
    if isinstance(response_format, Mapping):
        return json.dumps(response_format)
    if isinstance(response_format, type):
        return json.dumps(_pydantic_model_response_format(response_format))
    raise TypeError(
        "response_format must be a pydantic BaseModel class, a dict, a JSON string, or an "
        + f"Underscore column reference, got {type(response_format)!r}"
    )


def _coerce_json_arg(value: Any) -> Underscore | str | None:
    """Accepts a dict (serialized as-is), a raw JSON string, or an Underscore column reference —
    for arguments whose target is a plain JSON object (not a schema), unlike response_format.
    """
    if value is None or isinstance(value, (Underscore, str)):
        return value
    if isinstance(value, Mapping):
        return json.dumps(value)
    raise TypeError(f"expected a dict, a JSON string, or an Underscore column reference, got {type(value)!r}")


def openai_complete(
    prompt: Underscore | str,
    model: Underscore | str | None = None,
    api_server: Underscore | str | None = None,
    api_key: Underscore | str | None = None,
    max_tokens: Underscore | int | None = None,
    temperature: Underscore | float | None = None,
    service_tier: Underscore | str | None = None,
    response_format: Underscore | str | Mapping[str, Any] | type | None = None,
    chat_template_kwargs: Underscore | str | Mapping[str, Any] | None = None,
):
    """
    Makes a completion request to OpenAI's chat API and returns the response.

    This is a blocking expression that calls OpenAI's API during feature computation.
    The response includes the completion text along with token usage statistics.

    Parameters
    ----------
    prompt
        The prompt text to send to the model.
    model
        The OpenAI model to use (e.g., "gpt-4", "gpt-3.5-turbo"). Defaults to
        ``gpt-3.5-turbo`` when omitted.
    api_server
        Base URL of an OpenAI-compatible endpoint (e.g. ``https://api.openai.com/v1``);
        ``/chat/completions`` is appended. When omitted, falls back to the
        ``OPENAI_BASE_URL`` environment variable on the execution host, then to the
        default OpenAI endpoint.

        To route requests through Chalk's AI router instead of calling OpenAI directly,
        point this (or ``OPENAI_BASE_URL``) at your Chalk API server, e.g.
        ``https://api.chalk.ai``. If your Chalk API host is not ``api.chalk.ai``, use your
        own API server host in its place. It is in the ``apiServer`` field of
        ``chalk config --format json``.
    api_key
        The OpenAI API key to use for authentication. When omitted, falls back to the
        ``OPENAI_API_KEY`` environment variable on the execution host, so the secret
        does not have to be threaded through feature data.
    max_tokens
        The maximum number of tokens to generate in the completion.
    temperature
        The sampling temperature to use, between 0 and 2. Higher values make
        output more random, lower values make it more deterministic.
    service_tier
        Optional OpenAI service tier (e.g. ``"flex"`` for cheaper, higher-latency
        processing, or ``"priority"``/``"auto"``). When omitted, OpenAI's default
        tier is used. Flex requests use a longer request timeout.

        Note that ``"flex"`` is only supported on OpenAI's reasoning models (e.g.
        ``o3``, ``o4-mini``, and ``gpt-5``-class models) — it is **not** supported on the
        default ``gpt-3.5-turbo`` or the ``gpt-4*`` chat models. Passing ``"flex"`` with an
        unsupported model causes OpenAI to reject the request, which surfaces as a ``null``
        result. Set a flex-capable ``model`` when using this tier.
    response_format
        Constrains the completion to match a schema, using OpenAI's Structured Outputs (also
        honored by vLLM's OpenAI-compatible server for grammar-constrained decoding) instead of
        hoping a prompt instruction like "respond with only JSON" is followed. Accepts:

        - a pydantic ``BaseModel`` *class* (not an instance) — mirrors OpenAI's own Python SDK
          convention of passing ``response_format=SomeModel`` directly; converted to a
          strict-mode JSON Schema automatically.
        - a plain ``dict`` already shaped like a ``response_format`` value, e.g.
          ``{"type": "json_object"}`` for legacy JSON mode.
        - a raw JSON string, for full manual control over the schema OpenAI/vLLM receives.
    chat_template_kwargs
        Extra kwargs forwarded into the tokenizer's chat-template rendering — a vLLM-specific
        extension (ignored by real OpenAI), most commonly used to disable a Qwen3-style
        reasoning/"thinking" mode, e.g. ``{"enable_thinking": False}``. Accepts a dict or a raw
        JSON string.

    Returns
    -------
    A struct containing:
        - completion: The generated text response
        - prompt_tokens: Number of tokens in the prompt
        - completion_tokens: Number of tokens in the completion
        - total_tokens: Total tokens used (prompt + completion)
        - model: The model used for the completion
        - finish_reason: Why the completion stopped (e.g., "stop", "length")
        - ratelimit_remaining_tokens: Tokens remaining in the current rate-limit window,
          from OpenAI's ``x-ratelimit-remaining-tokens`` response header. Null when the
          upstream does not return it.
        - ratelimit_remaining_requests: Requests remaining in the current rate-limit
          window, from ``x-ratelimit-remaining-requests``. Null when not provided.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Document:
    ...    id: str
    ...    content: str
    ...    # api_key/api_server resolved from OPENAI_API_KEY / OPENAI_BASE_URL env vars
    ...    summary: str = F.openai_complete(
    ...        prompt=_.content,
    ...        model="gpt-4",
    ...        max_tokens=100,
    ...        temperature=0.7,
    ...    ).completion
    """
    coerced_response_format = _coerce_response_format(response_format)
    coerced_chat_template_kwargs = _coerce_json_arg(chat_template_kwargs)
    return UnderscoreFunction(
        "openai_complete",
        prompt,
        model=model,
        api_server=api_server,
        api_key=api_key,
        max_tokens=max_tokens,
        temperature=temperature,
        service_tier=service_tier,
        response_format=coerced_response_format,
        chat_template_kwargs=coerced_chat_template_kwargs,
    )


def openai_embed(
    input: Underscore | str,
    model: Underscore | str | None = None,
    api_server: Underscore | str | None = None,
    api_key: Underscore | str | None = None,
    dimensions: Underscore | int | None = None,
):
    """
    Makes an embedding request to OpenAI's embeddings API and returns the response.

    This is a blocking expression that calls OpenAI's API during feature computation.
    The response includes the embedding vector along with token usage statistics.

    Parameters
    ----------
    input
        The text to embed.
    model
        The OpenAI embedding model to use (e.g., ``"text-embedding-3-small"``).
        Defaults to OpenAI's default embedding model when omitted.
    api_server
        Base URL of an OpenAI-compatible endpoint (e.g. ``https://api.openai.com/v1``);
        ``/embeddings`` is appended. When omitted, falls back to the
        ``OPENAI_BASE_URL`` environment variable on the execution host, then to the
        default OpenAI endpoint.

        To route requests through Chalk's AI router instead of calling OpenAI directly,
        point this (or ``OPENAI_BASE_URL``) at your Chalk API server, e.g.
        ``https://api.chalk.ai``. If your Chalk API host is not ``api.chalk.ai``, use your
        own API server host in its place. It is in the ``apiServer`` field of
        ``chalk config --format json``.
    api_key
        The OpenAI API key to use for authentication. When omitted, falls back to the
        ``OPENAI_API_KEY`` environment variable on the execution host, so the secret
        does not have to be threaded through feature data.
    dimensions
        Optional output dimensionality for models that support shortening embeddings
        (e.g. ``text-embedding-3-small``/``-large``). When omitted, the model default
        dimensionality is used.

    Returns
    -------
    A struct containing:
        - embedding: The embedding vector, as a list of floats
        - prompt_tokens: Number of tokens in the input
        - total_tokens: Total tokens used
        - model: The model used for the embedding

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Document:
    ...    id: str
    ...    content: str
    ...    # api_key/api_server resolved from OPENAI_API_KEY / OPENAI_BASE_URL env vars
    ...    embedding: list[float] = F.openai_embed(
    ...        input=_.content,
    ...        model="text-embedding-3-small",
    ...    ).embedding
    """
    return UnderscoreFunction(
        "openai_embed",
        input,
        model=model,
        api_server=api_server,
        api_key=api_key,
        dimensions=dimensions,
    )


def ai_classify(
    text: Underscore | str,
    question: str,
    labels: Sequence[str],
    *,
    url: str,
    model: str | None = None,
    api_key: str | None = None,
    api: Literal["chat", "completions"] | None = None,
    max_tokens: int | None = None,
    chat_template_kwargs: str | Mapping[str, Any] | None = None,
    extra_body: str | Mapping[str, Any] | None = None,
    timeout_seconds: float | None = None,
    max_concurrency: int | None = None,
    prompts_per_request: int | None = None,
    descriptions: Sequence[str] | None = None,
    prompt: str | None = None,
    choice_constraint: Literal["structured_outputs", "guided_choice", "none"] | None = None,
):
    """
    Classifies ``text`` into one of ``labels`` with a model, the feature-expression form of
    ChalkSQL's ``ai_classify``: the same arguments give the same label, null and error behavior.

    This is a blocking expression that calls the model during feature computation. Every
    argument but ``text`` must be a constant.

    Parameters
    ----------
    text
        The text to classify.
    question
        What to classify the text by, e.g. ``"Is this email phishing, spam or benign?"``.
        A ``chalk-encoder`` classifier ignores it.
    labels
        The distinct labels to choose from. For a ``chalk-encoder`` url, these are names from
        the model's ``id2label``.
    url
        Where the model runs:

        - an OpenAI-compatible server such as vLLM, e.g. ``http://vllm:8000/v1``;
        - ``chalk-llm://...`` or ``chalk-llm+grpc://...`` for a Chalk LLM engine;
        - ``chalk-encoder://local?model_dir=...`` for a fine-tuned encoder classifier run in
          process, or ``chalk-encoder+grpc[s]://host:port?model=<name>[&auth=chalk]`` for one
          served by a ``cl_encoder_server`` scaling group.
    model
        The model name an OpenAI-compatible server expects. Unused by ``chalk-encoder`` urls.
    api_key
        The server's API key.
    api
        ``"chat"`` (the default) for ``/chat/completions`` or ``"completions"`` for a raw prompt.
    max_tokens
        The most tokens a label may take; defaults to 32.
    chat_template_kwargs
        A JSON object (or a dict, serialized for you) sent as the request's ``chat_template_kwargs``,
        e.g. ``{"enable_thinking": False}``.
    extra_body
        A JSON object (or a dict) of further request-body fields.
    timeout_seconds
        The per-request timeout.
    max_concurrency
        The most requests in flight to this url and model.
    prompts_per_request
        With ``max_concurrency`` and ``api="completions"``, how many rows one request may carry.
    descriptions
        One description per label, listed with the labels in the prompt.
    prompt
        The prompt template: ``{text}``, ``{question}`` and ``{categories}`` are substituted.
    choice_constraint
        How decoding is constrained to the labels: ``"structured_outputs"`` (the default),
        ``"guided_choice"`` or ``"none"``.

    Returns
    -------
    The chosen label, or null where ``text`` is null or the model answers none of the labels.
    A failed model call fails the query.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Email:
    ...    id: str
    ...    body: str
    ...    verdict: str = F.ai_classify(
    ...        _.body,
    ...        "Is this email benign, phishing or spam?",
    ...        ["benign", "phishing", "spam"],
    ...        url="chalk-encoder+grpcs://email-sec.internal:443?model=email-sec&auth=chalk",
    ...    )
    """
    if isinstance(chat_template_kwargs, Mapping):
        chat_template_kwargs = json.dumps(chat_template_kwargs)
    if isinstance(extra_body, Mapping):
        extra_body = json.dumps(extra_body)
    return UnderscoreFunction(
        "ai_classify",
        text,
        question,
        json.dumps(list(labels)),
        url=url,
        model=model,
        api_key=api_key,
        api=api,
        max_tokens=max_tokens,
        chat_template_kwargs=chat_template_kwargs,
        extra_body=extra_body,
        timeout_seconds=timeout_seconds,
        max_concurrency=max_concurrency,
        prompts_per_request=prompts_per_request,
        descriptions=None if descriptions is None else json.dumps(list(descriptions)),
        prompt=prompt,
        choice_constraint=choice_constraint,
    )


def chalk_encoder(
    text: Underscore | str,
    *,
    url: str,
    labels: Sequence[str],
):
    """
    Classifies ``text`` with a fine-tuned encoder classifier and returns the most probable of
    ``labels`` with its probability. Use :func:`ai_classify` for just the label.

    This is a blocking expression that calls the classifier during feature computation.

    Parameters
    ----------
    text
        The text to classify.
    url
        A ``chalk-encoder://local?model_dir=...`` url, for a model run in process, or a
        ``chalk-encoder+grpc[s]://host:port?model=<name>[&auth=chalk]`` url, for one served by a
        ``cl_encoder_server`` scaling group. Must be a constant.
    labels
        Names from the model's ``id2label``. Must be a constant.

    Returns
    -------
    A struct containing:
        - label_index: The index into ``labels`` of the most probable label
        - probability: That label's probability, renormalized over ``labels``
        - error: The failure message when the call failed, else null

    The struct is null where ``text`` is null.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Email:
    ...    id: str
    ...    body: str
    ...    verdict_probability: float = F.chalk_encoder(
    ...        _.body,
    ...        url="chalk-encoder+grpcs://email-sec.internal:443?model=email-sec&auth=chalk",
    ...        labels=["benign", "phishing", "spam"],
    ...    ).probability
    """
    return UnderscoreFunction("chalk_encoder", url, json.dumps(list(labels)), text)


def prompt_jev(
    state: Underscore | str,
    questions: Underscore | str | Mapping[str, Any],
    model: Underscore | str | None = None,
    api_server: Underscore | str | None = None,
    api_key: Underscore | str | None = None,
):
    """
    Asks Jev's structured-decision API a set of typed questions about ``state`` and returns
    the answers alongside usage statistics.

    This is a blocking expression that calls Jev's ``POST /v1/systemone`` endpoint during
    feature computation. Every question is answered in one request.

    Parameters
    ----------
    state
        The text the questions are asked about, e.g. a support message or a transaction
        description.
    questions
        The questions, keyed by a stable id of your choosing. Each value is an object with a
        ``type`` of ``"noul"`` (yes/no probability), ``"choice"`` (pick one of ``criteria``) or
        ``"score"`` (position on an ordered ``criteria`` scale), plus ``instructions`` and, for
        ``choice``/``score``, ``criteria``. Pass a ``dict`` and it is serialized to JSON for you,
        or pass a pre-serialized JSON string (or an expression producing one).
    model
        The Jev model to use. Defaults to ``jev-latest`` when omitted.
    api_server
        Base URL of the Jev API (e.g. ``https://api.typesafe.ai/v1``); ``/systemone`` is appended.
        When omitted, falls back to the ``JEV_BASE_URL`` environment variable on the execution
        host, then to the public endpoint.
    api_key
        The Jev API key. When omitted, falls back to the ``JEV_API_KEY`` environment variable
        on the execution host, so the secret does not have to be threaded through feature data.

    Returns
    -------
    A struct containing:
        - answers: The response's ``answers`` object as a JSON string, keyed by question id.
          A ``noul`` answer carries ``noul`` (yes probability); a ``choice`` answer carries
          ``choice``, ``probabilities`` and ``confidence``; a ``score`` answer carries ``score``,
          ``legend``, ``probabilities`` and ``confidence``. Extract fields with the JSON
          functions, e.g. ``F.json_value``.
        - model: The model that produced the answers
        - input_tokens: Number of input tokens billed
        - output_tokens: Number of output tokens billed
        - error: The failure message when the request failed, else null

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Ticket:
    ...    id: str
    ...    body: str
    ...    # api_key resolved from the JEV_API_KEY env var
    ...    triage: str = F.prompt_jev(
    ...        state=_.body,
    ...        questions={
    ...            "urgent": {"type": "noul", "instructions": "Does this message express urgency?"},
    ...            "topic": {
    ...                "type": "choice",
    ...                "instructions": "What is this message about?",
    ...                "criteria": {"billing": "payments and invoices", "bug": "product defects"},
    ...            },
    ...        },
    ...    ).answers
    ...    is_urgent: float = F.json_value(_.triage, "$.urgent.noul")
    """
    if isinstance(questions, Mapping):
        questions = json.dumps(questions)
    # `model`, `api_server` and `api_key` are named parameters of the engine's overload
    # (`prompt_jev(state, questions, model=..., api_server=..., api_key=...)`), so they
    # must travel as keywords: passed positionally the engine rejects the call with
    # "called with 5 positional inputs but it wants 2".
    return UnderscoreFunction(
        "prompt_jev",
        state,
        questions,
        model=model,
        api_server=api_server,
        api_key=api_key,
    )


def decision_complete(
    state: Underscore | str,
    questions: Underscore | str | Mapping[str, Any],
    model: Underscore | str | None = None,
    api_server: Underscore | str | None = None,
    api_key: Underscore | str | None = None,
):
    """
    Alias of :func:`prompt_jev`: ask Jev's structured-decision API typed questions about
    ``state`` and get the typed answers back, the decision-model counterpart of a chat
    completion.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Ticket:
    ...    id: str
    ...    body: str
    ...    triage: str = F.decision_complete(
    ...        state=_.body,
    ...        questions={"urgent": {"type": "noul", "instructions": "Does this message express urgency?"}},
    ...    ).answers
    """
    return prompt_jev(state, questions, model=model, api_server=api_server, api_key=api_key)


def fetch_file(
    uri: Underscore | str,
):
    """
    Downloads a file from object storage (gs://, s3://, abfs://) and returns the raw bytes.
    Returns null on error.

    This is a blocking expression that fetches files during feature computation.

    Parameters
    ----------
    uri
        The object storage URI to download from (e.g., "gs://bucket/path", "s3://bucket/key").

    Returns
    -------
    The raw bytes of the downloaded file, or null on error.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Document:
    ...    id: str
    ...    uri: str
    ...    content: bytes = F.fetch_file(_.uri)
    """
    return UnderscoreFunction("fetch_file", uri)


def read_secret(name: str):
    """
    Reads a secret by name from Chalk's secret manager.

    Parameters
    ----------
    name
        The secret name as registered in your Chalk environment.

    Returns
    -------
    The secret value.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import features
    >>> @features
    ... class APIClient:
    ...     id: str
    ...     api_key: str = F.read_secret("openai_api_key")
    """
    return UnderscoreFunction("read_secret", name)


def fetch_file_raw(
    uri: Underscore | str,
):
    """
    Downloads a file from object storage (gs://, s3://, abfs://) and returns a struct
    with data, success, error, and metadata.

    This is a blocking expression that fetches files during feature computation.

    Parameters
    ----------
    uri
        The object storage URI to download from (e.g., "gs://bucket/path", "s3://bucket/key").

    Returns
    -------
    A struct containing:
        - data: The raw bytes of the downloaded file
        - success: Whether the download succeeded
        - error: Error message if the download failed
        - content_length: The size of the downloaded file in bytes
        - content_type: The MIME type of the downloaded file
        - uri: The URI that was downloaded

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Document:
    ...    id: str
    ...    uri: str
    ...    content: bytes = F.fetch_file_raw(_.uri).data
    ...    download_success: bool = F.fetch_file_raw(_.uri).success
    """
    return UnderscoreFunction("fetch_file_raw", uri)


def json_value(expr: Underscore, path: Union[str, Underscore]):
    """
    Extract structured data from a JSON string feature using a JSONPath expression.

    Parameters
    ----------
    expr
        The JSON string feature to query.
    path
        The JSONPath-like expression to extract the scalar from the JSON feature.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> from dataclasses import dataclass
    >>> @dataclass
    ... class Message:
    ...    content: str
    ...    sender: str
    ...    comments: List[str]
    >>> @features
    ... class User:
    ...    id: str
    ...    profile: str
    ...    favorite_color: str = F.json_value(_.profile, "$.prefs.color")
    ...    messages: List[Message] = F.json_value(_.profile, "$.messages")
    """

    return UnderscoreFunction("get_json_value", expr, path)


def json_value_strict(expr: Underscore, path: Union[str, Underscore]):
    """
    Extract structured data from a JSON string feature using a JSONPath expression,
    with strict error reporting for invalid JSON.

    Unlike `json_value`, this function records errors when JSON parsing fails,
    making it suitable for streaming resolvers where error attribution is important.

    Parameters
    ----------
    expr
        The JSON string feature to query.
    path
        The JSONPath-like expression to extract the scalar from the JSON feature.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    profile: str
    ...    # Use json_value_strict in streaming resolvers to get error reporting
    ...    favorite_color: str = F.json_value_strict(_.profile, "$.prefs.color")
    """

    return UnderscoreFunction("get_json_value_strict", expr, path)


def json_extract_array(expr: Underscore, path: Union[str, Underscore]):
    """
    Extract an array from a JSON string feature using a JSONPath expression. The value of the referenced path must be a JSON
    node containing an array, or a wildcard object match like: $some_path[*].some_object_property.

    Only arrays of strings, bools, numbers, and nulls are supported. If the array contains objects, the function will
    return 'null'.

    Parameters
    ----------
    expr
        The JSON string feature to query.
    path
        The JSONPath-like expression to extract the array from the JSON feature.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    profile: str
    ...    favorite_categories: list[str] = F.json_extract_array(_.profile, "$.prefs.favorite_categories")
    """

    return UnderscoreFunction("json_extract_array", expr, path)


def jsonify(expr: Underscore):
    """
    Convert an arbitrary value into a JSON string.

    Parameters
    ----------
    expr
        The value to jsonify.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    profile: str
    ...    info_as_json: str = F.jsonify(F.struct_pack({"id": _.id, "profile": _.profile}))
    """

    return UnderscoreFunction("jsonify", expr)


def json_parse(expr: Underscore) -> Underscore:
    """
    Converts a string-valued expression into a json-valued expression by parsing it.
    Missing string inputs (`null`) become missing JSON outputs; this is different from
    holding the `null` JSON value.

    This function raises a fatal exception if the input is a string containing invalid JSON.

    To convert a JSON value back into a string, use `json_stringify`.

    Parameters
    ----------
    expr
        The expression containing a string value to parse.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    profile_stats_encoded: str
    ...    profile_stats: JSON = F.json_parse(_.profile_stats_encoded)
    """
    return UnderscoreFunction("json_parse", expr)


def json_stringify(expr: Underscore) -> Underscore:
    """
    Converts a JSON-valued expression into the corresponding encoded string.

    To parse the returned string value back into a JSON value, use `json_parse`.

    A null input will produce a null output.
    An input containing the `null` JSON value will produce the string `"null"` as output.

    Parameters
    ----------
    expr
        The expression containing a JSON value to be converted back to a string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    profile_stats: JSON
    ...    profile_stats_encoded: str = F.json_stringify(_.profile_stats_encoded)
    """

    return UnderscoreFunction("json_stringify", expr)


def json_format(expr: Underscore) -> Underscore:
    """
    Converts a JSON-valued expression into the corresponding encoded string.
    This is an alias for `json_stringify`.

    To parse the returned string value back into a JSON value, use `json_parse`.

    A null input will produce a null output.
    An input containing the `null` JSON value will produce the string `"null"` as output.

    Parameters
    ----------
    expr
        The expression containing a JSON value to be converted back to a string.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    profile_stats: JSON
    ...    profile_stats_encoded: str = F.json_stringify(_.profile_stats_encoded)
    """

    return json_stringify(expr)


def gunzip(expr: Underscore):
    """
    Decompress a GZIP-compressed bytes feature.

    Parameters
    ----------
    expr
        The GZIP-compressed bytes feature to decompress.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    compressed_data: bytes
    ...    decompressed_data: bytes = F.gunzip(_.compressed_data)
    """
    return UnderscoreFunction("gunzip", expr)


def from_snappy(expr: Underscore):
    """
    Decompress a snappy compressed bytes feature.

    Parameters
    ----------
    expr
        The snappy compressed bytes feature to decompress.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    compressed_data: bytes
    ...    decompressed_data: bytes = F.from_snappy(_.compressed_data)
    """
    return UnderscoreFunction("from_snappy", expr)


def to_snappy(expr: Underscore):
    """
    Snappy-compress a bytes feature. The inverse of `from_snappy`.

    Parameters
    ----------
    expr
        The bytes feature to compress.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    raw_data: bytes
    ...    compressed_data: bytes = F.to_snappy(_.raw_data)
    """
    return UnderscoreFunction("to_snappy", expr)


def cosine_similarity(a: Underscore, b: Underscore):
    """
    Compute the cosine similarity between two vectors.

    Parameters
    ----------
    a
        The first vector.
    b
        The second vector.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    embedding: Vector[1536]
    >>> @features
    ... class Merchant:
    ...    id: str
    ...    embedding: Vector[1536]
    >>> @features
    ... class UserMerchant:
    ...    id: str
    ...    user_id: User.id
    ...    user: User
    ...    merchant_id: Merchant.id
    ...    merchant: Merchant
    ...    similarity: float = F.cosine_similarity(_.user.embedding, _.merchant.embedding)
    """
    return UnderscoreFunction("cosine_similarity_vector", a, b)


def dot_product(a: Underscore, b: Underscore):
    """
    Compute the dot product between two vectors.

    Parameters
    ----------
    a
        The first vector.
    b
        The second vector.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    embedding: Vector[1536]
    >>> @features
    ... class Merchant:
    ...    id: str
    ...    embedding: Vector[1536]
    >>> @features
    ... class UserMerchant:
    ...    id: str
    ...    user_id: User.id
    ...    user: User
    ...    merchant_id: Merchant.id
    ...    merchant: Merchant
    ...    dot_product: float = F.dot_product(_.user.embedding, _.merchant.embedding)
    """
    return UnderscoreFunction("dot_product_vector", a, b)


########################################################################################################################
# Mathematical Functions                                                                                               #
########################################################################################################################


def power(a: Underscore | Any, b: Underscore | Any):
    """
    Raise a to the power of b. Alias for `a ** b`.

    Parameters
    ----------
    a
        The base.
    b
        The exponent.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Merchant:
    ...    id: str
    ...    amount_std: float
    ...    amount_var: float = F.power(_.amount_std, 2)
    """
    return UnderscoreFunction("power", a, b)


def sqrt(expr: Underscore | Any):
    """
    Compute the square root of a number.

    Parameters
    ----------
    expr
        The number to compute the square root of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Merchant:
    ...    id: str
    ...    amount_var: float
    ...    amount_std: float = F.sqrt(_.amount_var)
    """
    return UnderscoreFunction("sqrt", expr)


def safe_divide(x: Underscore | Any, y: Underscore | Any):
    """
    Computes x / y, returning None if y is 0.

    Parameters
    ----------
    x
        The numerator.
    y
        The denominator.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Merchant:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    amount_std: float = F.safe_divide(_.a, _.b)
    """

    return if_then_else(
        condition=y == 0,
        if_true=None,
        if_false=x / y,
    )


def floor(expr: Underscore | Any):
    """
    Compute the floor of a number.

    Parameters
    ----------
    expr
        The number to compute the floor of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    amount: float
    ...    amount_floor: float = F.floor(_.amount)
    """
    return UnderscoreFunction("floor", expr)


def ceil(expr: Underscore | Any):
    """
    Compute the ceiling of a number.

    Parameters
    ----------
    expr
        The number to compute the ceiling of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    amount: float
    ...    amount_ceil: float = F.ceil(_.amount)
    """
    return UnderscoreFunction("ceil", expr)


def mod(dividend: Underscore | Any, divisor: Underscore | Any):
    """
    Compute the remainder of a division.

    Parameters
    ----------
    dividend
        The dividend.
    divisor
        The divisor.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: datetime
    ...    day_of_week_monday: int = F.day_of_week(_.date)
    ...    day_of_week_sunday: int = F.mod(_.day_of_week_monday, 7) + 1
    """
    return UnderscoreFunction("%", dividend, divisor)


def abs(expr: Underscore | Any):
    """
    Compute the absolute value of a number.

    Parameters
    ----------
    expr
        The number to compute the absolute value of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    amount: float
    ...    amount_abs: float = F.abs(_.amount)
    """
    return UnderscoreFunction("abs", expr)


def radians(expr: Underscore | Any):
    """
    Convert degrees to radians.

    Parameters
    ----------
    expr
        The number to convert to radians.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class FullCircle:
    ...    id: str
    ...    degrees: float
    ...    radians: float = F.radians(_.degrees)
    """
    return UnderscoreFunction("radians", expr)


def sin(expr: Underscore | Any):
    """
    Compute the sine of an angle in radians.

    Parameters
    ----------
    expr
        The angle in radians.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Triangle:
    ...    id: str
    ...    angle: float
    ...    sin_angle: float = F.sin(_.angle)
    """
    return UnderscoreFunction("sin", expr)


def asin(expr: Underscore | Any):
    """
    Compute the arcsine of an angle in radians.

    Parameters
    ----------
    expr
        The angle in radians.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Triangle:
    ...    id: str
    ...    sin_angle: float
    ...    angle: float = F.asin(_.sin_angle)
    """
    return UnderscoreFunction("asin", expr)


def cos(expr: Underscore | Any):
    """
    Compute the cosine of an angle in radians.

    Parameters
    ----------
    expr
        The angle in radians.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Triangle:
    ...    id: str
    ...    angle: float
    ...    cos_angle: float = F.cos(_.angle)
    """
    return UnderscoreFunction("cos", expr)


def acos(expr: Underscore | Any):
    """
    Compute the arccosine of an angle in radians.

    Parameters
    ----------
    expr
        The angle in radians.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Triangle:
    ...    id: str
    ...    cos_angle: float
    ...    angle: float = F.acos(_.cos_angle)
    """
    return UnderscoreFunction("acos", expr)


def ln(expr: Underscore | Any):
    """
    Compute the natural logarithm of a number.

    Parameters
    ----------
    expr
        The number to compute the natural logarithm of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Triangle:
    ...    id: str
    ...    hypotenuse: float
    ...    log_hypotenuse: float = F.ln(_.hypotenuse)
    """
    return UnderscoreFunction("ln", expr)


def exp(expr: Underscore | Any):
    """
    Returns Euler’s number raised to the power of x.

    Parameters
    ----------
    expr
        The exponent to raise Euler's number to.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class CompoundGrowth:
    ...    id: str
    ...    growth_rate: float
    ...    compound_factor: float = F.exp(_.growth_rate)
    """
    return UnderscoreFunction("exp", expr)


def atan(expr: Underscore | Any):
    """
    Compute the arctangent of a number.

    Parameters
    ----------
    expr
        The number to compute the arctangent of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class TradingSignal:
    ...    id: str
    ...    momentum: float
    ...    angle: float = F.atan(_.momentum)
    """
    return UnderscoreFunction("atan", expr)


def atan2(y: Underscore | Any, x: Underscore | Any):
    """
    Compute the arctangent of y/x using the signs of the arguments to determine the quadrant.

    Parameters
    ----------
    y
        The y-coordinate.
    x
        The x-coordinate.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class MarketPosition:
    ...    id: str
    ...    profit: float
    ...    risk: float
    ...    portfolio_angle: float = F.atan2(_.profit, _.risk)
    """
    return UnderscoreFunction("atan2", y, x)


def cbrt(expr: Underscore | Any):
    """
    Compute the cube root of a number.

    Parameters
    ----------
    expr
        The number to compute the cube root of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class RiskMetric:
    ...    id: str
    ...    volume: float
    ...    volatility_factor: float = F.cbrt(_.volume)
    """
    return UnderscoreFunction("cbrt", expr)


def cosh(expr: Underscore | Any):
    """
    Compute the hyperbolic cosine of a number.

    Parameters
    ----------
    expr
        The number to compute the hyperbolic cosine of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class InterestRate:
    ...    id: str
    ...    rate: float
    ...    hyperbolic_growth: float = F.cosh(_.rate)
    """
    return UnderscoreFunction("cosh", expr)


def degrees(expr: Underscore | Any):
    """
    Convert angle from radians to degrees.

    Parameters
    ----------
    expr
        The angle in radians to convert.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class TrendAnalysis:
    ...    id: str
    ...    slope_radians: float
    ...    slope_degrees: float = F.degrees(_.slope_radians)
    """
    return UnderscoreFunction("degrees", expr)


def tanh(expr: Underscore | Any):
    """
    Compute the hyperbolic tangent of a number.

    Parameters
    ----------
    expr
        The number to compute the hyperbolic tangent of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class ActivationFunction:
    ...    id: str
    ...    input_score: float
    ...    normalized_score: float = F.tanh(_.input_score)
    """
    return UnderscoreFunction("tanh", expr)


def sign(expr: Underscore | Any):
    """
    Compute the sign of a number (-1, 0, or 1).

    Parameters
    ----------
    expr
        The number to compute the sign of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class PriceMovement:
    ...    id: str
    ...    price_change: float
    ...    direction: float = F.sign(_.price_change)
    """
    return UnderscoreFunction("sign", expr)


def pow(base: Underscore | Any, exponent: Underscore | Any):
    """
    Raise base to the power of exponent.

    Parameters
    ----------
    base
        The base number.
    exponent
        The exponent.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Portfolio:
    ...    id: str
    ...    initial_value: float
    ...    growth_rate: float
    ...    final_value: float = F.pow(_.initial_value, _.growth_rate)
    """
    return UnderscoreFunction("pow", base, exponent)


def sigmoid(expr: Underscore | Any):
    """
    Compute the sigmoid of a number.

    Parameters
    ----------
    expr
        The number to compute the sigmoid of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Sigmoid:
    ...    id: str
    ...    x: float
    ...    sigmoid_of_x: float = F.sigmoid(_.x)
    """
    return 1 / (1 + exp(-1 * expr))


def clamp(expr: Underscore | Any, min_val: Underscore | Any, max_val: Underscore | Any):
    """
    Clamp a value between a minimum and maximum range.

    Parameters
    ----------
    expr
        The value to clamp.
    min_val
        The minimum value.
    max_val
        The maximum value.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class RiskModel:
    ...    id: str
    ...    raw_score: float
    ...    risk_score: float = F.clamp(_.raw_score, 0.0, 1.0)
    """
    return UnderscoreFunction("clamp", expr, min_val, max_val)


def e():
    """
    Return Euler's number (e ≈ 2.718).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class CompoundInterest:
    ...    id: str
    ...    rate: float
    ...    time: float
    ...    e_constant: float = F.e()
    """
    return UnderscoreFunction("e")


def greatest(*args: Underscore | Any):
    """
    Return the greatest value among the arguments, ignoring null values.

    Parameters
    ----------
    *args
        The values to compare.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Portfolio:
    ...    id: str
    ...    return_1y: float
    ...    return_3y: float
    ...    return_5y: float
    ...    best_return: float = F.greatest(_.return_1y, _.return_3y, _.return_5y)
    """
    return UnderscoreFunction("greatest", *args)


def least(*args: Underscore | Any):
    """
    Return the smallest value among the arguments, ignoring null values.

    Parameters
    ----------
    *args
        The values to compare.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Portfolio:
    ...    id: str
    ...    return_1y: float
    ...    return_3y: float
    ...    return_5y: float
    ...    worst_return: float = F.least(_.return_1y, _.return_3y, _.return_5y)
    """
    return UnderscoreFunction("least", *args)


def pi():
    """
    Return the value of π (pi ≈ 3.14159).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Geometry:
    ...    id: str
    ...    radius: float
    ...    circumference: float = 2 * F.pi() * _.radius
    """
    return UnderscoreFunction("pi")


def rand():
    """
    Return a random number between 0 and 1.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Sampling:
    ...    id: str
    ...    random_weight: float = F.rand()
    """
    return UnderscoreFunction("rand")


def to_base(number: Underscore | Any, base: Underscore | Any):
    """
    Convert a number to its string representation in the specified base.

    Parameters
    ----------
    number
        The number to convert.
    base
        The base to convert to (2-36).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Encoding:
    ...    id: str
    ...    decimal_id: int
    ...    hex_id: str = F.to_base(_.decimal_id, 16)
    """
    return UnderscoreFunction("to_base", number, base)


def width_bucket(
    operand: Underscore | Any, bound1: Underscore | Any, bound2: Underscore | Any, bucket_count: Underscore | Any
):
    """
    Assign a bucket number to a value based on histogram buckets.

    Parameters
    ----------
    operand
        The value to assign to a bucket.
    bound1
        The lower bound of the range.
    bound2
        The upper bound of the range.
    bucket_count
        The number of buckets.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class CustomerSegmentation:
    ...    id: str
    ...    transaction_amount: float
    ...    amount_bucket: int = F.width_bucket(_.transaction_amount, 0.0, 1000.0, 10)
    """
    return UnderscoreFunction("width_bucket", operand, bound1, bound2, bucket_count)


def log2(expr: Underscore | Any):
    """
    Compute the base-2 logarithm of a number.

    Parameters
    ----------
    expr
        The number to compute the base-2 logarithm of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class EntropyCalculation:
    ...    id: str
    ...    probability: float
    ...    information_content: float = F.log2(_.probability)
    """
    return UnderscoreFunction("log2", expr)


def log10(expr: Underscore | Any):
    """
    Compute the base-10 logarithm of a number.

    Parameters
    ----------
    expr
        The number to compute the base-10 logarithm of.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class PhScaleCalculation:
    ...    id: str
    ...    hydrogen_concentration: float
    ...    ph_value: float = -F.log10(_.hydrogen_concentration)
    """
    return UnderscoreFunction("log10", expr)


def normal_cdf(x: Underscore | Any, mean: Underscore | Any, std_dev: Underscore | Any):
    """
    Compute the cumulative distribution function of the normal distribution.

    Parameters
    ----------
    x
        The value at which to evaluate the CDF.
    mean
        The mean of the normal distribution.
    std_dev
        The standard deviation of the normal distribution.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class RiskAssessment:
    ...    id: str
    ...    score: float
    ...    mean_score: float
    ...    std_score: float
    ...    percentile: float = F.normal_cdf(_.score, _.mean_score, _.std_score)
    """
    return UnderscoreFunction("normal_cdf", x, mean, std_dev)


########################################################################################################################
# Date and Time Functions                                                                                              #
########################################################################################################################


def format_datetime(input_dt: Any, format: str | Any, tz: str | Any | None = None):
    """Format a datetime feature using a Joda-Time format string.

    Parameters
    ----------
    input_dt
        A datetime feature.
    format
        A Joda-Time format string.
    tz
        An optional IANA timezone name (e.g. ``"America/New_York"``). When provided,
        the timestamp is converted to local time before formatting. Can be a feature
        reference for per-row timezones. When ``None`` (the default), formats in UTC.

    ```
    | Symbol | Meaning                      | Examples                           |
    |--------|------------------------------|------------------------------------|
    | G      | era                          | AD                                 |
    | C      | century of era (>=0)         | 20                                 |
    | Y      | year of era (>=0)            | 1996                               |
    | x      | weekyear                     | 1996                               |
    | w      | week of weekyear             | 27                                 |
    | e      | day of week                  | 2                                  |
    | E      | day of week                  | Tuesday; Tue                       |
    | y      | year                         | 1996                               |
    | D      | day of year                  | 189                                |
    | M      | month of year                | July; Jul; 07                      |
    | d      | day of month                 | 10                                 |
    | a      | halfday of day               | PM                                 |
    | K      | hour of halfday (0~11)       | 0                                  |
    | h      | clockhour of halfday (1~12)  | 12                                 |
    | H      | hour of day (0~23)           | 0                                  |
    | k      | clockhour of day (1~24)      | 24                                 |
    | m      | minute of hour               | 30                                 |
    | s      | second of minute             | 55                                 |
    | S      | fraction of second           | 978                                |
    | z      | time zone                    | Pacific Standard Time; PST         |
    | Z      | time zone offset/id          | -0800; -08:00; America/Los_Angeles |
    | '      | escape for text              |                                    |
    | ''     | single quote                 | '                                  |
    ```

    Examples
    --------
    >>> from datetime import datetime
    >>> from chalk.features import _, features
    >>> @features
    >>> class Iso8601:
    ...   id: int
    ...   dt: datetime
    ...   formatted_datetime: str = F.format_datetime(_.dt, "YYYY-MM-DD HH:mm:ss")
    ...   other_formatted_datetime: str = F.format_datetime(_.dt, "YY-MM-DD HH:mm:ss.S")
    ...   local_time: str = F.format_datetime(_.dt, "yyyy-MM-dd HH:mm:ss", tz="America/New_York")
    """
    if tz is None:
        return UnderscoreFunction("format_datetime", input_dt, format)
    return UnderscoreFunction("format_datetime_in_timezone", input_dt, format, tz)


def total_seconds(delta: Underscore) -> Underscore:
    """
    Compute the total number of seconds covered in a duration.

    Parameters
    ----------
    delta
        The duration to convert to seconds.

    Examples
    --------
    >>> from datetime import date
    >>> from chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    signup: date
    ...    last_login: date
    ...    signup_to_last_login_days: float = F.total_seconds(_.last_login - _.signup) / (60 * 60 * 24)
    """
    return UnderscoreFunction("total_seconds", delta)


def unix_seconds(expr: Underscore | Any):
    """
    Extract the number of seconds since the Unix epoch.
    Returned as a float.

    Parameters
    ----------
    expr
        The datetime to extract the number of seconds since the Unix epoch from.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: datetime
    ...    unix_seconds: float = F.unix_seconds(_.date)
    """
    return UnderscoreFunction("to_unixtime", expr)


def unix_milliseconds(expr: Underscore | Any):
    """
    Extract the number of milliseconds since the Unix epoch.
    Returned as a float.

    Parameters
    ----------
    expr
        The datetime to extract the number of milliseconds since the Unix epoch from.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: datetime
    ...    unix_milliseconds: float = F.unix_milliseconds(_.date)
    """
    return UnderscoreFunction("to_unixtime", expr) * 1000.0


def from_unix_seconds(expr: Underscore | Any):
    """
    Converts a Unix timestamp (in seconds) to a utc timestamp.

    Parameters
    ----------
    expr
        The Unix timestamp to convert.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Linux:
    ...    id: str
    ...    unixtime_s: int = 0
    ...    unix: int = F.unix_milliseconds(_.date)
    """
    return UnderscoreFunction("from_unixtime", expr)


def from_unix_milliseconds(expr: Underscore | Any):
    """
    Converts a Unix timestamp (in milliseconds) to a utc timestamp.

    Parameters
    ----------
    expr
        A date represented as the number of millisecods since the Unix timestamp.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Linux:
    ...    id: int
    ...    unixtime_ms: int = 0
    ...    unixtime: datetime = F.from_unix_milliseconds(_.unix)
    """
    return UnderscoreFunction("from_unixtime", (expr / 1000))


def day(expr: Underscore | Any):
    """
    Extract the day of the month from a date. Alias for day_of_month.

    The supported types for x are date and datetime.

    Ranges from 1 to 31 inclusive.

    Parameters
    ----------
    expr
        The date to extract the day of the month from.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    day: int = F.day(_.date)
    """
    return UnderscoreFunction("day", expr)


def day_of_month(expr: Underscore | Any):
    """
    Extract the day of the month from a date.

    The supported types for x are date and datetime.

    Ranges from 1 to 31 inclusive.

    Parameters
    ----------
    expr
        The date to extract the day of the month from.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction
    ...    id: str
    ...    date: date
    ...    day: int = F.day_of_month(_.date)
    """
    return UnderscoreFunction("day_of_month", expr)


def day_of_week(
    expr: Underscore | Any,
    start_of_week: DayOfWeek = DayOfWeek.MONDAY,
):
    """
    Returns the ISO day of the week from x. The value ranges from 1 (`start_of_week`, default `MONDAY`)
    to 7 (`start_of_week + 6`, default `SUNDAY`).

    Parameters
    ----------
    expr
        The date to extract the day of the week from.
    start_of_week
        The day of the week that the week starts on. Defaults to Monday.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction
    ...    id: str
    ...    date: date
    ...    day: int = F.day_of_week(_.date)
    """
    if start_of_week == DayOfWeek.MONDAY == 1:
        return UnderscoreFunction("day_of_week", expr)
    return ((UnderscoreFunction("day_of_week", expr) - int(start_of_week)) + 7) % 7 + 1


def day_of_year(expr: Underscore | Any):
    """
    Extract the day of the year from a date.

    The value ranges from 1 to 366.

    Parameters
    ----------
    expr
        The date to extract the day of the year from.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    day: int = F.day_of_year(_.date)
    """
    return UnderscoreFunction("day_of_year", expr)


def month_of_year(expr: Underscore | Any):
    """
    Extract the month of the year from a date.

    The value ranges from 1 to 12.

    Parameters
    ----------
    expr
        The date to extract the month of the year from.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    month: int = F.month_of_year(_.date)
    """
    return UnderscoreFunction("month", expr)


def year(expr: Underscore | Any):
    """
    Extract the year from the date.

    Parameters
    ----------
    expr
        The date to extract the year from.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    year: int = F.year(_.date)
    """
    return UnderscoreFunction("year", expr)


def quarter(expr: Underscore | Any):
    """
    Extract the quarter from the date.

    The value ranges from 1 to 4.

    Parameters
    ----------
    expr
        The date to extract the quarter from.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    quarter: int = F.quarter(_.date)
    """
    return UnderscoreFunction("quarter", expr)


def date_trunc(
    expr: Underscore | Any,
    unit: Literal[
        "second",
        "minute",
        "hour",
        "day",
        "week",
        "month",
        "quarter",
        "year",
    ],
):
    """

    For example, the following table shows the result of truncating the input datetime
    `2024-09-17 12:34:56.789` with the various units:

    | Unit     | Result                   |
    |----------|--------------------------|
    | second   | 2024-09-17 12:34:56      |
    | minute   | 2024-09-17 12:34         |
    | hour     | 2024-09-17 12:00         |
    | day      | 2024-09-17               |
    | week     | 2024-09-16               |
    | month    | 2024-09-01               |
    | quarter  | 2024-07-01               |
    | year     | 2024-01-01               |
    """
    return UnderscoreFunction("date_trunc", unit, expr)


def is_leap_year(expr: Underscore | Any):
    """
    Determine whether the given date is in a leap year.

    Parameters
    ----------
    expr
        The date to test.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    leap_year: bool = F.is_leap_year(_.date)
    """
    return ((mod(year(expr), 4) == 0) & (mod(year(expr), 100) != 0)) | (mod(year(expr), 400) == 0)


def last_day_of_month(expr: Underscore | Any):
    """
    Given a date, returns the last day in that date's month.

    Parameters
    ----------
    expr
        The date whose corresponding month (and year) will be used to determine the last day of the month.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    last_day_of_month: int = F.last_day_of_month(_.date)
    """
    return UnderscoreFunction("last_day_of_month", expr)


def is_month_end(expr: Underscore | Any):
    """
    Determine whether the provided date is the last day of the month.

    Parameters
    ----------
    expr
        The date to test.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    month_end: bool= F.is_month_end(_.date)
    """
    return day_of_month(last_day_of_month(expr)) == day_of_month(expr)


def week_of_year(expr: Underscore | Any):
    """
    Extract the week of the year from a date.

    The value ranges from 1 to 53.

    Parameters
    ----------
    expr
        The date to extract the week of the year from.

    Examples
    --------
    >>> from datetime import date
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: date
    ...    week: int = F.week_of_year(_.date)
    """
    return UnderscoreFunction("week_of_year", expr)


def hour_of_day(expr: Underscore | Any, tz: dt.timezone | str | None = None):
    """
    Extract the hour of the day from a datetime.

    The value ranges from 0 to 23.

    Parameters
    ----------
    expr
        The datetime to extract the hour of the day from.

    tz
        The timezone to use for the hour. By default, UTC is used.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    date: datetime
    ...    hour: int = F.hour_of_day(_.date)
    """
    if tz is None:
        return UnderscoreFunction("hour", expr)
    elif isinstance(tz, str):
        return UnderscoreFunction("hour_in_timezone", expr, tz)
    offset = tz.utcoffset(None)
    if offset is None:  #  pyright: ignore[reportUnnecessaryComparison]
        raise ValueError("TZ must be a timezone with a fixed offset (likely the provide timezone is a DST timezone).")

    return UnderscoreFunction("hour", from_unix_seconds(unix_seconds(expr) + offset.total_seconds()))


def to_iso8601(expr: Underscore | Any):
    """
    Formats input datetime as an ISO 8601 string

    Parameters
    ----------
    expr
        The datetime to convert into ISO 8601 string.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class IsoStr:
    ...    id: str
    ...    iso_str: str = F.to_iso8601(_.iso_date)
    ...    iso_date: datetime
    """
    return UnderscoreFunction("to_iso8601", expr)


def from_iso8601_timestamp(expr: Underscore | Any):
    """
    Converts an ISO 8601 string into a datetime.

    Parameters
    ----------
    expr
        The ISO 8601 string to convert into a datetime.


    """
    return UnderscoreFunction("from_iso8601_timestamp", expr)


def parse_datetime(expr: Underscore | Any, format: str | None = None):
    """
    Converts an ISO 8601 string into a datetime.

    Parameters
    ----------
    expr
        The ISO 8601 string to convert into a datetime.


    """
    return UnderscoreFunction("parse_datetime", expr, format)


def is_us_federal_holiday(expr: Underscore | Any):
    """
    Returns `True` if the given date or datetime is a US Federal Holiday, else `False`

    Parameters
    ----------
    expr
        The date or datetime to be tested

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Event:
    ...    id: str
    ...    event_date: datetime
    ...    is_us_federal_holiday: F.is_us_federal_holiday(_.event_date)

    Notes
    -----
    Here is a list of the US Federal Holidays:
    - New Year's Day (January 1)*
    - Martin Luther King's Birthday (3rd Monday in January)
    - Washington's Birthday (3rd Monday in February)**
    - Memorial Day (last Monday in May)
    - Juneteenth National Independence Day (June 19)*
    - Independence Day (July 4)*
    - Labor Day (1st Monday in September)
    - Columbus Day (2nd Monday in October)
    - Veterans' Day (November 11)*
    - Thanksgiving Day (4th Thursday in November)
    - Christmas Day (December 25)*

    * If one of these dates would fall on a Saturday/Sunday, the federal holiday will
      be observed on the proceeding Friday/following Monday, respectively

    ** More commonly known as "Presidents' Day"

    *** Every four years, Inaguration Day (January 20) is recognized as a federal holiday
        exclusively in Washington D.C. Inaguration days are *not* accounted for in this underscore
    """
    return UnderscoreFunction.with_f_dot_repr("is_federal_holiday", expr, display_name="is_us_federal_holiday")


########################################################################################################################
# DataFrame Aggregations                                                                                               #
########################################################################################################################


def max_by(dataframe: Underscore | Any, sort: Underscore | Any):
    """
    Returns the row in a dataframe or has-many relationship with the maximum value in a given column.

    Parameters
    ----------
    dataframe
        The `DataFrame` or has-many relationship to find the maximum value in.
        This `DataFrame` should refer to *exactly* one result column, which
        should reference the returned value. The `DataFrame` can include any
        necessary filters.
    sort
        The ordering to sort by. A single column, a tuple of columns to order by in precedence
        order, or a :func:`sort_order` call when a key needs an explicit direction or null
        placement.

    Returns
    -------
    The maximum value row, or a transformed representation based on the columns provided.

    Examples
    --------
    >>> from chalk import DataFrame, _
    >>> from chalk.features import features, has_one
    >>> import chalk.functions as F
    >>> @features
    ... class Transaction:
    ...     id: int
    ...     amount: float
    ...     user_id: int
    >>> @features
    ... class User:
    ...     id: int
    ...     transactions: DataFrame[Transaction] = has_many(lambda: User.id == Transaction.user_id)
    ...     biggest_transfer_id: int = F.max_by(
    ...         _.transactions[_.category == "ach", _.id],
    ...         _.amount,
    ...     )
    ...     biggest_transfer: Transaction = has_one(
    ...         lambda: Transaction.id == User.biggest_transfer_id
    ...     )
    """
    return UnderscoreFunction("max_by", dataframe, normalize_sort(sort, selects_greatest=True))


def max_by_n(dataframe: Underscore | Any, sort: Underscore | Any, n: int):
    """
    Returns the rows in a dataframe or has-many relationship with the maximum n values in a given column.
    This is equivalent to `sort_by(sort_col, DESC).head(n)[result_col]`

    Parameters
    ----------
    dataframe
        The `DataFrame` or has-many relationship to find the maximum value in.
        This `DataFrame` should refer to *exactly* one result column, which
        should reference the returned value. The `DataFrame` can include any
        necessary filters.
    sort
        The ordering to sort by. A single column, a tuple of columns to order by in precedence
        order, or a :func:`sort_order` call when a key needs an explicit direction or null
        placement.
    n
        The number of rows to return.

    Returns
    -------
    The n maximum value rows, or a transformed representation based on the columns provided,
    in descending order

    Examples
    --------
    >>> from datetime import datetime
    >>> from chalk import DataFrame, _
    >>> from chalk.features import features, has_one
    >>> import chalk.functions as F
    >>> @features
    ... class Transaction:
    ...     id: int
    ...     processed_date: datetime
    ...     amount: float
    ...     user_id: "User.id"
    >>> @features
    ... class User:
    ...     id: int
    ...     transactions: DataFrame[Transaction]
    ...     last_3_txns_avg: float = F.array_average(
    ...         F.max_by_n(
    ...             _.transactions[_.amount],
    ...             _.processed_date,
    ...             3,
    ...         )
    ...     )
    """
    return UnderscoreFunction("max_by_n", dataframe, normalize_sort(sort, selects_greatest=True), n)


def min_by(dataframe: Underscore | Any, sort: Underscore | Any):
    """
    Returns the row in a dataframe or has-many relationship with the minimum value in a given column.

    Parameters
    ----------
    dataframe
        The `DataFrame` or has-many relationship to find the minimum value in.
        This `DataFrame` should refer to *exactly* one result column, which
        should reference the returned value. The `DataFrame` can include any
        necessary filters.
    sort
        The ordering to sort by. A single column, a tuple of columns to order by in precedence
        order, or a :func:`sort_order` call when a key needs an explicit direction or null
        placement.

    Returns
    -------
    The minimum value row, or a transformed representation based on the columns provided.

    Examples
    --------
    >>> from chalk import DataFrame, _
    >>> from chalk.features import features, has_one
    >>> import chalk.functions as F
    >>> @features
    ... class Transaction:
    ...     id: int
    ...     amount: float
    ...     user_id: int
    >>> @features
    ... class User:
    ...     id: int
    ...     transactions: DataFrame[Transaction] = has_many(lambda: User.id == Transaction.user_id)
    ...     smallest_transfer_id: int = F.min_by(
    ...         _.transactions[_.category == "ach", _.id],
    ...         _.amount,
    ...     )
    ...     smallest_transfer: Transaction = has_one(
    ...         lambda: Transaction.id == User.smallest_transfer_id
    ...     )
    """
    return UnderscoreFunction("min_by", dataframe, normalize_sort(sort, selects_greatest=False))


def min_by_n(dataframe: Underscore | Any, sort: Underscore | Any, n: int):
    """
    Returns the rows in a dataframe or has-many relationship with the minimum n values in a given column.
    This is equivalent to `sort_by(sort_col, ASC).head(n)[result_col]`

    Parameters
    ----------
    dataframe
        The `DataFrame` or has-many relationship to find the minimum value in.
        This `DataFrame` should refer to *exactly* one result column, which
        should reference the returned value. The `DataFrame` can include any
        necessary filters.
    sort
        The ordering to sort by. A single column, a tuple of columns to order by in precedence
        order, or a :func:`sort_order` call when a key needs an explicit direction or null
        placement.
    n
        The number of rows to return.

    Returns
    -------
    The n minimum value rows, or a transformed representation based on the columns provided,
    in ascending order

    Examples
    --------
    >>> from datetime import datetime
    >>> from chalk import DataFrame, _
    >>> from chalk.features import features, has_one
    >>> import chalk.functions as F
    >>> @features
    ... class Transaction:
    ...     id: int
    ...     processed_date: datetime
    ...     amount: float
    ...     user_id: "User.id"
    >>> @features
    ... class User:
    ...     id: int
    ...     transactions: DataFrame[Transaction]
    ...     earliest_3_txns_avg: float = F.array_average(
    ...         F.min_by_n(
    ...             _.transactions[_.amount],
    ...             _.processed_date,
    ...             3,
    ...         )
    ...     )
    """
    return UnderscoreFunction("min_by_n", dataframe, normalize_sort(sort, selects_greatest=False), n)


def head(dataframe: Underscore | Any, n: Underscore | int):
    """
    Returns the first n items from a dataframe or has-many

    Parameters
    ----------
    dataframe
        the has-many from which the first n items are taken
    n
        how many items to take

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk import windowed, DataFrame, Windowed
    >>> from chalk.features import _, features, Primary
    >>> @features
    >>> class Merchant:
    ...     id: str
    >>> @features
    >>> class ConfirmedFraud:
    ...     id: int
    ...     trn_dt: datetime
    ...     is_fraud: int
    ...     mer_id: Merchant.id
    >>> @features
    >>> class MerchantFraud:
    ...     mer_id: Primary[Merchant.id]
    ...     merchant: Merchant
    ...     confirmed_fraud: DataFrame[ConfirmedFraud] = dataframe(
    ...         lambda: ConfirmedFraud.mer_id == MerchantFraud.mer_id,
    ...     )
    ...     first_five_merchant_window_fraud: Windowed[list[int]] = windowed(
    ...         "1d",
    ...         "30d",
    ...         expression=F.head(_.confirmed_fraud[_.trn_dt > _.chalk_window, _.id, _.is_fraud == 1], 5)
    ...     )
    """
    return slice(UnderscoreFunction("array_agg", dataframe), 0, n)


########################################################################################################################
# Array Functions                                                                                                      #
########################################################################################################################
def _convert_to_0_index(index: Underscore | int):
    if isinstance(index, int):
        return index if index < 0 else index + 1
    else:
        return UnderscoreFunction(
            "if_else", UnderscoreFunction("<", index, 0), index, UnderscoreFunction("+", index, 1)
        )


def slice(arr: Underscore | list[Any], offset: Underscore | int, length: Underscore | int):
    """
    Returns a subset of the original array.

    Parameters
    ----------
    arr
        The array to slice
    offset
        Starting index of the slice (0-indexed). If negative, slice starts from the end of the array
    length
        The length of the slice.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Wordle:
    ...    id: str
    ...    words: list[str] = ["crane", "kayak", "plots", "fight", "exact", "zebra", "hello", "world"]
    ...    three_most_recent_words: list[str] = F.slice(_.words, -3, 3) # computes ["zebra", "hello", "world"]
    """

    start = _convert_to_0_index(offset)
    return UnderscoreFunction("slice", arr, start, length)


def concat(first: Underscore | Any, second: Underscore | Any):
    """
    Concatenate two arrays into a single array.
    """
    return UnderscoreFunction("concat", first, second)


def array(*args: Underscore | Any):
    """
    Creates an array from the given values.

    Parameters
    ----------
    args
        The values to create the array from.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Name:
    ...     id: str
    ...     first_name: str
    ...     last_name: str
    ...     name: list[str] = F.array(_.first_name, _.last_name)
    """
    return UnderscoreFunction("array_constructor", *args)


def array_sort(expr: Underscore | Any, descending: bool = False):
    """
    Returns an array which has the sorted order of the input
    array. Null elements will be placed at the end of the
    returned array.

    Parameters
    ----------
    expr
        The array to sort
    descending
        Whether to sort the array in descending order. Defaults to False.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class LeaderBoard:
    ...     id: str
    ...     scores: list[int]
    ...     sorted_scores_asc: list[int] = F.array_sort(_.scores)
    ...     sorted_scores_desc: list[int] = F.array_sort(_.scores, descending=True)
    """
    if descending:
        return UnderscoreFunction("array_sort_desc", expr)
    return UnderscoreFunction("array_sort", expr)


def array_stddev(expr: Underscore | Any):
    """
    Calculates the standard deviation of the numerical values of an array.

    Parameters
    ----------
    expr
        The array to calculate the standard deviation

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class SensorData:
    ...     id: str
    ...     temperature_readings: list[float]
    ...     temp_stddev: float = F.array_stddev(_.temperature_readings)
    """
    return UnderscoreFunction("array_stddev", expr, False)


def array_sample_stddev(expr: Underscore | Any):
    """
    Calculates the sample standard deviation of the numerical values of an array.
    Divides square difference from means by N-1 as opposed to N

    Parameters
    ----------
    expr
        The array to calculate the sample standard deviation

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class ExperimentResults:
    ...     id: str
    ...     sample_measurements: list[float]
    ...     sample_stddev: float = F.array_sample_stddev(_.sample_measurements)
    """
    return UnderscoreFunction("array_stddev", expr, True)


def array_sum(expr: Underscore | Any):
    """
    Calculates the sum of the numerical values of an array.

    Parameters
    ----------
    expr
        The array to sum

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...     id: str
    ...     line_items: list[float]
    ...     total_amount: float = F.array_sum(_.line_items)
    """
    return UnderscoreFunction("array_sum", expr)


def array_average(expr: Underscore | Any):
    """
    Calculates the arithmetic mean of the numerical values of an array.

    Parameters
    ----------
    expr
        The array to average

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class StudentGrades:
    ...     id: str
    ...     test_scores: list[float]
    ...     average_score: float = F.array_average(_.test_scores)
    """
    return UnderscoreFunction("array_average", expr)


def array_median(expr: Underscore | Any):
    """
    Calculates the median of the numerical values of an array.

    Parameters
    ----------
    expr
        The array to take the median of

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class HousingMarket:
    ...     id: str
    ...     property_prices: list[float]
    ...     median_price: float = F.array_median(_.property_prices)
    """
    return UnderscoreFunction.with_f_dot_repr("array_median", expr)


def array_mode(expr: Underscore | Any, tiebreak: Literal["FIRST", "MAX", "MIN"] = "FIRST"):
    """
    Calculates the mode of the numerical values of an array.

    Parameters
    ----------
    expr
        The array to take the mode of; if there are multiple modes, undefined which one is returned
    tiebreak
        If there are multiple modes, which mode to select. Take the example list `[0, 2, 1, 2, 3, 3, 1, 4]` with multimodes 1, 2, 3:

            ``"FIRST"`` will return 2, as 2 occurs before 1 and 3 in the list;

            ``"MAX"`` will return 3, the max of the multimodes;

            ``"MIN"`` will return 1, the min of the multimodes;

        Defaults to ``"FIRST"`` (the behavior of python's ``statistics.mode()``)

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class SurveyAnalysis:
    ...     id: str
    ...     responses: list[int]
    ...     most_common_response: int = F.array_mode(_.responses)
    ...     highest_mode: int = F.array_mode(_.responses, tiebreak="MAX")
    """
    int_mode = 0 if tiebreak == "FIRST" else 1 if tiebreak == "MAX" else 2 if tiebreak == "MIN" else -1
    if int_mode == -1:
        raise ValueError("Tiebreak field for array_mode must be one of FIRST, MAX, or MIN")
    return UnderscoreFunction(
        "array_mode", expr, int_mode, _chalk__repr_override=f'F.array_mode({expr}, tiebreak="{tiebreak}")'
    )


def array_agg(expr: Underscore | Any):
    """Extract a single-column `DataFrame` into a list of values for that column.

    Parameters
    ----------
    expr
        The expression to extract into a list.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk import DataFrame
    >>> from chalk.features import _, features
    >>> @features
    >>> class Merchant:
    ...     id: str
    ...     events: "DataFrame[FraudEvent]"
    ...     fraud_codes: list[str] = F.array_agg(_.events[_.is_fraud == True, _.tag])
    >>> @features
    >>> class FraudEvent:
    ...     id: int
    ...     tag: str
    ...     is_fraud: bool
    ...     mer_id: Merchant.id
    """
    return UnderscoreFunction("array_agg", expr)


def set_agg(expr: Underscore | Any):
    """Extract a single-column `DataFrame` into a list of distinct values for that column.

    Parameters
    ----------
    expr
        The expression to extract into a list of distinct values.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk import DataFrame
    >>> from chalk.features import _, features
    >>> @features
    >>> class Merchant:
    ...     id: str
    ...     events: "DataFrame[FraudEvent]"
    ...     distinct_tags: list[str] = F.set_agg(_.events[_.tag])
    >>> @features
    >>> class FraudEvent:
    ...     id: int
    ...     tag: str
    ...     mer_id: Merchant.id
    """
    return UnderscoreFunction("set_agg", expr)


def set_union(expr: Underscore | Any):
    """Aggregate a list-typed column into the distinct union of all elements across rows.

    Parameters
    ----------
    expr
        A list-typed expression. Returns a list of the distinct elements
        appearing in any input list.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk import DataFrame
    >>> from chalk.features import _, features
    >>> @features
    >>> class Merchant:
    ...     id: str
    ...     events: "DataFrame[FraudEvent]"
    ...     all_tags: list[str] = F.set_union(_.events[_.tags])
    >>> @features
    >>> class FraudEvent:
    ...     id: int
    ...     tags: list[str]
    ...     mer_id: Merchant.id
    """
    return UnderscoreFunction("set_union", expr)


def cpc_sketch(expr: Underscore | Any):
    """Aggregate a single-column `DataFrame` into a CPC distinct-count sketch.

    Returns the sketch itself rather than a count, so that it can be combined with other
    sketches via [`cpc_union`](#cpc_union) before a cardinality is read off with
    [`cpc_cardinality`](#cpc_cardinality).

    This is a different sketch family from `approx_count_distinct`, which is HyperLogLog.
    Sketches produced here are union-compatible with the sketches that materialized
    aggregations persist, and are not interchangeable with `approx_count_distinct`.

    Parameters
    ----------
    expr
        The single-column `DataFrame` expression to sketch.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk import DataFrame
    >>> from chalk.features import _, features
    >>> @features
    >>> class Merchant:
    ...     id: str
    ...     transactions: "DataFrame[Transaction]"
    ...     state_sketch: bytes = F.cpc_sketch(_.transactions[_.state])
    >>> @features
    >>> class Transaction:
    ...     id: int
    ...     state: str
    ...     merchant_id: Merchant.id
    """
    return UnderscoreFunction("cpc_sketch", expr)


def cpc_sketch_of(value: Underscore | Any):
    """Build a single-element CPC sketch from a scalar value.

    Sized and seeded to match the sketches produced by [`cpc_sketch`](#cpc_sketch), so the
    two can be unioned. A null value produces a null sketch, which
    [`cpc_union`](#cpc_union) skips.

    Parameters
    ----------
    value
        The scalar value to sketch.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Merchant:
    ...     id: str
    ...     state: str
    ...     home_state_sketch: bytes = F.cpc_sketch_of(_.state)
    """
    return UnderscoreFunction("cpc_sketch_of", value)


def cpc_union(*sketches: Underscore | Any):
    """Union CPC sketches into a single sketch.

    Null arguments are skipped, so unioning against a null sketch is the identity. If every
    argument is null the result is null.

    This is variadic rather than binary because a CPC union is a stateful accumulator: folding
    pairwise builds one accumulator per pair and round-trips through a compressed image at each
    step, which costs both time and a little accuracy. Pass all the sketches at once.

    Parameters
    ----------
    sketches
        Two or more CPC sketches, as returned by [`cpc_sketch`](#cpc_sketch) or
        [`cpc_sketch_of`](#cpc_sketch_of).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Merchant:
    ...     id: str
    ...     state_sketch: bytes
    ...     state: str
    ...     combined: bytes = F.cpc_union(_.state_sketch, F.cpc_sketch_of(_.state))
    """
    if len(sketches) < 1:
        raise ValueError("cpc_union requires at least one sketch")
    return UnderscoreFunction("cpc_sketch_union", *sketches)


def cpc_cardinality(sketch: Underscore | Any):
    """Read the estimated distinct count off a CPC sketch, rounded to the nearest integer.

    Parameters
    ----------
    sketch
        A CPC sketch, as returned by [`cpc_sketch`](#cpc_sketch),
        [`cpc_sketch_of`](#cpc_sketch_of), or [`cpc_union`](#cpc_union).

    Examples
    --------
    Count the distinct states a merchant's transactions occurred in, excluding the merchant's
    own home state. Unioning the home state in first makes the `- 1` correct whether or not the
    merchant actually transacted in its home state:

    >>> import chalk.functions as F
    >>> from chalk import DataFrame
    >>> from chalk.features import _, features
    >>> @features
    >>> class Merchant:
    ...     id: str
    ...     state: str
    ...     transactions: "DataFrame[Transaction]"
    ...     away_states: int = F.cpc_cardinality(
    ...         F.cpc_union(F.cpc_sketch(_.transactions[_.state]), F.cpc_sketch_of(_.state))
    ...     ) - 1
    >>> @features
    >>> class Transaction:
    ...     id: int
    ...     state: str
    ...     merchant_id: Merchant.id
    """
    return UnderscoreFunction("cpc_sketch_cardinality", sketch)


def array_join(arr: Underscore | list[Any], delimiter: str):
    """
    Concatenate the elements of an array into a single string with a delimiter.

    Parameters
    ----------
    arr
        The array to join. The values will be casted to strings if they are not already strings.
    delimiter
        The delimiter to use to join the elements of the array.

    Examples
    --------
    >>> from datetime import datetime
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    >>> class Wordle:
    ...    id: str
    ...    words: list[str]
    ...    words_str: str = F.array_join(_.words, ", ")
    """
    return UnderscoreFunction("array_join", arr, delimiter)


def element_at(arr: Underscore | list[Any], index: int | Underscore):
    """
    Returns the element of an array at the given index.

    Parameters
    ----------
    arr
        The array.
    index
        The index to extract the element from (0-indexed).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Wordle:
    ...    id: str
    ...    words: list[str] = ["crane", "kayak", "plots", "fight", "exact", "zebra", "hello", "world"]
    ...    first_word: str = F.element_at(_.words, 0)
    """
    return UnderscoreFunction("element_at", arr, _convert_to_0_index(index))


def array_count_value(expr: Underscore, value: Union[str, Underscore]):
    """
    Returns the count of a string value in an array.

    Parameters
    ----------
    expr
        The string array.
    value
        The value to count in the array

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Bookstore:
    ...    id: str
    ...    inventory_types: list[str] = ["fiction", "non-fiction", "fiction", "fiction", "non-fiction"]
    ...    books: str = F.array_count_value(_.inventory_types, "fiction")
    """
    return UnderscoreFunction(
        "cardinality",
        UnderscoreFunction(
            "array_filter",
            expr,
            UnderscoreFunction(
                "lambda",
                "x",
                pa.large_string(),
                UnderscoreFunction("lambda_parameter", "x", pa.large_string()) == value,
            ),
        ),
    )


def _underscore_lambda(
    f: Callable[..., Underscore],
    *,
    parameter_type: Optional[pa.DataType] = None,
    parameter_types: Optional[list[Optional[pa.DataType]]] = None,
) -> Underscore:
    """
    This is a utility function for constructing lambda expressions in underscore expressions.
    Accepts functions with any number of positional arguments.

    The caller may optionally specify the parameter type(s) for the callback.
    When omitted, the lambda parameters are encoded as untyped and are attempted to be
    inferred later by the underscore type-checking pipeline.

    Parameters
    ----------
    f
        A callable that takes one or more Underscore arguments and returns an Underscore
    parameter_type
        For backward compatibility: the type of the single parameter (if function has one parameter)
    parameter_types
        List of parameter types for each argument (if function has multiple parameters)
    """

    if parameter_type is not None and parameter_types is not None:
        raise ValueError("Cannot specify both parameter_type and parameter_types")

    if parameter_type is not None:
        param_types_list = [parameter_type]
    elif parameter_types is not None:
        param_types_list = parameter_types
    else:
        param_types_list = [None] * len(inspect.signature(f).parameters)

    f_sig = inspect.signature(f)
    f_parameters = list(f_sig.parameters.keys())

    if len(f_parameters) != len(param_types_list):
        raise ValueError(f"Function has {len(f_parameters)} parameter(s) but {len(param_types_list)} type(s) provided")

    if len(f_parameters) == 0:
        raise ValueError("Function must have at least one parameter")

    lambda_param_underscores = []

    for i, (param_name, param_type) in enumerate(zip(f_parameters, param_types_list)):
        if not param_name:
            param_name = f"param{i + 1}"
        lambda_param_underscore = UnderscoreFunction("lambda_parameter", param_name, param_type)
        lambda_param_underscores.append(lambda_param_underscore)

    result_expr = f(*lambda_param_underscores)

    lambda_args = []
    for param_name, param_type in zip(f_parameters, param_types_list):
        lambda_args.append(param_name)
        lambda_args.append(param_type)

    lambda_args.append(result_expr)

    return UnderscoreFunction("lambda", *lambda_args)


def array_filter(
    arr: Underscore,
    filter: Callable[[Underscore], Underscore],
    item_type: Optional[Union[pa.DataType, type]] = None,
) -> Underscore:
    """
    Applies a custom filtering function to each element in an array, returning a new
    array containing only the items where `filter(item)` evaluates to `True`.

    Parameters
    ----------
    arr
        An array of values
    filter
        A Python function producing an underscore expression to be applied to each item
        in the array.
    item_type
        Optional type of each item in the array. When omitted, Chalk will attempt to infer
        the callback input type later from the surrounding function signature.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Bookstore:
    ...    id: str
    ...    recent_activities: list[float]
    ...    average_activity: float
    ...    recent_high_value_activities: list[float] = F.array_filter(
    ...        _.recent_activities,
    ...        lambda amount: amount > _.average_activity,
    ...        item_type=float,
    ...    )
    """

    if item_type is not None and not isinstance(item_type, pa.DataType):
        item_type = rich_to_pyarrow(
            item_type,
            name="array_filter.item_type",
            respect_nullability=False,
        )

    return UnderscoreFunction(
        "array_filter",
        arr,
        _underscore_lambda(filter, parameter_type=item_type),
    )


def array_transform(
    arr: Underscore,
    transform: Callable[[Underscore], Underscore],
    item_type: Optional[Union[pa.DataType, type]] = None,
) -> Underscore:
    """
    Applies a custom transform function to each element in an array, returning a new
    array containing transformed items.

    Parameters
    ----------
    arr
        An array of values
    transform
        A Python function producing an underscore expression to be applied to each item
        in the array.
    item_type
        Optional type of each item in the array. When omitted, Chalk will attempt to infer
        the callback input type later from the surrounding function signature.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Bookstore:
    ...    id: str
    ...    prices: list[float]
    ...    store_discount: float
    ...    final_price: list[float] = F.array_transform(
    ...        _.prices,
    ...        lambda amount: amount * _.store_discount,
    ...        item_type=float,
    ...    )
    """

    if item_type is not None and not isinstance(item_type, pa.DataType):
        item_type = rich_to_pyarrow(
            item_type,
            name="array_transform.item_type",
            respect_nullability=False,
        )

    return UnderscoreFunction(
        "array_transform",
        arr,
        _underscore_lambda(transform, parameter_type=item_type),
    )


def array_adjacent_difference(
    arr: Underscore,
    item_type: Optional[Union[pa.DataType, type]] = None,
) -> Underscore:
    """Returns the difference between each pair of adjacent array items.

    Parameters
    ----------
    arr
        The input array.
    item_type
        Optional type of items in the input array. When omitted, Chalk infers the callback input type.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Metrics:
    ...     id: str
    ...     values: list[int]
    ...     changes: list[int] = F.array_adjacent_difference(_.values)
    """

    if item_type is not None and not isinstance(item_type, pa.DataType):
        item_type = rich_to_pyarrow(
            item_type,
            name="array_adjacent_difference.item_type",
            respect_nullability=False,
        )

    length = greatest(cardinality(arr) - 1, 0)
    return UnderscoreFunction(
        "zip_with",
        slice(arr, 0, length),
        slice(arr, 1, length),
        _underscore_lambda(lambda previous, current: current - previous, parameter_types=[item_type, item_type]),
    )


def _zip_with_callback_parameter_count(fn: Callable[..., Underscore]) -> Optional[int]:
    """
    The number of positional parameters `fn` accepts, or `None` if it is variadic and so accepts
    any number.
    """

    parameters = list(inspect.signature(fn).parameters.values())
    if any(p.kind is inspect.Parameter.VAR_POSITIONAL for p in parameters):
        return None
    return len(
        [
            p
            for p in parameters
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ]
    )


def zip_with(
    *arrs: Underscore,
    fn: Callable[..., Underscore],
    item_types: Optional[Sequence[Optional[Union[pa.DataType, type]]]] = None,
) -> Underscore:
    """
    Combines two or more arrays element-wise using a callback, returning an array whose `i`th
    element is `fn(arrs[0][i], arrs[1][i], ...)`.

    If the arrays have different lengths, the shorter ones are padded with nulls up to the length of
    the longest, so the callback receives a null for each unmatched position.

    Parameters
    ----------
    arrs
        Two or more arrays, combined positionally.
    fn
        A Python function producing an underscore expression, taking one parameter per array.
    item_types
        Optional types of each array's items, positionally matching the arrays. When omitted, or for
        any entry given as `None`, Chalk will attempt to infer that callback input type later from
        the surrounding function signature.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Order:
    ...    id: str
    ...    quantities: list[int]
    ...    unit_prices: list[float]
    ...    discounts: list[float]
    ...    line_totals: list[float] = F.zip_with(
    ...        _.quantities,
    ...        _.unit_prices,
    ...        fn=lambda quantity, unit_price: quantity * unit_price,
    ...    )
    ...    discounted_totals: list[float] = F.zip_with(
    ...        _.quantities,
    ...        _.unit_prices,
    ...        _.discounts,
    ...        fn=lambda quantity, unit_price, discount: quantity * unit_price * (1 - discount),
    ...    )
    """

    if len(arrs) < 2:
        raise ValueError(f"'zip_with' takes at least two arrays, but got {len(arrs)}.")

    callback_parameter_count = _zip_with_callback_parameter_count(fn)
    if callback_parameter_count is None:
        # The lambda is built from the callback's parameter names, so `*args` cannot be bound.
        raise ValueError("'zip_with' needs a callback with one named parameter per array.")
    if callback_parameter_count != len(arrs):
        raise ValueError(
            f"'zip_with' got {len(arrs)} arrays but its callback takes {callback_parameter_count} parameters."
        )

    if item_types is None:
        resolved_item_types: list[Optional[pa.DataType]] = [None] * len(arrs)
    else:
        if len(item_types) != len(arrs):
            raise ValueError(f"'zip_with' got {len(arrs)} array(s) but {len(item_types)} entry(ies) in 'item_types'.")
        resolved_item_types = [
            (
                item_type
                if item_type is None or isinstance(item_type, pa.DataType)
                else rich_to_pyarrow(item_type, name="zip_with.item_types", respect_nullability=False)
            )
            for item_type in item_types
        ]

    return UnderscoreFunction(
        "zip_with",
        *arrs,
        _underscore_lambda(fn, parameter_types=resolved_item_types),
    )


def array_reduce(
    arr: Underscore,
    initial_value: Underscore | Any,
    arr_item_type: Optional[Union[pa.DataType, type]],
    reduce: Callable[[Underscore, Underscore], Underscore],
    accumulator_type: Optional[Union[pa.DataType, type]] = None,
    output_func: Callable[[Underscore], Underscore] = lambda x: x,
) -> Underscore:
    """
    Reduces an array to a single value by applying a function to each element
    along with an accumulator.

    Parameters
    ----------
    arr
        An array of values
    initial_value
        The initial value for the accumulator
    reduce
        A function that takes (accumulator, item) and returns the new accumulator value
    arr_item_type
        Optional type of each item in the array. When omitted, Chalk will attempt to infer
        the callback input type later from the surrounding function signature.
    accumulator_type
        The Optional type of the accumulator result. Typically inferred from initial_value.
    output_func
        Optional function to transform the final accumulator value

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    scores: list[int]
    ...    total_score: int = F.array_reduce(
    ...        arr=_.scores,
    ...        initial_value=0,
    ...        arr_item_type=int,
    ...        reduce=lambda acc, score: acc + score,
    ...    )
    """
    accumulator_type_arrow: Optional[pa.DataType] = None
    initial_value_type_arrow: Optional[pa.DataType] = None
    arr_item_type_arrow: Optional[pa.DataType] = None

    if accumulator_type is not None:
        if not isinstance(accumulator_type, pa.DataType):
            accumulator_type_arrow = rich_to_pyarrow(
                accumulator_type,
                name="array_reduce.accumulator_type",
                respect_nullability=False,
            )
        else:
            accumulator_type_arrow = accumulator_type

    if initial_value is not None:
        # Try to infer accumulator type from initial_value if not provided
        if not isinstance(initial_value, Underscore):
            # If initial_value is a pyarrow scalar, extract its type
            try:
                if isinstance(initial_value, pa.DataType):
                    initial_value_type_arrow = initial_value
                elif isinstance(initial_value, pa.Scalar):
                    accumulator_type = initial_value.type
                else:
                    # Try to infer type from Python literal value
                    inferred_scalar = pa.scalar(initial_value)
                    accumulator_type = inferred_scalar.type
            except (TypeError, pa.ArrowInvalid):
                raise ValueError("Could not infer type of initial_value; please provide accumulator_type explicitly.")

    if (
        accumulator_type_arrow is None
        and initial_value_type_arrow is None
        and not isinstance(initial_value, Underscore)
    ):
        raise ValueError("initial_value type could not be determined; please provide it explicitly.")

    if accumulator_type_arrow is None and initial_value_type_arrow is not None:
        accumulator_type_arrow = initial_value_type_arrow

    if arr_item_type is not None and not isinstance(arr_item_type, pa.DataType):
        arr_item_type_arrow = rich_to_pyarrow(
            arr_item_type,
            name="array_reduce.arr_item_type",
            respect_nullability=False,
        )
    elif arr_item_type is not None:
        arr_item_type_arrow = arr_item_type

    reduce_lambda_param_types = [accumulator_type_arrow, arr_item_type_arrow]

    reduce_lambda = _underscore_lambda(reduce, parameter_types=reduce_lambda_param_types)
    output_lambda = _underscore_lambda(output_func, parameter_type=accumulator_type_arrow)

    return UnderscoreFunction(
        "array_reduce",
        arr,
        initial_value,
        reduce_lambda,
        output_lambda,
    )


def array_max(arr: Underscore):
    """
    Returns the maximum value in an array.

    Parameters
    ----------
    arr
        The array to find the maximum value in.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Wordle:
    ...    id: str
    ...    words: list[str] = ["crane", "kayak", "plots", "fight", "exact", "zebra", "hello", "world"]
    ...    longest_word: str = F.array_max(_.words)
    """
    return UnderscoreFunction("array_max", arr)


def array_min(arr: Underscore):
    """
    Returns the minimum value in an array.

    Parameters
    ----------
    arr
        The array to find the minimum value in.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Wordle:
    ...    id: str
    ...    words: list[str] = ["crane", "kayak", "plots", "fight", "exact", "zebra", "hello", "world"]
    ...    shortest_word: str = F.array_min(_.words)
    """
    return UnderscoreFunction("array_min", arr)


def array_distinct(arr: Underscore):
    """
    Returns an array with distinct elements from the input array.

    Parameters
    ----------
    arr
        The array to extract distinct elements from.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    tags: list[str]
    ...    unique_tags: list[str] = F.array_distinct(_.tags)
    """
    return UnderscoreFunction("array_distinct", arr)


def contains(arr: Underscore | list[Any] | set[Any], value: Any):
    """
    Returns whether the array contains the value.

    Parameters
    ----------
    arr
        The array to check for the value.
    value
        The value to check for in the array.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class APIRequest:
    ...    id: str
    ...    headers: list[str]
    ...    has_user_agent: bool = F.contains(_.headers, "User-Agent")
    """
    return UnderscoreFunction("contains", arr, value)


def is_in(value: Underscore | Any, arr: Underscore | list[Any] | set[Any]):
    """
    Returns whether the value is in the array.

    Parameters
    ----------
    value
        The value to check for in the array.
    arr
        The array to search for the value.

    Returns
    -------
    Boolean indicating whether the value is present in the array.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    role: str
    ...    is_admin: bool = F.is_in(_.role, ["admin", "superuser"])

    >>> # With dynamic array
    >>> @features
    ... class APIRequest:
    ...    id: str
    ...    user_id: str
    ...    allowed_users: list[str]
    ...    is_allowed: bool = F.is_in(_.user_id, _.allowed_users)
    """
    if isinstance(arr, Underscore):
        return UnderscoreFunction("contains", arr, value)
    if len(arr) < 1:
        raise ValueError("Expected input array to have at least one element")
    try:
        map_const = pa.scalar(
            {elem: None for elem in arr},
            type=pa.map_(rich_to_pyarrow(type(next(iter(arr))), name="arr_type"), pa.null()),
        )
    except pa.ArrowInvalid as ai:
        raise ValueError("Expected constant input array to have entries all of the same type") from ai
    return UnderscoreFunction("map_key_exists", map_const, value)


def cardinality(arr: Underscore):
    """
    Returns the number of elements in an array.

    Parameters
    ----------
    arr
        The array to count the number of elements in.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Wordle:
    ...    id: str
    ...    words: list[str]
    ...    num_words: int = F.cardinality(_.words)
    """
    return UnderscoreFunction("cardinality", arr)


########################################################################################################################
# Additional Aggregations                                                                                              #
########################################################################################################################


def haversine(
    lat1: Underscore | Any,
    lon1: Underscore | Any,
    lat2: Underscore | Any,
    lon2: Underscore | Any,
    unit: Literal["degrees", "radians"] = "radians",
):
    """
    Compute the haversine distance (in kilometers) between two points on Earth. By default
    the inputs should be in radians, but alternate input units can be specified through the
    `unit` parameter.

    Parameters
    ----------
    lat1
        The latitude of the first point in radians.
    lon1
        The longitude of the first point in radians.
    lat2
        The latitude of the second point in radians.
    lon2
        The longitude of the second point in radians.
    unit:
        The unit of the input [lat1, lon1, lat2, lon2].
        The default is radians.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Location:
    ...    id: str
    ...    lat1: float
    ...    lon1: float
    ...    lat2: float
    ...    lon2: float
    ...    distance: float = F.haversine(_.lat1, _.lon1, _.lat2, _.lon2, unit="degrees")
    """
    if unit == "degrees":
        lat1 = radians(lat1)
        lon1 = radians(lon1)
        lat2 = radians(lat2)
        lon2 = radians(lon2)

    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = power(sin(dlat / 2), 2) + cos(lat1) * cos(lat2) * power(sin(dlon / 2), 2)
    c = 2 * asin(sqrt(a))
    r = 6371  # Radius of earth in kilometers.
    return if_then_else(
        is_null(lat1) | is_null(lon1) | is_null(lat2) | is_null(lon2),
        None,
        c * r,
    )


def h3_lat_lon_to_cell(
    lat: Underscore | Any,
    lon: Underscore | Any,
    resolution: Underscore | int,
    unit: Literal["degrees", "radians"] = "radians",
):
    """
    Convert latitude and longitude to an H3 cell at the specified resolution.

    Parameters
    ----------
    lat
        The latitude of the point.
    lon
        The longitude of the point.
    resolution
        The H3 resolution (integer).
    unit
        The unit of the input latitude and longitude. Either "degrees" or "radians".
        The default is "radians".

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Location:
    ...    id: str
    ...    lat: float
    ...    lon: float
    ...    h3_cell: str = F.h3_lat_lon_to_cell(_.lat, _.lon, 9, unit="degrees")
    """
    if unit == "degrees":
        lat = radians(lat)
        lon = radians(lon)

    return UnderscoreFunction("h3_lat_lon_to_cell", lat, lon, resolution)


def h3_cell_to_lat_lon(
    cell: str,
    return_unit: Literal["degrees", "radians"] = "degrees",
):
    """
    Convert H3 cell to latitude and longitude. Returns as an list of floats where the first element is latitude
    and the second element is longitude.

    Parameters
    ----------
    cell
        h3 cell
    return_unit
        units used for the returned latitude and longitude. (Degrees or Radians)

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features, LatLon
    >>> @features
    ... class Location:
    ...    id: str
    ...    h3_cell: str
    ...    lat_lon: LatLon = F.h3_cell_to_lat_lon(_.h3_cell, return_unit="degrees")
    """
    if return_unit == "degrees":
        return UnderscoreFunction("h3_cell_to_lat_lon_degrees", cell)
    elif return_unit == "radians":
        return UnderscoreFunction("h3_cell_to_lat_lon_radians", cell)
    else:
        raise ValueError("Could not call h3_cell_to_lat_lon. Only degrees and radians return units are accepted.")


########################################################################################################################
# Geospatial (ST_*) functions                                                                                          #
#                                                                                                                      #
# Geometry values are represented as WKB (Well-Known Binary) stored in `bytes` features. Functions that accept or      #
# return an array of geometries use `list[bytes]`. These wrap the geometry scalar functions registered in the Chalk    #
# function registry; see `chalk_function_registry/geospatial_functions.h` for the source-of-truth definitions.         #
########################################################################################################################


# --- constructors ---------------------------------------------------------------------------------------------------


def st_point(x: Underscore | Any, y: Underscore | Any):
    """
    Construct a point geometry (WKB) from `x` and `y` coordinates.

    Parameters
    ----------
    x
        The x (longitude) coordinate.
    y
        The y (latitude) coordinate.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Location:
    ...     id: str
    ...     lon: float
    ...     lat: float
    ...     point: bytes = F.st_point(_.lon, _.lat)
    """
    return UnderscoreFunction("st_point", x, y)


def st_polygon(wkt: Underscore | Any):
    """
    Construct a polygon geometry (WKB) from a WKT (Well-Known Text) string.

    Parameters
    ----------
    wkt
        The WKT string describing the polygon, e.g. ``"POLYGON ((0 0, 0 1, 1 1, 1 0, 0 0))"``.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Region:
    ...     id: str
    ...     wkt: str
    ...     polygon: bytes = F.st_polygon(_.wkt)
    """
    return UnderscoreFunction("st_polygon", wkt)


def st_geometryfromtext(wkt: Underscore | Any):
    """
    Construct a geometry (WKB) from a WKT (Well-Known Text) string.

    Parameters
    ----------
    wkt
        The WKT string describing the geometry, e.g. ``"POINT (1 2)"``.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     wkt: str
    ...     geom: bytes = F.st_geometryfromtext(_.wkt)
    """
    return UnderscoreFunction("st_geometryfromtext", wkt)


def st_linefromtext(wkt: Underscore | Any):
    """
    Construct a linestring geometry (WKB) from a WKT (Well-Known Text) string.

    Parameters
    ----------
    wkt
        The WKT string describing the linestring, e.g. ``"LINESTRING (0 0, 1 1, 2 2)"``.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     wkt: str
    ...     line: bytes = F.st_linefromtext(_.wkt)
    """
    return UnderscoreFunction("st_linefromtext", wkt)


def st_linestring(points: Underscore | Any):
    """
    Construct a linestring geometry (WKB) from an array of point geometries.

    Parameters
    ----------
    points
        An array (``list[bytes]``) of point geometries, in order.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     points: list[bytes]
    ...     line: bytes = F.st_linestring(_.points)
    """
    return UnderscoreFunction("st_linestring", points)


def st_multipoint(points: Underscore | Any):
    """
    Construct a multipoint geometry (WKB) from an array of point geometries.

    Parameters
    ----------
    points
        An array (``list[bytes]``) of point geometries.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Cluster:
    ...     id: str
    ...     points: list[bytes]
    ...     multipoint: bytes = F.st_multipoint(_.points)
    """
    return UnderscoreFunction("st_multipoint", points)


def geometry_from_geojson(geojson: Underscore | Any):
    """
    Construct a geometry (WKB) from a GeoJSON string.

    Parameters
    ----------
    geojson
        The GeoJSON string describing the geometry.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geojson: str
    ...     geom: bytes = F.geometry_from_geojson(_.geojson)
    """
    return UnderscoreFunction("geometry_from_geojson", geojson)


# --- text / binary representations ----------------------------------------------------------------------------------


def st_astext(geom: Underscore | Any):
    """
    Convert a geometry (WKB) to its WKT (Well-Known Text) representation.

    Parameters
    ----------
    geom
        The geometry to convert (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     wkt: str = F.st_astext(_.geom)
    """
    return UnderscoreFunction("st_astext", geom)


def geometry_as_geojson(geom: Underscore | Any):
    """
    Convert a geometry (WKB) to its GeoJSON string representation.

    Parameters
    ----------
    geom
        The geometry to convert (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     geojson: str = F.geometry_as_geojson(_.geom)
    """
    return UnderscoreFunction("geometry_as_geojson", geom)


# --- relation predicates --------------------------------------------------------------------------------------------


def st_contains(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometry `a` contains geometry `b`.

    Parameters
    ----------
    a
        The containing geometry (WKB bytes).
    b
        The geometry tested for containment (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Region:
    ...     id: str
    ...     boundary: bytes
    ...     point: bytes
    ...     hit: bool = F.st_contains(_.boundary, _.point)
    """
    return UnderscoreFunction("st_contains", a, b)


def st_crosses(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometry `a` crosses geometry `b`.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     crosses: bool = F.st_crosses(_.a, _.b)
    """
    return UnderscoreFunction("st_crosses", a, b)


def st_disjoint(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometries `a` and `b` are disjoint (share no points).

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     disjoint: bool = F.st_disjoint(_.a, _.b)
    """
    return UnderscoreFunction("st_disjoint", a, b)


def st_equals(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometries `a` and `b` are topologically equal.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     equal: bool = F.st_equals(_.a, _.b)
    """
    return UnderscoreFunction("st_equals", a, b)


def st_intersects(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometries `a` and `b` intersect (share at least one point).

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     intersects: bool = F.st_intersects(_.a, _.b)
    """
    return UnderscoreFunction("st_intersects", a, b)


def st_overlaps(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometries `a` and `b` overlap.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     overlaps: bool = F.st_overlaps(_.a, _.b)
    """
    return UnderscoreFunction("st_overlaps", a, b)


def st_touches(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometries `a` and `b` touch (share a boundary but no interior).

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     touches: bool = F.st_touches(_.a, _.b)
    """
    return UnderscoreFunction("st_touches", a, b)


def st_within(a: Underscore | Any, b: Underscore | Any):
    """
    Return whether geometry `a` is within geometry `b`.

    Parameters
    ----------
    a
        The geometry tested for containment (WKB bytes).
    b
        The containing geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Region:
    ...     id: str
    ...     point: bytes
    ...     boundary: bytes
    ...     inside: bool = F.st_within(_.point, _.boundary)
    """
    return UnderscoreFunction("st_within", a, b)


def st_relate(a: Underscore | Any, b: Underscore | Any, pattern: Underscore | Any):
    """
    Return whether geometries `a` and `b` satisfy the given DE-9IM intersection matrix pattern.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).
    pattern
        The DE-9IM pattern string, e.g. ``"T*F**FFF*"``.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     related: bool = F.st_relate(_.a, _.b, "T*F**FFF*")
    """
    return UnderscoreFunction("st_relate", a, b, pattern)


# --- overlay operations ---------------------------------------------------------------------------------------------


def st_boundary(geom: Underscore | Any):
    """
    Return the boundary of a geometry (WKB).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     boundary: bytes = F.st_boundary(_.geom)
    """
    return UnderscoreFunction("st_boundary", geom)


def st_difference(a: Underscore | Any, b: Underscore | Any):
    """
    Return the geometry (WKB) representing the part of `a` that does not intersect `b`.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The geometry to subtract (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     diff: bytes = F.st_difference(_.a, _.b)
    """
    return UnderscoreFunction("st_difference", a, b)


def st_intersection(a: Underscore | Any, b: Underscore | Any):
    """
    Return the geometry (WKB) representing the shared portion of `a` and `b`.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     shared: bytes = F.st_intersection(_.a, _.b)
    """
    return UnderscoreFunction("st_intersection", a, b)


def st_symdifference(a: Underscore | Any, b: Underscore | Any):
    """
    Return the geometry (WKB) representing the symmetric difference of `a` and `b`.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     sym_diff: bytes = F.st_symdifference(_.a, _.b)
    """
    return UnderscoreFunction("st_symdifference", a, b)


def st_union(a: Underscore | Any, b: Underscore | Any):
    """
    Return the geometry (WKB) representing the union of `a` and `b`.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     combined: bytes = F.st_union(_.a, _.b)
    """
    return UnderscoreFunction("st_union", a, b)


def st_envelopeaspts(geom: Underscore | Any):
    """
    Return the lower-left and upper-right corner points of a geometry's bounding box as an array of two points.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     corners: list[bytes] = F.st_envelopeaspts(_.geom)
    """
    return UnderscoreFunction("st_envelopeaspts", geom)


# --- accessors: boolean ---------------------------------------------------------------------------------------------


def st_isvalid(geom: Underscore | Any):
    """
    Return whether a geometry is topologically valid.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     valid: bool = F.st_isvalid(_.geom)
    """
    return UnderscoreFunction("st_isvalid", geom)


def st_issimple(geom: Underscore | Any):
    """
    Return whether a geometry is simple (has no self-intersections).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     simple: bool = F.st_issimple(_.geom)
    """
    return UnderscoreFunction("st_issimple", geom)


def st_isclosed(geom: Underscore | Any):
    """
    Return whether a geometry (linestring) is closed (start point equals end point).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     geom: bytes
    ...     closed: bool = F.st_isclosed(_.geom)
    """
    return UnderscoreFunction("st_isclosed", geom)


def st_isempty(geom: Underscore | Any):
    """
    Return whether a geometry is empty.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     empty: bool = F.st_isempty(_.geom)
    """
    return UnderscoreFunction("st_isempty", geom)


def st_isring(geom: Underscore | Any):
    """
    Return whether a geometry (linestring) is a ring (both closed and simple).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     geom: bytes
    ...     ring: bool = F.st_isring(_.geom)
    """
    return UnderscoreFunction("st_isring", geom)


# --- accessors: numeric ---------------------------------------------------------------------------------------------


def st_area(geom: Underscore | Any):
    """
    Return the area of a geometry.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     area: float = F.st_area(_.geom)
    """
    return UnderscoreFunction("st_area", geom)


def st_length(geom: Underscore | Any):
    """
    Return the length of a linestring (or the perimeter of a polygon).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     geom: bytes
    ...     length: float = F.st_length(_.geom)
    """
    return UnderscoreFunction("st_length", geom)


def st_distance(a: Underscore | Any, b: Underscore | Any):
    """
    Return the minimum distance between geometries `a` and `b`.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     distance: float = F.st_distance(_.a, _.b)
    """
    return UnderscoreFunction("st_distance", a, b)


def st_x(geom: Underscore | Any):
    """
    Return the x (longitude) coordinate of a point geometry.

    Parameters
    ----------
    geom
        The point geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Location:
    ...     id: str
    ...     point: bytes
    ...     x: float = F.st_x(_.point)
    """
    return UnderscoreFunction("st_x", geom)


def st_y(geom: Underscore | Any):
    """
    Return the y (latitude) coordinate of a point geometry.

    Parameters
    ----------
    geom
        The point geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Location:
    ...     id: str
    ...     point: bytes
    ...     y: float = F.st_y(_.point)
    """
    return UnderscoreFunction("st_y", geom)


def st_xmin(geom: Underscore | Any):
    """
    Return the minimum x coordinate of a geometry's bounding box.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     xmin: float = F.st_xmin(_.geom)
    """
    return UnderscoreFunction("st_xmin", geom)


def st_xmax(geom: Underscore | Any):
    """
    Return the maximum x coordinate of a geometry's bounding box.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     xmax: float = F.st_xmax(_.geom)
    """
    return UnderscoreFunction("st_xmax", geom)


def st_ymin(geom: Underscore | Any):
    """
    Return the minimum y coordinate of a geometry's bounding box.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     ymin: float = F.st_ymin(_.geom)
    """
    return UnderscoreFunction("st_ymin", geom)


def st_ymax(geom: Underscore | Any):
    """
    Return the maximum y coordinate of a geometry's bounding box.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     ymax: float = F.st_ymax(_.geom)
    """
    return UnderscoreFunction("st_ymax", geom)


# --- accessors: other scalars ---------------------------------------------------------------------------------------


def st_geometrytype(geom: Underscore | Any):
    """
    Return the geometry type name (e.g. ``"ST_Point"``, ``"ST_Polygon"``).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     geom_type: str = F.st_geometrytype(_.geom)
    """
    return UnderscoreFunction("st_geometrytype", geom)


def st_numgeometries(geom: Underscore | Any):
    """
    Return the number of geometries in a geometry collection.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Collection:
    ...     id: str
    ...     geom: bytes
    ...     count: int = F.st_numgeometries(_.geom)
    """
    return UnderscoreFunction("st_numgeometries", geom)


def st_numinteriorring(geom: Underscore | Any):
    """
    Return the number of interior rings in a polygon.

    Parameters
    ----------
    geom
        The polygon geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Region:
    ...     id: str
    ...     geom: bytes
    ...     holes: int = F.st_numinteriorring(_.geom)
    """
    return UnderscoreFunction("st_numinteriorring", geom)


def st_numpoints(geom: Underscore | Any):
    """
    Return the number of points in a geometry.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     num_points: int = F.st_numpoints(_.geom)
    """
    return UnderscoreFunction("st_numpoints", geom)


def st_dimension(geom: Underscore | Any):
    """
    Return the inherent dimension of a geometry (0 = point, 1 = line, 2 = area).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     dim: int = F.st_dimension(_.geom)
    """
    return UnderscoreFunction("st_dimension", geom)


# --- accessors: geometry --------------------------------------------------------------------------------------------


def st_centroid(geom: Underscore | Any):
    """
    Return the centroid of a geometry as a point (WKB).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     centroid: bytes = F.st_centroid(_.geom)
    """
    return UnderscoreFunction("st_centroid", geom)


def st_convexhull(geom: Underscore | Any):
    """
    Return the convex hull of a geometry (WKB).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     hull: bytes = F.st_convexhull(_.geom)
    """
    return UnderscoreFunction("st_convexhull", geom)


def st_exteriorring(geom: Underscore | Any):
    """
    Return the exterior ring of a polygon as a linestring (WKB).

    Parameters
    ----------
    geom
        The polygon geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Region:
    ...     id: str
    ...     geom: bytes
    ...     ring: bytes = F.st_exteriorring(_.geom)
    """
    return UnderscoreFunction("st_exteriorring", geom)


def st_envelope(geom: Underscore | Any):
    """
    Return the bounding box of a geometry as a polygon (WKB).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     envelope: bytes = F.st_envelope(_.geom)
    """
    return UnderscoreFunction("st_envelope", geom)


def st_startpoint(geom: Underscore | Any):
    """
    Return the first point of a linestring as a point (WKB).

    Parameters
    ----------
    geom
        The linestring geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     geom: bytes
    ...     start: bytes = F.st_startpoint(_.geom)
    """
    return UnderscoreFunction("st_startpoint", geom)


def st_endpoint(geom: Underscore | Any):
    """
    Return the last point of a linestring as a point (WKB).

    Parameters
    ----------
    geom
        The linestring geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     geom: bytes
    ...     end: bytes = F.st_endpoint(_.geom)
    """
    return UnderscoreFunction("st_endpoint", geom)


def st_pointn(geom: Underscore | Any, n: Underscore | int):
    """
    Return the `n`-th point of a linestring as a point (WKB). The index is 1-based.

    Parameters
    ----------
    geom
        The linestring geometry (WKB bytes).
    n
        The 1-based index of the point to return.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Path:
    ...     id: str
    ...     geom: bytes
    ...     second_point: bytes = F.st_pointn(_.geom, 2)
    """
    return UnderscoreFunction("st_pointn", geom, n)


def st_geometryn(geom: Underscore | Any, n: Underscore | int):
    """
    Return the `n`-th geometry from a geometry collection (WKB). The index is 1-based.

    Parameters
    ----------
    geom
        The geometry collection (WKB bytes).
    n
        The 1-based index of the geometry to return.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Collection:
    ...     id: str
    ...     geom: bytes
    ...     first: bytes = F.st_geometryn(_.geom, 1)
    """
    return UnderscoreFunction("st_geometryn", geom, n)


def st_interiorringn(geom: Underscore | Any, n: Underscore | int):
    """
    Return the `n`-th interior ring of a polygon as a linestring (WKB). The index is 1-based.

    Parameters
    ----------
    geom
        The polygon geometry (WKB bytes).
    n
        The 1-based index of the interior ring to return.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Region:
    ...     id: str
    ...     geom: bytes
    ...     first_hole: bytes = F.st_interiorringn(_.geom, 1)
    """
    return UnderscoreFunction("st_interiorringn", geom, n)


def st_buffer(geom: Underscore | Any, distance: Underscore | float):
    """
    Return a geometry (WKB) that represents all points within `distance` of the input geometry.

    Parameters
    ----------
    geom
        The geometry (WKB bytes).
    distance
        The buffer distance.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     buffered: bytes = F.st_buffer(_.geom, 1.5)
    """
    return UnderscoreFunction("st_buffer", geom, distance)


# --- accessors: geometry arrays -------------------------------------------------------------------------------------


def st_points(geom: Underscore | Any):
    """
    Return all the points of a geometry as an array of point geometries (``list[bytes]``).

    Parameters
    ----------
    geom
        The geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Shape:
    ...     id: str
    ...     geom: bytes
    ...     points: list[bytes] = F.st_points(_.geom)
    """
    return UnderscoreFunction("st_points", geom)


def st_interiorrings(geom: Underscore | Any):
    """
    Return all the interior rings of a polygon as an array of linestring geometries (``list[bytes]``).

    Parameters
    ----------
    geom
        The polygon geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Region:
    ...     id: str
    ...     geom: bytes
    ...     holes: list[bytes] = F.st_interiorrings(_.geom)
    """
    return UnderscoreFunction("st_interiorrings", geom)


def st_geometries(geom: Underscore | Any):
    """
    Return the sub-geometries of a geometry collection as an array (``list[bytes]``).

    Parameters
    ----------
    geom
        The geometry collection (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Collection:
    ...     id: str
    ...     geom: bytes
    ...     parts: list[bytes] = F.st_geometries(_.geom)
    """
    return UnderscoreFunction("st_geometries", geom)


def geometry_nearest_points(a: Underscore | Any, b: Underscore | Any):
    """
    Return the two nearest points between geometries `a` and `b` as a two-element array (``list[bytes]``).

    The first element is the point on `a` nearest to `b`, and the second is the point on `b` nearest to `a`.

    Parameters
    ----------
    a
        The first geometry (WKB bytes).
    b
        The second geometry (WKB bytes).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Pair:
    ...     id: str
    ...     a: bytes
    ...     b: bytes
    ...     nearest: list[bytes] = F.geometry_nearest_points(_.a, _.b)
    """
    return UnderscoreFunction("geometry_nearest_points", a, b)


def cast(expr: Any, dtype: pa.DataType | type[Any]):
    """Cast an expression to a different type.

    Parameters
    ----------
    expr
        The expression to cast.
    dtype
        The type to cast the expression to.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    user_id: "User.id"
    ...    merchant_id: "Merchant.id"
    ...    user_merchant_id: "UserMerchant.id" = (
    ...        F.cast(_.user_id, str) + "_" +
    ...        F.cast(_.merchant_id, str)
    ...    )
    """
    if isinstance(dtype, type) and issubclass(dtype, Enum):
        return if_then_else(contains([member.value for member in dtype], expr), expr, None)
    return UnderscoreCast(expr, dtype if isinstance(dtype, pa.DataType) else rich_to_pyarrow(dtype, "underscore cast"))


def from_base(value: Any, base: int | Underscore):
    """Convert a number in a base to an integer.

    Parameters
    ----------
    value
        The number to convert.
    base
        The base of the number. Must be between 2 and 36.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    base_16: str
    ...    base_10: int = F.from_base(_.base_16, 16)
    """
    if isinstance(base, int) and (base < 2 or base > 36):
        raise ValueError(f"Base must be between 2 and 36. Got {base}.")
    return UnderscoreFunction("from_base", value, base)


def round(value: Any, digits: int | None = None):
    """Round a number to the nearest integer.

    Parameters
    ----------
    value
        The number to round.
    digits
        The number of significant digits to round to. If `None`, the number is rounded to the nearest integer.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    amount: float
    ...    rounded_amount: int = F.round(_.amount)
    """
    if digits is not None:
        return UnderscoreFunction("round", value, digits)
    return UnderscoreFunction("round", value)


def bankers_round(value: Any, digits: int | None = None):
    """Round a number to the nearest integer. Values exactly halfway round to the nearest even integer.

    Parameters
    ----------
    value
        The number to round.
    digits
        The number of significant digits to round to. If `None`, the number is banker's rounded to the nearest integer.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class Transaction:
    ...    id: str
    ...    amount: float
    ...    rounded_amount: int = F.bankers_round(_.amount)
    """
    if digits is not None:
        return UnderscoreFunction("bankers_round", value, digits)
    return UnderscoreFunction("bankers_round", value)


def max(*values: Any):
    """
    Returns the maximum value in a list of values.
    This function is meant to be supplied with several
    columns, not with a single has-many or `DataFrame`.

    Input `None` values are ignored. If all inputs are `None`, then `None` is returned.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    score_1: float
    ...    score_2: float
    ...    max_score: float = F.max(_.score_1, _.score_2)
    """
    if len(values) == 0:
        return None
    if len(values) == 1:
        return values[0]
    return UnderscoreFunction(
        "scalar_max",
        values[0],
        max(*values[1:]),
        _chalk__repr_override=f"F.max({', '.join(str(value) for value in values)})",
    )


max._chalk__method_chaining_predicate = (  # pyright: ignore[reportFunctionMemberAccess]
    lambda underscore_call: len(underscore_call._chalk__args) > 0
)


def min(*values: Any):
    """
    Returns the minimum value in a list of values.
    This function is meant to be supplied with several
    columns, not with a single has-many or `DataFrame`.

    Input `None` values are ignored. If all inputs are `None`, then `None` is returned.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...    id: str
    ...    score_1: float
    ...    score_2: float
    ...    min_score: float = F.min(_.score_1, _.score_2)
    """
    if len(values) == 0:
        return None
    if len(values) == 1:
        return values[0]
    return UnderscoreFunction(
        "scalar_min",
        values[0],
        min(*values[1:]),
        _chalk__repr_override=f"F.min({', '.join(str(value) for value in values)})",
    )


min._chalk__method_chaining_predicate = (  # pyright: ignore[reportFunctionMemberAccess]
    lambda underscore_call: len(underscore_call._chalk__args) > 0
)


def jinja(template: str):
    """
    Renders a Jinja template using feature values as context.
    Supports a subset of Jinja features, specifically: variables and for loops.
    Feature FQNs referenced in the template are automatically resolved as context variables.

    Parameters
    ----------
    template
        The Jinja template to render. Reference features by their fully-qualified name (e.g. ``User.id``).

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import features, DataFrame
    >>> @features
    ... class User:
    ...    id: str
    ...    score: float
    ...    transactions: "DataFrame[Transaction]"
    ...    description: str = F.jinja("User {{User.id}}. Score: {{User.score}}. Transactions: {% for txn in User.transactions %}{{txn.description}},{% endfor %}")
    """
    return UnderscoreFunction("jinja", template=template)


def minijinja(template: str, schema: str):
    """
    Renders a MiniJinja template using an explicit JSON context.
    Supports a subset of Jinja features, specifically: variables and for loops.
    Unlike :func:`jinja`, the context is provided explicitly as a JSON string rather than
    being derived from feature FQNs in the template.

    Parameters
    ----------
    template
        The Jinja template to render.
    schema
        A JSON string providing the context variables available in the template.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import features
    >>> @features
    ... class User:
    ...    id: str
    ...    score: float
    ...    context: str
    ...    description: str = F.minijinja("User {{id}}. Score: {{score}}.", _.context)
    """
    return UnderscoreFunction("minijinja_render", template, schema)


########################################################################################################################
# Matagg Bucket Helper Functions                                                                                       #
########################################################################################################################


def _get_chalk_bucket_n(value: Underscore, bucket_duration: str, initial_bucket_start: dt.datetime | None, n: int):
    if bucket_duration in {"all", "infinity"}:
        raise ValueError(f"Invalid bucket duration for `current_bucket_start`: {bucket_duration}")

    bucket_duration_seconds = parse_chalk_duration_s(bucket_duration)

    if bucket_duration_seconds <= 0:
        raise ValueError("Bucket duration must be greater than 0.")

    now_us = UnderscoreFunction("to_unixtime", value)
    bucket_start_us = (
        initial_bucket_start.replace(tzinfo=initial_bucket_start.tzinfo or dt.timezone.utc).timestamp()
        if initial_bucket_start
        else 0
    )
    seconds_from_start = now_us - bucket_start_us
    bucket_index = UnderscoreFunction("floor", seconds_from_start / bucket_duration_seconds)
    return bucket_index * bucket_duration_seconds + bucket_start_us + n * bucket_duration_seconds


def current_bucket_start(value: Underscore, bucket_duration: str, initial_bucket_start: dt.datetime | None = None):
    """
    Given a bucket duration, determines the start time of the currently active bucket. The currently active bucket is
    the bucket in which the feature `value` falls into. `value` should be a datetime feature and will often be
    set to `_.chalk_now`.  If `initial_bucket_start` is passed this overrides the initial bucket startime, which
    otherwise defaults to unixtime 0: 1970-01-01. This function is typically used in conjunction with materialized
    aggs.

    Parameters
    ----------
    value
        The datetime feature for which the current bucket end time is determined (likely _.chalk_now).
    initial_bucket_start
        The start time of the bucket.
    bucket_duration
        The duration of the bucket (as a chalk duration): "1d", "12h", etc.

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class MataggFeature:
    ...    id: str
    ...    current_bucket_start: float = F.current_bucket_start(_.chalk_now, "1d")
    """
    return UnderscoreFunction(
        "from_unixtime",
        _get_chalk_bucket_n(value, bucket_duration=bucket_duration, initial_bucket_start=initial_bucket_start, n=0),
    )


def current_bucket_end(value: Underscore, bucket_duration: str, initial_bucket_start: dt.datetime | None = None):
    """
    Given a bucket duration, determines the end time of the currently active bucket. The currently active bucket is
    the bucket in which the feature `value` falls into. `value` should be a datetime feature and will often be
    set to `_.chalk_now`.  If `initial_bucket_start` is passed this overrides the initial bucket startime, which
    otherwise defaults to unixtime 0: 1970-01-01. This function is typically used in conjunction with materialized
    aggs.

    Parameters
    ----------
    value
        The datetime feature for which the current bucket end time is determined (likely _.chalk_now).
    initial_bucket_start
        The start time of the bucket.
    bucket_duration
        The duration of the bucket (as a chalk duration): "1d", "12h", etc.

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class MataggFeature:
    ...    id: str
    ...    current_bucket_end: float = F.current_bucket_end(_.chalk_now, "1d")
    """
    return UnderscoreFunction(
        "from_unixtime",
        _get_chalk_bucket_n(value, bucket_duration=bucket_duration, initial_bucket_start=initial_bucket_start, n=1),
    )


def nth_bucket_start(value: Underscore, bucket_duration: str, n: int, initial_bucket_start: dt.datetime | None = None):
    """
    Given a bucket duration, determines the start time of the bucket n positions away from the currently active bucket.
    The currently active bucket is the bucket in which the feature `value` falls into. `value` should be a datetime feature and will often be
    set to `_.chalk_now`. If n is positive this will return buckets in the future and if n is negative this will return buckets in the past.
    For instance, an n of -1 will return the previous buckets start time.

    If `initial_bucket_start` is passed this overrides the initial bucket startime, which otherwise defaults to unixtime 0: 1970-01-01. This
    function is typically used in conjunction with materialized aggs.

    Parameters
    ----------
    value
        The datetime feature for which the current bucket end time is determined (likely _.chalk_now).
    initial_bucket_start
        The start time of the bucket.
    n
        The nth bucket to calculate the absolute end time for.
    bucket_duration
        The duration of the bucket (as a chalk duration): "1d", "12h", etc.

    Examples
    --------
    >>> import chalk.functions as F
    >>> import datetime as dt
    >>> @features
    ... class MataggFeature:
    ...    id: str
    ...    previous_bucket_start: dt.datetime=  F.nth_bucket_start(_.chalk_now, bucket_duration="1d", n=-1)
    """
    return UnderscoreFunction(
        "from_unixtime",
        _get_chalk_bucket_n(value, bucket_duration=bucket_duration, initial_bucket_start=initial_bucket_start, n=n),
    )


def nth_bucket_end(value: Underscore, bucket_duration: str, n: int, initial_bucket_start: dt.datetime | None = None):
    """
    Given a bucket duration, determines the end time of the bucket n positions away from the currently active bucket.
    The currently active bucket is the bucket in which the feature `value` falls into. `value` should be a datetime feature and will often be
    set to `_.chalk_now`. If n is positive this will return buckets in the future and if n is negative this will return buckets in the past.
    For instance, an n of -1 will return the previous buckets end time (which is equivalent to the current buckets start time).

    If `initial_bucket_start` is passed this overrides the initial bucket startime, which otherwise defaults to unixtime 0: 1970-01-01. This
    function is typically used in conjunction with materialized aggs.

    Parameters
    ----------
    value
        The datetime feature for which the current bucket end time is determined (likely _.chalk_now).
    bucket_duration
        The duration of the bucket (as a chalk duration): "1d", "12h", etc.
    n
        The nth bucket to calculate the absolute end time for.
    initial_bucket_start
        The start time of the bucket.

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class MataggFeature:
    ...    id: str
    ...    next_bucket_end: float = F.current_bucket_end(_.chalk_now, "1d", n=1)
    """
    return UnderscoreFunction(
        "from_unixtime",
        _get_chalk_bucket_n(value, bucket_duration=bucket_duration, initial_bucket_start=initial_bucket_start, n=1 + n),
    )


########################################################################################################################
# ML Models                                                                                                            #
########################################################################################################################


def onnx_run(
    observation: Underscore,
    state: Underscore,
    *,
    model: str,
) -> Underscore:
    """
    Run one step of a recurrent ONNX model: `new_state = graph(state, observation)`.

    The model must take exactly two float32 inputs named `state` and `observation`, and return a
    single output whose width matches `state`. Gated recurrences (GRU, LSTM) are as valid as
    linear ones -- nothing inspects the graph.

    This is designed to be the step of a `history_fold`, which is what lets an embedding be
    updated incrementally from a stream rather than recomputed from the whole history.

    Parameters
    ----------
    observation
        The incoming event's vector.
    state
        The running state to advance.
    model
        Path to the ONNX model, as mounted by the model registry.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import features, feature, DataFrame, Vector, _
    >>> @features
    ... class Event:
    ...     id: int
    ...     user_id: "User.id"
    ...     embedding: Vector[256]
    ...     ts: datetime
    >>> @features
    ... class User:
    ...     id: int
    ...     events: DataFrame[Event]
    ...     user_embedding: Vector[256] = feature(
    ...         expression=_.events[_.embedding,].history_fold(
    ...             backfill_order=_.ts,
    ...             function=lambda event, previous: F.onnx_run(event, previous, model="/models/gru.onnx"),
    ...             initial_value=[0.0] * 256,
    ...         ),
    ...         materialization=True,
    ...     )
    """
    return UnderscoreFunction.with_f_dot_repr("onnx_run", observation, state, model)


def inference(
    model: ModelVersion,
    inputs: list[Underscore | Any] | Underscore,
    resource_hint: ResourceHint | None = None,
    resource_group: str | None = None,
    venv: str | None = None,
) -> Underscore | Feature:
    """
    Run inference on a deployed ML model.

    Parameters
    ----------
    model
        A reference to a deployed model version.
    inputs
        A list of features which were used to train the model.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> from chalk.models import ModelReference
    >>> user_churn_risk = ModelReference.from(name="user_churn_model", version=1)
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: bool = F.inference(
    ...       user_churn_risk,
    ...       inputs=[_.a, _.b, _.c, _.d, _.e]
    ...    )
    """
    if not isinstance(model, ModelVersion):  #  type: ignore[unreachable]
        raise ValueError(f"First input to F.inference must be a `ModelVersion`, but got {type(model)}.")

    return generate_inference_resolver(
        model_version=model, inputs=inputs, resource_hint=resource_hint, resource_group=resource_group, venv=venv
    )


def ordinal_encode(feature: Underscore, options: list[Any], default: int | None = None) -> Underscore:
    """
    Encode a categorical feature into an ordinal integer value.

    Parameters
    ----------
    feature
        The feature to encode.
    options
        The options to encode. The order of the values determines the encoding.
        The type must be hashable, orderable and consistent with the feature
        type.
    default
        The value to use for any values not in the list of values.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class User:
    ...     id: str
    ...     category: str
    ...     category_ord: str = F.ordinal_encode(_.category, options=["A", "B", "C"], default_value="A")
    """
    return map_dict({v: i for i, v in enumerate(sorted(options))}, feature, default=default)


def sklearn_decision_tree_regressor(
    *features: Underscore,
    model_path: str,
):
    """
    Load scikit-learn decision tree regressor into an expression from a joblib or pickle file.

    The model must be trained on the same version of scikit-learn that is deployed in your
    Chalk environment.

    Parameters
    ----------
    features
        A list of features which were used to train the model.
    model_path
        A filepath to the scikit-learn logistic regression model.

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: bool = F.sklearn_decision_tree_regressor(
    ...       _.a, _.b, _.c, _.d, _.e,
    ...       model_path=os.path.join(os.environ.get("TARGET_ROOT", "."), "models", "./dt_regressor.joblib")
    ...    )
    """
    return UnderscoreFunction(
        "decision_tree_regressor",
        *features,
        model_path=model_path,
    )


def sklearn_decision_tree_classifier(
    *features: Underscore,
    model_path: str,
    return_probability: bool = False,
    threshold: float | Underscore = 0.5,
):
    """
    Load scikit-learn decision tree classifier into an expression from a joblib or pickle file.

    The model must be trained on the same version of scikit-learn that is deployed in your
    Chalk environment.

    Only binary classification is supported.

    Parameters
    ----------
    features
        A list of features which were used to train the model.
    model_path
        A filepath to the scikit-learn logistic regression model.
    return_probability:
        Whether to return the prediction probability or the predicted class.
    threshold:
        The decision threshold for the model (ignored if probability = True).

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: bool = F.sklearn_decision_tree_classifier(
    ...       _.a, _.b, _.c, _.d, _.e,
    ...       model_path=os.path.join(os.environ.get("TARGET_ROOT", "."), "models", "./dt_classifier.joblib")
    ...       probabiliy=True, threshold=0.7,
    ...    )
    """
    return UnderscoreFunction(
        "decision_tree_classifier",
        *features,
        model_path=model_path,
        return_probability=return_probability,
        threshold=threshold,
    )


def sklearn_random_forest_regressor(
    *features: Underscore,
    model_path: str,
):
    """
    Load scikit-learn random forest regressor into an expression from a joblib or pickle file.

    The model must be trained on the same version of scikit-learn that is deployed in your
    Chalk environment.

    Parameters
    ----------
    features
        A list of features which were used to train the model.
    model_path
        A filepath to the scikit-learn logistic regression model.

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: float = F.sklearn_random_forest_regressor(
    ...       _.a, _.b, _.c, _.d, _.e,
    ...       model_path=os.path.join(os.environ.get("TARGET_ROOT", "."), "models", "./rf_regressor.joblib")
    ...    )
    """
    return UnderscoreFunction(
        "random_forest_regressor",
        *features,
        model_path=model_path,
    )


def sklearn_random_forest_classifier(
    *features: Underscore,
    model_path: str,
    return_probability: bool = False,
    threshold: float = 0.5,
):
    """
    Load scikit-learn random forest classifier into an expression from a joblib or pickle file.

    The model must be trained on the same version of scikit-learn that is deployed in your
    Chalk environment.

    Only binary classification is supported.

    Parameters
    ----------
    features
        A list of features which were used to train the model.
    model_path
        A filepath to the scikit-learn logistic regression model.
    return_probability:
        Whether to return the prediction probability or the predicted class.
    threshold:
        The decision threshold for the model (ignored if probability = True).

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: float = F.sklearn_random_forest_classifier(
    ...       _.a, _.b, _.c, _.d, _.e,
    ...       model_path=os.path.join(os.environ.get("TARGET_ROOT", "."), "models", "./rf_classifier.joblib"),
    ...       probabiliy=True, threshold=0.7,
    ...    )
    """
    return UnderscoreFunction(
        "random_forest_classifier",
        *features,
        model_path=model_path,
        return_probability=return_probability,
        threshold=threshold,
    )


def sklearn_gradient_boosting_regressor(
    *features: Underscore,
    model_path: str,
):
    """
    Load scikit-learn gradient boosting regressor into an expression from a joblib or pickle file.

    The model must be trained on the same version of scikit-learn that is deployed in your
    Chalk environment.

    Parameters
    ----------
    features
        A list of features which were used to train the model.
    model_path
        A filepath to the scikit-learn logistic regression model.

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: float = F.sklearn_gradient_boosting_regressor(
    ...       _.a, _.b, _.c, _.d, _.e,
    ...       model_path=os.path.join(os.environ.get("TARGET_ROOT", "."), "models", "./gb_regressor.joblib"),
    ...    )
    """
    return UnderscoreFunction(
        "gradient_boosting_regressor",
        *features,
        model_path=model_path,
    )


def sklearn_logistic_regression(
    *features: Underscore,
    model_path: str,
    return_probability: bool = False,
    threshold: float | Underscore = 0.5,
):
    """
    Load scikit-learn logistic regression into an expression from a joblib or pickle file.

    The model must be trained on the same version of scikit-learn that is deployed in your
    Chalk environment.

    Only binary classification is supported.

    Parameters
    ----------
    features
        A list of features which were used to train the model.
    model_path
        A filepath to the scikit-learn logistic regression model.
    return_probability:
        Whether to return the prediction probability or the predicted class.
    threshold:
        The decision threshold for the model (ignored if probability = True).

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: float = F.sklearn_logistic_regression(
    ...       _.a, _.b, _.c, _.d, _.e,
    ...       model_path=os.path.join(os.environ.get("TARGET_ROOT", "."), "models", "./logistic.joblib"),
    ...       probabiliy=True, threshold=0.7,
    ...    )
    """
    return UnderscoreFunction(
        "logistic_regression",
        *features,
        model_path=model_path,
        return_probability=return_probability,
        threshold=threshold,
    )


def xgboost_regressor(
    *features: Underscore,
    model_path: str,
):
    """
    Load xgboost regressor into an expression from a joblib or pickle file.

    The model must be trained on the same version of xgboost that is deployed in your
    Chalk environment. The joblib dependency also needs to be included in your
    python requirements.

    Currently, only non-null float features are supported.

    Parameters
    ----------
    features
        A list of the features which were used to train the model.
    model_path
        A filepath to the xgboost resgressor model.

    Examples
    --------
    >>> import chalk.functions as F
    >>> @features
    ... class User:
    ...    id: str
    ...    a: float
    ...    b: float
    ...    c: float
    ...    d: float
    ...    e: float
    ...    prediction: float = F.xgboost_regressor(
    ...       _.a, _.b, _.c, _.d, _.e,
    ...       model_path=os.path.join(os.environ.get("TARGET_ROOT", "."), "models", "./xgb_regressor.joblib"),
    ...    )
    """
    return UnderscoreFunction(
        "xgb_regressor",
        *features,
        model_path=model_path,
    )


def random(n: int | None = None):
    """
    Generate a random number.

    If no arguments are provided, a random float between `[0.0, 1.0)` is returned.
    If `n` is provided, a random integer between `[0, n)` is returned.

    Parameters
    ----------
    n
        The upper bound for the random integer. If `None`, a random float is returned.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class RandomExample:
    ...    id: int
    ...    random_float: float = F.random()
    ...    random_int_bounded: int = F.random(10)
    """
    if n is None:
        return UnderscoreFunction("random")
    return UnderscoreFunction("random", n)


def between(
    value: Underscore | Any,
    low: Underscore | Any,
    high: Underscore | Any,
    *,
    inclusive: Literal["both", "left", "right", "neither"] = "both",
):
    """
    Check if a value is between two bounds (inclusive).

    Parameters
    ----------
    value
        The value to check.
    low
        The lower bound.
    high
        The upper bound.
    inclusive
        Specify if ``"both"`` (default), the ``"left"`` (lower), the ``"right"`` (upper),
        or ``"neither"`` bound(s) should be treated as inclusive.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class RiskAssessment:
    ...    id: str
    ...    score: float
    ...    is_moderate_risk: bool = F.between(_.score, 0.3, 0.7, inclusive="left")
    """
    if inclusive == "both":
        return UnderscoreFunction("between", value, low, high)
    return UnderscoreFunction(
        "and",
        UnderscoreFunction("<=" if inclusive == "left" else "<", low, value),
        UnderscoreFunction("<=" if inclusive == "right" else "<", value, high),
    )


def distinct_from(value1: Underscore | Any, value2: Underscore | Any):
    """
    Check if two values are distinct from each other (including null semantics).

    Parameters
    ----------
    value1
        First value to compare.
    value2
        Second value to compare.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class DataComparison:
    ...    id: str
    ...    current_value: float | None
    ...    previous_value: float | None
    ...    has_changed: bool = F.distinct_from(_.current_value, _.previous_value)
    """
    return UnderscoreFunction("distinct_from", value1, value2)


def secure_random(min_val: Any = None, max_val: Any = None):
    """
    Generate a cryptographically secure random number.

    If no arguments are provided, a random float between `[0.0, 1.0)` is returned.
    If two arguments are provided, a random number between `[min_val, max_val)` is returned.

    Parameters
    ----------
    min_val
        The minimum bound for the random number. If `None`, returns float in [0.0, 1.0).
    max_val
        The maximum bound for the random number. Required if min_val is provided.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class SecurityToken:
    ...    id: str
    ...    token_seed: float = F.secure_random()
    ...    random_score: int = F.secure_random(1, 100)
    """
    if min_val is None and max_val is None:
        return UnderscoreFunction("secure_random")
    elif min_val is not None and max_val is not None:
        return UnderscoreFunction("secure_random", min_val, max_val)
    else:
        raise ValueError("Both min_val and max_val must be provided together")


########################################################################################################################
# Bitwise Functions                                                                                                   #
########################################################################################################################


def bitwise_and(left: Underscore, right: Underscore):
    """
    Perform bitwise AND operation on two integer values.

    Parameters
    ----------
    left
        The left integer operand.
    right
        The right integer operand.

    Returns
    -------
    The result of bitwise AND operation.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class PermissionCheck:
    ...     id: str
    ...     user_permissions: int
    ...     required_permissions: int
    ...     has_permission: int = F.bitwise_and(_.user_permissions, _.required_permissions)
    """
    return UnderscoreFunction("bitwise_and", left, right)


def bitwise_arithmetic_shift_right(value: Underscore, shift: Underscore):
    """
    Perform arithmetic right bit shift operation on an integer value.
    Preserves the sign bit by filling with the sign bit.

    Parameters
    ----------
    value
        The integer value to shift.
    shift
        The number of positions to shift right.

    Returns
    -------
    The result of arithmetic right shift operation.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class DataCompression:
    ...     id: str
    ...     encoded_value: int
    ...     level_shift: int
    ...     decoded_value: int = F.bitwise_arithmetic_shift_right(_.encoded_value, _.level_shift)
    """
    return UnderscoreFunction("bitwise_arithmetic_shift_right", value, shift)


def bitwise_not(value: Underscore):
    """
    Perform bitwise NOT operation on an integer value (one's complement).

    Parameters
    ----------
    value
        The integer value to invert.

    Returns
    -------
    The result of bitwise NOT operation.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class FeatureToggle:
    ...     id: str
    ...     enabled_features: int
    ...     disabled_features: int = F.bitwise_not(_.enabled_features)
    """
    return UnderscoreFunction("bitwise_not", value)


def bitwise_or(left: Underscore, right: Underscore):
    """
    Perform bitwise OR operation on two integer values.

    Parameters
    ----------
    left
        The left integer operand.
    right
        The right integer operand.

    Returns
    -------
    The result of bitwise OR operation.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class PermissionMerge:
    ...     id: str
    ...     base_permissions: int
    ...     additional_permissions: int
    ...     combined_permissions: int = F.bitwise_or(_.base_permissions, _.additional_permissions)
    """
    return UnderscoreFunction("bitwise_or", left, right)


def bitwise_xor(left: Underscore, right: Underscore):
    """
    Perform bitwise XOR operation on two integer values.

    Parameters
    ----------
    left
        The left integer operand.
    right
        The right integer operand.

    Returns
    -------
    The result of bitwise XOR operation.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class DataEncryption:
    ...     id: str
    ...     plaintext: int
    ...     encryption_key: int
    ...     ciphertext: int = F.bitwise_xor(_.plaintext, _.encryption_key)
    """
    return UnderscoreFunction("bitwise_xor", left, right)


def bitwise_left_shift(value: Underscore, shift: Underscore):
    """
    Perform left bit shift operation on an integer value.

    Parameters
    ----------
    value
        The integer value to shift.
    shift
        The number of positions to shift left.

    Returns
    -------
    The result of left shift operation.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class BinaryOperations:
    ...     id: str
    ...     base_value: int
    ...     shift_amount: int
    ...     shifted_value: int = F.bitwise_left_shift(_.base_value, _.shift_amount)
    """
    return UnderscoreFunction("bitwise_left_shift", value, shift)


def bitwise_right_shift(value: Underscore, shift: Underscore):
    """
    Perform logical right bit shift operation on an integer value.

    Parameters
    ----------
    value
        The integer value to shift.
    shift
        The number of positions to shift right.

    Returns
    -------
    The result of logical right shift operation.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class BinaryOperations:
    ...     id: str
    ...     base_value: int
    ...     shift_amount: int
    ...     shifted_value: int = F.bitwise_right_shift(_.base_value, _.shift_amount)
    """
    return UnderscoreFunction("bitwise_right_shift", value, shift)


########################################################################################################################
# Array Functions                                                                                                     #
########################################################################################################################


def array_cum_sum(array: Underscore):
    """
    Calculate cumulative sum of array elements.

    Parameters
    ----------
    array
        The numeric array to calculate cumulative sum for.

    Returns
    -------
    Array where each element is the sum of all preceding elements including itself.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class MetricsAnalysis:
    ...     id: str
    ...     daily_revenues: list[float]
    ...     cumulative_revenues: list[float] = F.array_cum_sum(_.daily_revenues)
    """
    return UnderscoreFunction("array_cum_sum", array)


def array_duplicates(array: Underscore):
    """
    Returns duplicate elements in the array.

    Parameters
    ----------
    array
        The array to find duplicates in.

    Returns
    -------
    Array containing all duplicate elements.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class CustomerAnalysis:
    ...     id: str
    ...     purchase_categories: list[str]
    ...     repeat_categories: list[str] = F.array_duplicates(_.purchase_categories)
    """
    return UnderscoreFunction("array_duplicates", array)


def array_except(left_array: Underscore, right_array: Underscore):
    """
    Returns elements in left array that are not in right array.

    Parameters
    ----------
    left_array
        The array to subtract from.
    right_array
        The array containing elements to remove.

    Returns
    -------
    Array containing elements from left_array not present in right_array.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class FeatureComparison:
    ...     id: str
    ...     all_features: list[str]
    ...     active_features: list[str]
    ...     disabled_features: list[str] = F.array_except(_.all_features, _.active_features)
    """
    return UnderscoreFunction("array_except", left_array, right_array)


def array_has_duplicates(array: Underscore):
    """
    Checks if the array contains duplicate elements.

    Parameters
    ----------
    array
        The array to check for duplicates.

    Returns
    -------
    True if the array contains duplicates, False otherwise.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class DataQuality:
    ...     id: str
    ...     user_ids: list[int]
    ...     has_duplicate_users: bool = F.array_has_duplicates(_.user_ids)
    """
    return UnderscoreFunction("array_has_duplicates", array)


def array_intersect(left_array: Underscore, right_array: Underscore):
    """
    Returns common elements between two arrays.

    Parameters
    ----------
    left_array
        The first array.
    right_array
        The second array.

    Returns
    -------
    Array containing elements present in both arrays.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class CustomerSegmentation:
    ...     id: str
    ...     current_interests: list[str]
    ...     past_purchases: list[str]
    ...     relevant_interests: list[str] = F.array_intersect(_.current_interests, _.past_purchases)
    """
    return UnderscoreFunction("array_intersect", left_array, right_array)


def array_normalize(array: Underscore, p: Underscore | float | None = None):
    """
    Calculate the p-norm of the array. For instance:
    - for l1 normalization, set p=1.0
    - for l2 normalization, set p=2.0 (default)

    Parameters
    ----------
    array
        The numeric array to normalize.

    Returns
    -------
    Array where each element is divided by the sum of the of the absolute
    value of all elements raised to the power of p:
    ||x||ₚ = ( |x₁|ᵖ + |x₂|ᵖ + ... + |xₙ|ᵖ )¹/ᵖ

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class ProbabilityModel:
    ...     id: str
    ...     raw_scores: list[float]
    ...     probabilities: list[float] = F.array_normalize(_.raw_scores)
    """
    return UnderscoreFunction("array_normalize", array, 2.0 if p is None else p)


def scale_vector(array: Underscore, p: Underscore | float):
    """
    Scales the input vector by the amount p.

    Parameters
    ----------
    array
        The input vector
    p
        The factor by which to scale

    Returns
    -------
    Array where each element is multiplied by p.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class ProbabilityModel:
    ...     id: str
    ...     embedding: Vector[3]
    ...     scale: float
    ...     probabilities: Vector[3] = F.scale_vector(_.embedding, _.scale)
    """
    return UnderscoreFunction("scale_vector", array, p)


def array_add(array1: Underscore, array2: Underscore):
    """
    Element-wise addition of two vectors.

    Parameters
    ----------
    array1
        The first input vector
    array2
        The second input vector

    Returns
    -------
    Array where each element is the sum of corresponding elements from array1 and array2.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class VectorModel:
    ...     id: str
    ...     vec1: Vector[3]
    ...     vec2: Vector[3]
    ...     sum_vec: Vector[3] = F.array_add(_.vec1, _.vec2)
    """
    return UnderscoreFunction("array_add", array1, array2)


def array_position(array: Underscore, element: Underscore):
    """
    Find the position of an element in the array (1-based indexing).

    Parameters
    ----------
    array
        The array to search in.
    element
        The element to find.

    Returns
    -------
    1-based position of the element, or 0 if not found.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class RankingAnalysis:
    ...     id: str
    ...     ranked_products: list[str]
    ...     target_product: str
    ...     product_rank: int = F.array_position(_.ranked_products, _.target_product)
    """
    return UnderscoreFunction("array_position", array, element)


def array_remove(array: Underscore, element: Underscore):
    """
    Remove all occurrences of an element from the array.

    Parameters
    ----------
    array
        The array to remove elements from.
    element
        The element to remove.

    Returns
    -------
    Array with all occurrences of element removed.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class DataCleaning:
    ...     id: str
    ...     transaction_types: list[str]
    ...     filtered_types: list[str] = F.array_remove(_.transaction_types, "test")
    """
    return UnderscoreFunction("array_remove", array, element)


def arrays_overlap(left_array: Underscore, right_array: Underscore):
    """
    Check if two arrays have common elements.

    Parameters
    ----------
    left_array
        The first array.
    right_array
        The second array.

    Returns
    -------
    True if arrays have at least one common element, False otherwise.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class UserCompatibility:
    ...     id: str
    ...     user_interests: list[str]
    ...     recommended_interests: list[str]
    ...     has_overlap: bool = F.arrays_overlap(_.user_interests, _.recommended_interests)
    """
    return UnderscoreFunction("arrays_overlap", left_array, right_array)


def flatten(array: Underscore):
    """
    Flatten nested arrays into a single-level array.

    Parameters
    ----------
    array
        The nested array to flatten.

    Returns
    -------
    Single-level array containing all elements from nested arrays.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class DataProcessing:
    ...     id: str
    ...     nested_categories: list[list[str]]
    ...     all_categories: list[str] = F.flatten(_.nested_categories)
    """
    return UnderscoreFunction("flatten", array)


def remove_nulls(array: Underscore):
    """
    Remove all null values from the array.

    Parameters
    ----------
    array
        The array to remove nulls from.

    Returns
    -------
    Array with all null values removed.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class DataCleaning:
    ...     id: str
    ...     raw_scores: list[float | None]
    ...     clean_scores: list[float] = F.remove_nulls(_.raw_scores)
    """
    return UnderscoreFunction("remove_nulls", array)


def sequence(start: Underscore | int, stop: Underscore | int, step: Underscore | int = 1):
    """
    Generate a sequence of integers.

    Parameters
    ----------
    start
        The starting value (inclusive).
    stop
        The ending value (inclusive).
    step
        The increment between values (default: 1).

    Returns
    -------
    Array of integers from start to stop.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class IndexGeneration:
    ...     id: str
    ...     batch_size: int
    ...     indices: list[int] = F.sequence(1, _.batch_size)
    """
    if step == 1:
        return UnderscoreFunction("sequence", start, stop)
    return UnderscoreFunction("sequence", start, stop, step)


def shuffle(array: Underscore):
    """
    Randomly shuffle array elements.

    Parameters
    ----------
    array
        The array to shuffle.

    Returns
    -------
    Array with elements in random order.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import _, features
    >>> @features
    ... class RecommendationSystem:
    ...     id: str
    ...     product_list: list[str]
    ...     shuffled_recommendations: list[str] = F.shuffle(_.product_list)
    """
    return UnderscoreFunction("shuffle", array)


########################################################################################################################
# Catalog Functions                                                                                                    #
########################################################################################################################


def catalog_call(qualified_name: str, *args: Any, output_type: "pa.DataType | None" = None, **kwargs: Any):
    """Call a function registered in the active chalkdf Catalog, or invoke a
    model/resolver by fully-qualified name when an explicit ``output_type`` is
    provided.

    Parameters
    ----------
    qualified_name
        Dotted name like "ServiceName.method_name" matching a function
        registered via ``Catalog.register()``, or a resolver/model FQN when
        ``output_type`` is supplied.
    *args
        Column expressions (underscore expressions) passed as positional
        inputs. Order matters: for a model call the arguments must match the
        order of the model's ``input_schema``.
    output_type
        Optional PyArrow data type for the return value.  When provided, the
        local catalog lookup is skipped — useful for model-registry and
        resolver FQNs that are only resolvable server-side.

    Notes
    -----
    ``F.catalog_call`` does not call the model when the Python line runs — it
    builds an ``UnderscoreFunction`` *describing* the call. Chalk then compiles
    that description into the feature plan and the engine evaluates it (at
    ``chalk apply`` / ``chalk query``). The actual model lives server-side
    (resolved via the model endpoint config), so there is nothing to run eagerly
    in Python; it only works where Chalk *compiles* the expression.

    Valid (compiled) contexts:

    * a feature-class attribute (``y: float = F.catalog_call(...)``),
    * a ``chalkdf.DataFrame`` (``.with_columns(...)`` / ``.project(...)``),
    * an ``@online(static=True)`` resolver, and
    * a chalksql resolver (``catalog_call('model.<sg>', ...)``).

    It is **not** supported inside a regular (eager) ``@online`` resolver, which
    runs as ordinary Python and must ``return`` a concrete value. There the call
    just yields an unevaluated ``UnderscoreFunction``:

    * returning it directly raises
      ``TypeError: ... not 'UnderscoreFunction'`` (the result can't be coerced to
      the feature's type), and
    * placing it in ``df.with_columns(...)`` raises
      ``NotImplementedError: Unrecognized underscore expression``.

    The difference is what the resolver returns: an eager ``@online`` resolver
    returns the *value*, while a feature expression or ``@online(static=True)``
    resolver returns a *description* that Chalk compiles and the engine runs.

    Examples
    --------
    **As a feature expression (recommended).** Call a model deployed to a
    scaling group as a feature. No local catalog needed, and the output type
    comes from the deployed model, so ``output_type`` is omitted.

    >>> import chalk.functions as F
    >>> from chalk.features import features, _
    >>> @features
    ... class MyModel:
    ...     id: int
    ...     x_1: float
    ...     x_2: float
    ...     y: float = F.catalog_call("model.my-model-sg", _.x_1, _.x_2)

    **In an ``@online(static=True)`` resolver.** Use this when you want a
    resolver-shaped definition with an explicit input signature (for example
    when there are many inputs). A static resolver is symbolically compiled, so
    returning a ``DataFrame`` expression is the contract — unlike an eager
    ``@online`` resolver, which would fail.

    >>> from chalk import online, DataFrame
    >>> from chalk.features import _
    >>> @online(static=True)
    ... def score_my_model(
    ...     df: DataFrame[MyModel.id, MyModel.x_1, MyModel.x_2],
    ... ) -> DataFrame[MyModel.id, MyModel.y]:
    ...     return df.with_columns(
    ...         {str(MyModel.y): F.catalog_call("model.my-model-sg", _.x_1, _.x_2)}
    ...     ).select(str(MyModel.id), str(MyModel.y))

    **From a ``chalkdf.DataFrame``.** Call a function registered in a local
    ``chalkdf`` Catalog. Note ``df`` here is a ``chalkdf.DataFrame`` (the
    compiled chalkdf API), not the ``DataFrame`` you receive inside an eager
    ``@online`` resolver.

    >>> from chalkdf import Catalog, DataFrame
    >>> c = Catalog.local_catalog()
    >>> c.register("Tour", "get_known_for", tour_svc, output_type=pa.string())
    >>> df: DataFrame = ...
    >>> df = df.with_columns({"known_for": F.catalog_call("Tour.get_known_for", _.city)})

    Supply an explicit ``output_type`` to reference a name that only resolves
    server-side, which skips the local catalog lookup:

    >>> df = df.with_columns({"pred": F.catalog_call("my_model.predict", _.feat, output_type=pa.float64())})
    """
    if output_type is not None:
        kwargs["output_type"] = output_type
    return UnderscoreFunction("catalog_call", qualified_name, *args, **kwargs)


def catalog_call_async(qualified_name: str, *args: Any, output_type: "pa.DataType | None" = None, **kwargs: Any):
    """Like :func:`catalog_call`, but the engine enqueues the call and awaits the
    result asynchronously, unlocking long-horizon or heavier model inference.

    Parameters
    ----------
    qualified_name
        Same as :func:`catalog_call`.
    *args
        Same as :func:`catalog_call`.
    output_type
        Same as :func:`catalog_call`.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from chalk.features import features, _
    >>> @features
    ... class MyModel:
    ...     id: int
    ...     x_1: float
    ...     x_2: float
    ...     y: float = F.catalog_call_async("model.my-model-sg", _.x_1, _.x_2)
    """
    if output_type is not None:
        kwargs["output_type"] = output_type
    return UnderscoreFunction("catalog_call_async", qualified_name, *args, **kwargs)


def call_resolver(resolver_fqn: str, output_type: "pa.DataType", *args: Any):
    """Call another resolver as a blocking expression inside a static resolver.

    Parameters
    ----------
    resolver_fqn
        Fully qualified name of the resolver to call.
    output_type
        The PyArrow data type of the resolver's output.
    *args
        Column expressions (underscore expressions) to pass as inputs.

    Examples
    --------
    >>> import chalk.functions as F
    >>> import pyarrow as pa
    >>> from chalk.features import _
    >>> @online(static=True)
    ... def my_resolver(df: FeaturesDataFrame[User.id, User.a, User.b]) -> FeaturesDataFrame[User.id, User.c]:
    ...     return df.with_columns({str(User.c): F.call_resolver("my.add_resolver", pa.int64(), _.a, _.b)})
    """
    return UnderscoreFunction("call_resolver", resolver_fqn, output_type, *args)


def get_server_context(name: ServerContextVariable):
    """Read a server-side context variable.

    Server-side context variables are computed once per deployment (out of band
    from any individual query or stream message) and made available to
    resolvers. The built-in :data:`chalk.ACTIVE_MODEL_VERSIONS` resolves to the
    list of ``(model_name, model_version)`` pairs that were active when the
    deployment was applied — useful, for example, to stamp streamed interactions
    with the models live at processing time without an API call per message.

    The value is inlined at graph-build time, so it reflects the deployment's
    snapshot (it updates on the next apply, not continuously).

    Parameters
    ----------
    name
        A :class:`~chalk.context.ServerContextVariable` identifying the value to
        read (e.g. :data:`chalk.ACTIVE_MODEL_VERSIONS`). Passing a typed handle
        rather than a bare string lets Chalk enforce that the variable — and its
        provider metadata — has been registered.

    Examples
    --------
    >>> import chalk.functions as F
    >>> from dataclasses import dataclass
    >>> from chalk import ACTIVE_MODEL_VERSIONS
    >>> from chalk.features import features
    >>> @dataclass
    ... class ModelVersion:
    ...     model_name: str
    ...     model_version: int
    >>> @features
    ... class Interaction:
    ...     id: str
    ...     active_model_versions: list[ModelVersion] = F.get_server_context(ACTIVE_MODEL_VERSIONS)
    """
    # Runtime guard against callers passing a bare string (or anything else);
    # pyright knows the annotation already excludes that, hence the suppression.
    if not isinstance(name, ServerContextVariable):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise ValueError(
            f"The `get_server_context()` function expects a `ServerContextVariable` value, got `{type(name)}`"
        )
    return UnderscoreFunction("get_server_context", name.context_variable_name)


__all__ = (
    "call_resolver",
    "catalog_call",
    "catalog_call_async",
    "DayOfWeek",
    "Frame",
    "Then",
    "When",
    "WindowSpec",
    "abs",
    "acos",
    "array_agg",
    "array_adjacent_difference",
    "get_server_context",
    "array_add",
    "array_average",
    "array_count_value",
    "array_cum_sum",
    "array_distinct",
    "array_duplicates",
    "array_except",
    "array_filter",
    "array_has_duplicates",
    "array_intersect",
    "array_join",
    "array_max",
    "array_median",
    "array_min",
    "array_mode",
    "array_normalize",
    "array_position",
    "array_remove",
    "array_sample_stddev",
    "array_sort",
    "array_stddev",
    "array_sum",
    "arrays_overlap",
    "asin",
    "avro_deserialize",
    "bankers_round",
    "bedrock_embed",
    "bedrock_predict",
    "between",
    "bitwise_and",
    "bitwise_arithmetic_shift_right",
    "bitwise_left_shift",
    "bitwise_not",
    "bitwise_or",
    "bitwise_right_shift",
    "bitwise_xor",
    "bytes_to_string",
    "cardinality",
    "cast",
    "ceil",
    "centered",
    "chr",
    "clamp",
    "coalesce",
    "contains",
    "cos",
    "cosine_similarity",
    "dot_product",
    "cum_count",
    "cum_max",
    "cum_mean",
    "cum_min",
    "cum_prod",
    "cum_sum",
    "cume_dist",
    "cumulative",
    "current_bucket_end",
    "current_bucket_start",
    "date_trunc",
    "day",
    "day_of_month",
    "day_of_week",
    "day_of_year",
    "distinct_from",
    "e",
    "element_at",
    "ends_with",
    "exp",
    "fetch_file",
    "fetch_file_raw",
    "flatten",
    "floor",
    "format_datetime",
    "from_base",
    "from_big_endian_32",
    "from_big_endian_64",
    "from_iso8601_timestamp",
    "from_unix_milliseconds",
    "from_unix_seconds",
    "greatest",
    "gunzip",
    "from_snappy",
    "to_snappy",
    "haversine",
    "head",
    "hour_of_day",
    "http_delete",
    "http_get",
    "http_post",
    "http_put",
    "http_request",
    "h3_lat_lon_to_cell",
    "h3_cell_to_lat_lon",
    "st_point",
    "st_polygon",
    "st_geometryfromtext",
    "st_linefromtext",
    "st_linestring",
    "st_multipoint",
    "geometry_from_geojson",
    "st_astext",
    "geometry_as_geojson",
    "st_contains",
    "st_crosses",
    "st_disjoint",
    "st_equals",
    "st_intersects",
    "st_overlaps",
    "st_touches",
    "st_within",
    "st_relate",
    "st_boundary",
    "st_difference",
    "st_intersection",
    "st_symdifference",
    "st_union",
    "st_envelopeaspts",
    "st_isvalid",
    "st_issimple",
    "st_isclosed",
    "st_isempty",
    "st_isring",
    "st_area",
    "st_length",
    "st_distance",
    "st_x",
    "st_y",
    "st_xmin",
    "st_xmax",
    "st_ymin",
    "st_ymax",
    "st_geometrytype",
    "st_numgeometries",
    "st_numinteriorring",
    "st_numpoints",
    "st_dimension",
    "st_centroid",
    "st_convexhull",
    "st_exteriorring",
    "st_envelope",
    "st_startpoint",
    "st_endpoint",
    "st_pointn",
    "st_geometryn",
    "st_interiorringn",
    "st_buffer",
    "st_points",
    "st_interiorrings",
    "st_geometries",
    "geometry_nearest_points",
    "if_then_else",
    "inference",
    "is_in",
    "is_leap_year",
    "is_month_end",
    "is_not_null",
    "is_null",
    "is_us_federal_holiday",
    "jaccard_similarity",
    "jaro_winkler_distance",
    "jinja",
    "json_extract_array",
    "json_value",
    "json_value_strict",
    "jsonify",
    "json_parse",
    "json_format",
    "json_stringify",
    "kms_decrypt",
    "kms_envelope_decrypt",
    "last_day_of_month",
    "least",
    "length",
    "levenshtein_distance",
    "like",
    "ln",
    "log2",
    "log10",
    "longest_common_subsequence",
    "lower",
    "lpad",
    "ltrim",
    "map_dict",
    "map_get",
    "map_keys",
    "map_values",
    "max",
    "max_by",
    "max_by_n",
    "sort_order",
    "md5",
    "min",
    "minijinja",
    "min_by",
    "min_by_n",
    "mod",
    "month_of_year",
    "normal_cdf",
    "ntile",
    "nth_bucket_end",
    "nth_bucket_start",
    "onnx_run",
    "openai_complete",
    "openai_embed",
    "ai_classify",
    "chalk_encoder",
    "over",
    "parse_datetime",
    "partial_ratio",
    "percent_rank",
    "pi",
    "power",
    "prompt_jev",
    "decision_complete",
    "proto_enum_value_to_name",
    "proto_timestamp_to_datetime",
    "proto_deserialize",
    "proto_serialize",
    "quarter",
    "radians",
    "rand",
    "random",
    "rank",
    "read_secret",
    "recover",
    "remove_nulls",
    "regexp_extract",
    "regexp_extract_all",
    "regexp_like",
    "regexp_replace",
    "regexp_split",
    "replace",
    "reverse",
    "round",
    "row_number",
    "rows_between",
    "rpad",
    "rtrim",
    "safe_divide",
    "sagemaker_predict",
    "secure_random",
    "sequence",
    "sequence_matcher_ratio",
    "set_agg",
    "set_union",
    "cpc_sketch",
    "cpc_sketch_of",
    "cpc_union",
    "cpc_cardinality",
    "shift",
    "shuffle",
    "sha1",
    "sha256",
    "sha512",
    "sigmoid",
    "sin",
    "sklearn_decision_tree_classifier",
    "sklearn_decision_tree_regressor",
    "sklearn_gradient_boosting_regressor",
    "sklearn_logistic_regression",
    "sklearn_random_forest_classifier",
    "sklearn_random_forest_regressor",
    "slice",
    "split",
    "split_part",
    "spooky_hash_v2_32",
    "spooky_hash_v2_64",
    "sqrt",
    "starts_with",
    "string_to_bytes",
    "strpos",
    "strrpos",
    "struct_pack",
    "str_contains",
    "str_slice",
    "substr",
    "to_base",
    "to_iso8601",
    "token_set_ratio",
    "token_sort_ratio",
    "total_seconds",
    "trailing",
    "trim",
    "unidecode_normalize",
    "unidecode_to_ascii",
    "unix_milliseconds",
    "unix_seconds",
    "upper",
    "url_extract_host",
    "url_extract_path",
    "url_extract_protocol",
    "vertex_predict",
    "week_of_year",
    "when",
    "whole_partition",
    "width_bucket",
    "window",
    "word_stem",
    "xgboost_regressor",
    "year",
    "zip_with",
    "scale_vector",
)
