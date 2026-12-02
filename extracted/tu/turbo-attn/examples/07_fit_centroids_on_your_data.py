"""Fit codebook centroids to sample K/V activations and reload them on CPU."""

import tempfile
from pathlib import Path

import torch

from tkv import OnlineCalibrator, TkvCodec

HEAD_DIM = 128
NUM_KV_HEADS = 2
BITS = 3


def activations(n: int, generator: torch.Generator) -> torch.Tensor:
    """Generate synthetic activations with varying per-token scales."""
    gaussian = torch.randn(n, NUM_KV_HEADS, HEAD_DIM, generator=generator)
    return gaussian * torch.exp(0.8 * torch.randn(n, NUM_KV_HEADS, 1, generator=generator))


def rmse(codec: TkvCodec, keys: torch.Tensor) -> float:
    packed, norms = codec.compress_k(keys)
    return (codec.decompress_k(packed, norms) - keys).pow(2).mean().sqrt().item()


def main() -> None:
    generator = torch.Generator().manual_seed(0)
    keys, values = activations(512, generator), activations(512, generator)
    held_out = activations(256, generator)

    codec = TkvCodec(head_dim=HEAD_DIM, bit_width=BITS)
    default_centroids = codec.k_centroids.clone()
    print(f"{BITS}-bit codec, {1 << BITS} centroids per side")
    print(f"default centroids: RMSE on held-out keys {rmse(codec, held_out):.4f}")

    calibrator = OnlineCalibrator(
        num_layers=1, num_kv_heads=NUM_KV_HEADS, head_dim=HEAD_DIM, bit_width=BITS
    )
    calibrator.collect_for_codec(0, keys, values, codec)
    k_centroids, k_boundaries, v_centroids, v_boundaries = calibrator.optimize(0)
    codec.k_centroids, codec.k_boundaries = k_centroids, k_boundaries
    codec.v_centroids, codec.v_boundaries = v_centroids, v_boundaries
    moved = (k_centroids - default_centroids).abs().max().item()
    print(f"fitted centroids:  RMSE on held-out keys {rmse(codec, held_out):.4f}")
    print(f"largest centroid moved by {moved:.4f}")

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "centroids.json"
        calibrator.save(path)
        print(f"saved {path.stat().st_size} bytes of JSON")
        fresh = TkvCodec(head_dim=HEAD_DIM, bit_width=BITS)
        applied = OnlineCalibrator.load_and_apply(path, {0: fresh}, torch.device("cpu"))

    assert applied, "no layer in the file matched the codec"
    same = all(
        torch.equal(a, b)
        for a, b in zip(codec.compress_k(held_out), fresh.compress_k(held_out), strict=True)
    )
    print(f"a codec loaded from the file encodes identically: {same}")
    assert same


if __name__ == "__main__":
    main()
