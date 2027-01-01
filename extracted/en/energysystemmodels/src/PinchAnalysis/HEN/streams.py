"""Courants procédé et utilités HEN (FR-14, Story 2.1).

Convention SI pragmatique (NFR-25) :
    - Températures en K (helpers °C ↔ K dans utils si besoin).
    - mcp en kW/K.
    - Coût utilité en USD/(kW·year) (devise documentée au niveau du Model).

Multi-utilités V2 (Amendement #005 D25) : plusieurs HotUtility / ColdUtility
distinguées par name.
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass, field

from .errors import HenMinlpError


class InvalidStreamError(HenMinlpError):
    """Courant mal formé (FR-14 AC-2) ou doublon de nom."""


def _validate_coordinates(
    name: str, coordinates: tuple[float, float, float] | None
) -> tuple[float, float, float] | None:
    """Normalise des coordonnées de site ``(x, y, z)`` en mètres (Story 2-7 AC-1).

    ``None`` = courant non localisé → aucun coût de canalisation ne lui est associé
    (comportement historique, backward compatible). Un triplet partiel ou non fini est
    une erreur de configuration, pas un cas dégradé.
    """
    if coordinates is None:
        return None
    try:
        xyz = tuple(float(v) for v in coordinates)
    except (TypeError, ValueError) as e:
        raise InvalidStreamError(
            f"{name!r} : coordonnées illisibles {coordinates!r} "
            "(attendu un triplet (x, y, z) en mètres)"
        ) from e
    if len(xyz) != 3:
        raise InvalidStreamError(f"{name!r} : 3 coordonnées attendues (x, y, z), reçu {len(xyz)}")
    if not all(math.isfinite(v) for v in xyz):
        raise InvalidStreamError(f"{name!r} : coordonnées non finies {coordinates!r}")
    return (xyz[0], xyz[1], xyz[2])


@dataclass(frozen=True)
class HotStream:
    """Courant chaud procédé (FR-14)."""

    name: str
    t_in: float  # K
    t_out: float  # K (cible)
    mcp: float  # kW/K
    h: float = 1.0  # coefficient d'échange kW/(m²·K)
    coordinates: tuple[float, float, float] | None = None
    """Position du piquage sur le site ``(x, y, z)`` en mètres (Story 2-7).

    ``None`` = courant non localisé : aucun coût de canalisation (comportement
    historique). Utilisé par :mod:`PinchAnalysis.HEN.layout` (distance L1).
    """

    @classmethod
    def create(
        cls,
        name: str,
        t_in: float,
        t_out: float,
        mcp: float | None,
        h: float = 1.0,
        coordinates: tuple[float, float, float] | None = None,
    ) -> HotStream:
        if mcp is None or mcp <= 0:
            raise InvalidStreamError(f"HotStream {name!r}: mcp must be > 0 (got {mcp})")
        if t_in <= t_out:
            raise InvalidStreamError(f"HotStream {name!r}: T_in ({t_in}) must be > T_out ({t_out})")
        if h <= 0:
            raise InvalidStreamError(f"HotStream {name!r}: h must be > 0")
        return cls(
            name=name,
            t_in=float(t_in),
            t_out=float(t_out),
            mcp=float(mcp),
            h=float(h),
            coordinates=_validate_coordinates(name, coordinates),
        )

    @property
    def heat_duty(self) -> float:
        """Q = mcp · (T_in - T_out), kW."""
        return self.mcp * (self.t_in - self.t_out)


@dataclass(frozen=True)
class ColdStream:
    """Courant froid procédé (FR-14)."""

    name: str
    t_in: float
    t_out: float
    mcp: float
    h: float = 1.0
    coordinates: tuple[float, float, float] | None = None
    """Position du piquage sur le site ``(x, y, z)`` en mètres (Story 2-7)."""

    @classmethod
    def create(
        cls,
        name: str,
        t_in: float,
        t_out: float,
        mcp: float | None,
        h: float = 1.0,
        coordinates: tuple[float, float, float] | None = None,
    ) -> ColdStream:
        if mcp is None or mcp <= 0:
            raise InvalidStreamError(f"ColdStream {name!r}: mcp must be > 0 (got {mcp})")
        if t_in >= t_out:
            raise InvalidStreamError(
                f"ColdStream {name!r}: T_in ({t_in}) must be < T_out ({t_out})"
            )
        if h <= 0:
            raise InvalidStreamError(f"ColdStream {name!r}: h must be > 0")
        return cls(
            name=name,
            t_in=float(t_in),
            t_out=float(t_out),
            mcp=float(mcp),
            h=float(h),
            coordinates=_validate_coordinates(name, coordinates),
        )

    @property
    def heat_duty(self) -> float:
        return self.mcp * (self.t_out - self.t_in)


@dataclass(frozen=True)
class HotUtility:
    """Utilité chaude (vapeur, etc.) — FR-14, multi-utilités V2 D25."""

    name: str
    t_in: float
    t_out: float
    unit_cost: float = 0.0  # USD/(kW·year)
    h: float = 1.0
    coordinates: tuple[float, float, float] | None = None
    """Position du collecteur de l'utilité ``(x, y, z)`` en mètres (Story 2-7).

    Sans position, le collecteur est supposé de zone : la longueur de raccordement est
    alors ``PipingCostParams.utility_header_bonus_m``.
    """

    @classmethod
    def create(
        cls,
        name: str,
        t_in: float,
        t_out: float,
        unit_cost: float = 0.0,
        h: float = 1.0,
        coordinates: tuple[float, float, float] | None = None,
    ) -> HotUtility:
        # T_in == T_out autorisé : utilité à phase change (vapeur condensante)
        if t_in < t_out:
            raise InvalidStreamError(
                f"HotUtility {name!r}: T_in ({t_in}) must be >= T_out ({t_out})"
            )
        return cls(
            name=name,
            t_in=float(t_in),
            t_out=float(t_out),
            unit_cost=float(unit_cost),
            h=float(h),
            coordinates=_validate_coordinates(name, coordinates),
        )


@dataclass(frozen=True)
class ColdUtility:
    """Utilité froide (CW, AC, etc.) — FR-14, multi-utilités V2 D25."""

    name: str
    t_in: float
    t_out: float
    unit_cost: float = 0.0
    h: float = 1.0
    coordinates: tuple[float, float, float] | None = None
    """Position du collecteur de l'utilité ``(x, y, z)`` en mètres (Story 2-7)."""

    @classmethod
    def create(
        cls,
        name: str,
        t_in: float,
        t_out: float,
        unit_cost: float = 0.0,
        h: float = 1.0,
        coordinates: tuple[float, float, float] | None = None,
    ) -> ColdUtility:
        # T_in == T_out autorisé : utilité à phase change (refrigerant evaporant)
        if t_in > t_out:
            raise InvalidStreamError(
                f"ColdUtility {name!r}: T_in ({t_in}) must be <= T_out ({t_out})"
            )
        return cls(
            name=name,
            t_in=float(t_in),
            t_out=float(t_out),
            unit_cost=float(unit_cost),
            h=float(h),
            coordinates=_validate_coordinates(name, coordinates),
        )


