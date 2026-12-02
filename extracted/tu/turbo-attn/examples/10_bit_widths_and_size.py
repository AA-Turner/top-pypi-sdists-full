"""Demonstrate TkvCodec bit-width compression and reconstruction error on CPU."""

import torch

from tkv import TkvCodec


def main() -> None:
    keys = torch.randn(256, 128, generator=torch.manual_seed(0))
    print("bits  ratio vs bf16  relative error")
    for bits in range(2, 9):
        codec = TkvCodec(head_dim=128, bit_width=bits)
        packed, norms = codec.compress_k(keys)
        error = ((codec.decompress_k(packed, norms) - keys).norm() / keys.norm()).item()
        print(f"{bits:>4}  {codec.compression_ratio:>12.2f}x  {error:>14.4f}")


if __name__ == "__main__":
    main()
