# -*- coding: utf-8 -*-
"""Catalogue de prix de ligne par diamètre et mode de pose (boucle de correction C8,
13/12/2026), à passer à ``PipingCostParams.dn_cost_table`` (ou ``build_layout(...,
dn_cost_table=...)``).

Un mode n'a de prix que s'il a une SOURCE DÉTENUE (invariant n°1) :

=================  ==========================================================  ========
Mode               Source                                                      Prix
=================  ==========================================================  ========
``rack_existant``  Peters & Timmerhaus 1991, ch. 11, éq. (38) et p. 365 :      USD janv.
                   acier posé, raccords et pose compris (F = 1,4), SANS         1990
                   structure neuve : la ligne s'appuie sur des supports
                   existants
``aerien_neuf``    aucune source détenue (rack ou supports neufs)              refusé
``enterre_gc``     aucune source détenue. Candidat : Persson et al. 2019,      refusé
                   *Energy* 176, 604-622, éq. (5) (réseaux de chaleur,
                   tranchée) — article non détenu, valeurs non vérifiées ici
=================  ==========================================================  ========

Un mode refusé lève `UnsourcedLinePriceError`, sauf si l'appelant fournit sa table
(``user_table`` : devis, bordereau du site). ``cost_index_ratio`` (indice de l'année
visée / indice de l'année de la source, ex. CEPCI) actualise les prix : aucune valeur
par défaut, l'année de la source est rendue avec la table.

Limites écrites : Peters ne compte ni le calorifuge (15 à 25 % du coût posé selon le
même ouvrage, p. 174), ni les supports neufs, ni le génie civil ; sa loi est celle des
conditions « ordinaires » d'une usine chimique américaine de 1990.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from ThermodynamicCycles.References import cite

from .errors import HenMinlpError

__all__ = ["LINE_LAYING_MODES", "LinePriceTable", "UnsourcedLinePriceError", "line_price_table",
           "peters_1991_installed_pipe_usd_per_m"]

LINE_LAYING_MODES = ("rack_existant", "aerien_neuf", "enterre_gc")

# Peters & Timmerhaus 1991, p. 365 (« ordinary industrial conditions »)
_PETERS_X_USD_PER_FT = 0.74   # acier, diamètre 1 in, prix d'achat
_PETERS_F = 1.4               # raccords et pose / prix d'achat
_FT_M = 0.3048                # 1 ft = 0,3048 m (définition)
_IN_MM = 25.4                 # 1 in = 25,4 mm (définition)

DEFAULT_DIAMETERS_MM = (25.0, 50.0, 80.0, 100.0, 150.0, 200.0, 250.0, 300.0)
"""Grille de diamètres INTÉRIEURS de calcul [mm] : la loi de Peters est continue en Di,
la grille n'est pas une série normalisée (à remplacer par les diamètres du site)."""


class UnsourcedLinePriceError(HenMinlpError, ValueError):
    """Mode de pose sans source détenue et sans table fournie par l'appelant."""


@dataclass(frozen=True)
class LinePriceTable:
    mode: str
    dn_cost_table: dict[float, float]
    """``{diamètre intérieur [mm]: prix posé [USD/m]}``, prêt pour ``dn_cost_table``."""
    price_basis: str
    source: str
    notes: tuple[str, ...] = field(default_factory=tuple)


def peters_1991_installed_pipe_usd_per_m(di_mm: float) -> float:
    """Prix POSÉ d'une tuyauterie acier [USD/m, janvier 1990] : (1 + F)·X·Di^n
    (Peters & Timmerhaus 1991, éq. 38 sans KF, p. 363 ; X, F p. 365 ; n = 1,5 si
    Di >= 1 in, 1,0 sinon, p. 364)."""
    if not di_mm > 0:
        raise ValueError("peters_1991_installed_pipe_usd_per_m : diamètre > 0")
    d_in = di_mm / _IN_MM
    n = 1.5 if d_in >= 1.0 else 1.0
    return (1.0 + _PETERS_F) * _PETERS_X_USD_PER_FT * d_in ** n / _FT_M


def line_price_table(
    mode: str = "rack_existant",
    diameters_mm: tuple[float, ...] = DEFAULT_DIAMETERS_MM,
    *,
    cost_index_ratio: float | None = None,
    user_table: Mapping[float, float] | None = None,
    user_source: str = "",
) -> LinePriceTable:
    """Table de prix posé par diamètre pour un mode de pose.

    Exemple ::

        >>> t = HEN.line_price_table("rack_existant", (25.4, 101.6))
        >>> round(t.dn_cost_table[101.6], 2)      # 4 in : 2,4 × 0,74 × 4^1,5 $/ft
        46.61
        >>> HEN.build_layout(case, positions, dn_cost_table=t.dn_cost_table)  # doctest: +SKIP
    """
    if mode not in LINE_LAYING_MODES:
        raise ValueError(f"line_price_table : mode {mode!r} inconnu, choisir parmi {LINE_LAYING_MODES}")
    if cost_index_ratio is not None and not cost_index_ratio > 0:
        raise ValueError("line_price_table : cost_index_ratio doit être > 0")
    k = 1.0 if cost_index_ratio is None else float(cost_index_ratio)
    if user_table is not None:
        table = {float(d): float(c) * k for d, c in user_table.items()}
        if not table or any(not (d > 0 and c > 0) for d, c in table.items()):
            raise ValueError("line_price_table : user_table {diamètre mm > 0: prix USD/m > 0}")
        return LinePriceTable(mode, table, "table de l'appelant" + (" actualisée" if cost_index_ratio else ""),
                              user_source or "table fournie par l'appelant (source non déclarée)")
    if mode != "rack_existant":
        raise UnsourcedLinePriceError(
            f"line_price_table : aucune source détenue pour le mode {mode!r} "
            "(rack ou supports neufs ; tranchée et génie civil) — fournir user_table "
            "(devis, bordereau du site). Candidat pour l'enterré : Persson et al. 2019, "
            "Energy 176, 604-622, éq. (5), à acquérir et vérifier.")
    c = cite("peters_timmerhaus_1991", chapter="11", page="363-365", note="éq. (38), X = 0,74 $/ft, F = 1,4")
    table = {float(d): peters_1991_installed_pipe_usd_per_m(d) * k for d in diameters_mm}
    return LinePriceTable(
        mode, table,
        "USD janvier 1990" + (f" × {k:g} (indice fourni par l'appelant)" if cost_index_ratio else ""),
        str(c),
        ("acier posé sur supports existants, raccords et pose compris (F = 1,4)",
         "calorifuge, supports neufs et génie civil NON compris"))