@dataclass
class StreamRegistry:
    """Registry ordonné de tous les courants et utilités d'un Model HEN."""

    _hot_streams: dict[str, HotStream] = field(default_factory=dict)
    _cold_streams: dict[str, ColdStream] = field(default_factory=dict)
    _hot_utilities: dict[str, HotUtility] = field(default_factory=dict)
    _cold_utilities: dict[str, ColdUtility] = field(default_factory=dict)

    def add_hot_stream(self, s: HotStream) -> None:
        if s.name in self._hot_streams or s.name in self._cold_streams:
            raise InvalidStreamError(f"Stream {s.name!r} already declared")
        self._hot_streams[s.name] = s

    def add_cold_stream(self, s: ColdStream) -> None:
        if s.name in self._cold_streams or s.name in self._hot_streams:
            raise InvalidStreamError(f"Stream {s.name!r} already declared")
        self._cold_streams[s.name] = s

    def add_hot_utility(self, u: HotUtility) -> None:
        if u.name in self._hot_utilities:
            raise InvalidStreamError(f"HotUtility {u.name!r} already declared")
        self._hot_utilities[u.name] = u

    def add_cold_utility(self, u: ColdUtility) -> None:
        if u.name in self._cold_utilities:
            raise InvalidStreamError(f"ColdUtility {u.name!r} already declared")
        self._cold_utilities[u.name] = u

    @property
    def hot_streams(self) -> list[HotStream]:
        return list(self._hot_streams.values())

    @property
    def cold_streams(self) -> list[ColdStream]:
        return list(self._cold_streams.values())

    @property
    def hot_utilities(self) -> list[HotUtility]:
        return list(self._hot_utilities.values())

    @property
    def cold_utilities(self) -> list[ColdUtility]:
        return list(self._cold_utilities.values())

    def is_hen(self) -> bool:
        """True si au moins un HotStream ou ColdStream (utilisé par selector ARC-D27)."""
        return bool(self._hot_streams) or bool(self._cold_streams)

    def __iter__(self) -> Iterator[HotStream | ColdStream | HotUtility | ColdUtility]:
        yield from self._hot_streams.values()
        yield from self._cold_streams.values()
        yield from self._hot_utilities.values()
        yield from self._cold_utilities.values()
