"Supported GPU architectures for prefill kernels."

from __future__ import annotations

#: Major compute capabilities served: 8.x (Ampere, Ada), 9.x (Hopper), 10.x
#: (datacenter Blackwell) and 12.x (consumer Blackwell, incl. GB10 sm_121).
#: The kernels are SM80-class everywhere: ``mma.sync`` with ``cp.async`` /
#: ``ldmatrix`` fills and a 99 KB SMEM tile, all legal on every major here.
#: On 9.x / 10.x that is correct but not peak: no TMA / ``wgmma`` /
#: ``tcgen05`` mainloop is shipped, so compute-bound prefill runs at the
#: warp-MMA rate rather than the chip's warpgroup/TMEM peak.
SUPPORTED_PREFILL_MAJORS: tuple[int, ...] = (8, 9, 10, 12)


def prefill_arch_supported(major: int) -> bool:
    return major in SUPPORTED_PREFILL_MAJORS


def prefill_arch_refusal(
    capability: tuple[int, int] | int, what: str = "the Turbo prefill kernel"
) -> str:
    """The one message for an unsupported architecture."""
    major, minor = (capability, None) if isinstance(capability, int) else capability
    got = f"sm_{major}{minor}" if minor is not None else f"compute capability {major}.x"
    served = ", ".join(f"sm_{m}x" for m in SUPPORTED_PREFILL_MAJORS)
    return f"{what} supports only {served} (Ampere, Ada, Hopper and Blackwell GPUs); got {got}."
