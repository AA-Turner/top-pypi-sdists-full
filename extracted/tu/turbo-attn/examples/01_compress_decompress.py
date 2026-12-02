"""Demonstrate CPU tensor compression, decompression, and query rotation with TkvCodec."""

import torch

from tkv import TkvCodec


def main() -> None:
    torch.manual_seed(0)

    codec = TkvCodec(head_dim=128, bit_width=4)
    keys = torch.randn(8, 128)

    packed, norms = codec.compress_k(keys)
    print(f"input:  {tuple(keys.shape)}  fp32  ({keys.element_size() * keys.numel()} B)")
    print(
        f"packed: {tuple(packed.shape)}  {packed.dtype}  ({packed.element_size() * packed.numel()} B)"
    )
    print(f"norms:  {tuple(norms.shape)}  {norms.dtype}")

    reconstructed = codec.decompress_k(packed, norms)
    err = (reconstructed - keys).pow(2).mean().sqrt().item()
    print(f"\nfull decompress RMSE: {err:.4f}")

    # Pre-rotated attention path: skip the K-side rotation, fold it into Q.
    k_raw = codec.decompress_k_raw(packed, norms)
    q = torch.randn(1, 128)
    q_rot = codec.rotate_query(q, scale=1.0 / (128**0.5))

    # Logits computed in K's rotated space match logits in original space.
    direct = (q.float() / (128**0.5)) @ keys.float().T
    rotated = q_rot.float() @ k_raw.float().T
    print(f"pre-rotated max |Δ| vs direct: {(rotated - direct).abs().max().item():.5f}")


if __name__ == "__main__":
    main()
