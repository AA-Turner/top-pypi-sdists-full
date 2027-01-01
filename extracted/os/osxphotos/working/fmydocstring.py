"""Simple decorator to treat docstrings as f-strings"""

import functools


def fmydocstring(func, globals=globals()):
    """Simple decorator to treat docstrings as f-strings"""
    func.__doc__ = (
        eval(f'f"""{func.__doc__}"""', globals) if func.__doc__ is not None else None
    )

    @functools.wraps(func)
    def func_wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return func_wrapper
