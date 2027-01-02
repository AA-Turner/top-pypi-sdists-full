#!./env/bin/python3
# -*- coding: utf-8 -*-


def mask_api(api_key, n=4):
    """Mask an API key for secure display.

    Parameters
    ----------
    api_key : str
        The API key to mask.
    n : int, optional
        The most characters to show at each end. Default is 4.

    Returns
    -------
    str
        The first and last characters around ``****``. Both ends together are
        at most a quarter of the key. A key of fewer than 16 characters, or
        ``n`` below 1, gives ``****`` alone.

    Examples
    --------
    >>> mask_api("abcdefghijklmnopqrstuvwxyz012345")
    'abcd****2345'
    >>> mask_api("abcdefghijklmnopqrstuvwxyz012345", n=2)
    'ab****45'
    >>> mask_api("abcdefghijklmnop")
    'ab****op'
    >>> mask_api("abcdef")
    '****'
    """
    shown = min(n, len(api_key) // 8)
    if shown < 1 or len(api_key) < 16:
        return "****"
    return f"{api_key[:shown]}****{api_key[-shown:]}"
