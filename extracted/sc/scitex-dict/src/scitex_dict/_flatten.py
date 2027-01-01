#!/usr/bin/env python3
# -*- coding: utf-8 -*-


def flatten(nested_dict, parent_key="", sep="_"):
    """Recursively flatten a nested dict into a single-level dict.

    Keys are joined with ``sep`` (default ``"_"``). List / tuple values
    are indexed numerically with the same separator (``key_0``, ``key_1``, …).

    Parameters
    ----------
    nested_dict : dict
        The (possibly nested) dictionary to flatten.
    parent_key : str, optional
        Internal — used during recursion to accumulate the key prefix.
    sep : str, optional
        Separator between parent and child keys (default ``"_"``).

    Returns
    -------
    dict
        Single-level dictionary with joined keys.

    Raises
    ------
    ValueError
        If two values would get the same key, as in ``{"a": {"b": 1}, "a_b": 2}``.

    Example
    -------
    >>> flatten({"a": {"b": 1, "c": 2}})
    {'a_b': 1, 'a_c': 2}
    """
    items = []
    for key, value in nested_dict.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else key
        if isinstance(value, dict):
            items.extend(flatten(value, new_key, sep=sep).items())
        elif isinstance(value, (list, tuple)):
            for idx, item in enumerate(value):
                items.append((f"{new_key}{sep}{idx}", item))
        else:
            items.append((new_key, value))
    flat = {}
    for key, value in items:
        if key in flat:
            raise ValueError(
                f"two values would get the key {key!r}; choose another sep "
                "so that none of them is lost"
            )
        flat[key] = value
    return flat


# EOF
