"""Demonstrate configuration parsing and error handling on CPU."""

import os

from tkv import TKV_FLAGS, TkvCodec, TkvConfigError, TkvError, tkv_flags
from tkv.config import diagnose_unknown_tkv_envs, format_unknown_tkv_envs, parse_tkv_bits


def main() -> None:
    flags = tkv_flags()
    print(f"{len(TKV_FLAGS)} flags are declared; `tkv config --doc` documents each one")
    print(f"unset, flags.bits = {flags.bits!r} (unset serves the 4-bit default)")

    os.environ["TKV_BITS"] = "k4v5"
    print(f"TKV_BITS=k4v5 -> {parse_tkv_bits(os.environ['TKV_BITS'])}")
    assert tkv_flags().bits == "k4v5"

    os.environ["TKV_BITS"] = "banana"
    try:
        tkv_flags()
    except TkvConfigError as error:
        print(f"TKV_BITS=banana -> TkvConfigError: {error}")
    finally:
        del os.environ["TKV_BITS"]

    os.environ["TKV_BTS"] = "4"
    try:
        print(f"typo -> {format_unknown_tkv_envs(diagnose_unknown_tkv_envs())}")
    finally:
        del os.environ["TKV_BTS"]

    try:
        TkvCodec(head_dim=128, bit_width=9)
    except TkvError as error:
        print(f"TkvCodec(bit_width=9) -> {type(error).__name__}: {error}")
        assert isinstance(error, ValueError)


if __name__ == "__main__":
    main()
