# -*- coding: utf-8 -*-
"""Helpers pour les noeuds de machine a absorption (Desorber/Absorber/SolutionHEX,
pompe, detendeur et bouclage de solution).

Les ports de SOLUTION transportent, en plus de [fluid, F, P, h], la fraction
massique de refrigerant `w_refrig`, la temperature `T` et le nom du couple. On les
serialise donc en liste etendue :
    [fluid, F (kg/s), P (bar), h (kJ/kg), w_refrig (-), T (K), couple]
Les 4 premiers champs gardent le format standard ; `h` est l'enthalpie de la
SOLUTION donnee par le couple (`pair.h_sol`), et non celle du refrigerant pur.

Depuis le 10/11/2026, un port de solution ne passe plus par les setters de
`FluidPort` pour P et h : ces setters calculent l'etat du REFRIGERANT pur
(CoolProp) et ecrasaient la temperature de la solution (mesure : T = 35 degC
puis P = 0,87 kPa donnait h = 2 566 kJ/kg, la vapeur d'eau). La pression et
l'enthalpie de la solution voyagent dans des attributs a part.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.AbsorptionChiller.WorkingPairs import get_pair

PAIR_CHOICES = ["LiBr-H2O", "NH3-H2O", "NH3-LiNO3", "NH3-LiNO3 (Infante Ferreira 1984)",
                "NH3-LiNO3 (Raoult)"]


def is_solution_stream(arr):
    """Vrai si `arr` est un courant de solution (liste etendue)."""
    return arr is not None and len(arr) > 6 and arr[4] is not None and arr[5] is not None


def solution_stream(pair_name, F, P_kPa, w_refrig, T_K, pair=None):
    """Courant de solution etendu ; h = pair.h_sol(T, w) (kJ/kg)."""
    pair = pair or get_pair(pair_name)
    h = pair.h_sol(T_K - 273.15, w_refrig)
    return [pair.refrigerant, F, P_kPa / 100.0, h, w_refrig, T_K, pair_name]


def solution_out(port, pair_name, P_kPa=None):
    """Serialise un port de solution : [fluid, F, P_bar, h_kJ, w_refrig, T_K, pair].

    `P_kPa` : pression de la solution (le composant la connait : evaporateur cote
    absorbeur, condenseur cote generateur). A defaut, celle portee par le port."""
    w = getattr(port, 'w_refrig', None)
    if P_kPa is None:
        P_kPa = getattr(port, 'P_solution_kPa', None)
    if w is not None and port.T is not None and P_kPa is not None:
        return solution_stream(pair_name, port.F, P_kPa, w, port.T)
    return [port.fluid, port.F,
            (port.P or 0.0) / 1e5, (port.h or 0.0) / 1000.0,
            w, port.T, pair_name]


def make_solution_port(arr):
    """Reconstruit un port de solution depuis une liste etendue.

    Leve une erreur explicite si le courant ne porte pas la composition : la
    solution n'a pas de valeur par defaut (invariant n.2 de CLAUDE.md -- le
    noeud echangeur supposait 0,4 / 0,3 sans le dire)."""
    if not is_solution_stream(arr):
        raise ValueError(
            "Courant de SOLUTION attendu (fraction massique et temperature) : "
            "l'amont rend un courant de fluide pur %r. Relier une sortie de "
            "solution (absorbeur, generateur, echangeur de solution, pompe, "
            "detendeur ou bouclage de solution)." % (list(arr)[:4] if arr else arr,))
    p = FluidPort()
    p.fluid = arr[0]
    p.F = arr[1]
    p.w_refrig = arr[4]
    p.T = arr[5]
    p.P_solution_kPa = (arr[2] or 0.0) * 100.0
    p.h_solution_kJ = arr[3]
    return p


def pair_of(arr, fallback="LiBr-H2O"):
    """Recupere le couple porte par un port de solution (ou celui du noeud)."""
    name = arr[6] if arr is not None and len(arr) > 6 and arr[6] else fallback
    return get_pair(name), name
