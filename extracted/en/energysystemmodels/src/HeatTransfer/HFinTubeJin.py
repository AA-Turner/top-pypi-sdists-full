# -*- coding: utf-8 -*-
"""Tubes à ailettes en H (économiseurs, récupérateurs sur fumées), côté gaz :
Nusselt et nombre d'Euler de Jin et al. (2013).

SOURCE : Y. Jin, G.-H. Tang, Y.-L. He, W.-Q. Tao, *Parametric study and field
synergy principle analysis of H-type finned tube bank with 10 rows*, Int. J.
Heat Mass Transfer 60 (2013) 241-251 (`jin_2013`) :

* définitions p. 243, éq. 4-11 : Re = ρ u_in D / μ (vitesse d'ENTRÉE, diamètre
  du tube), Nu = h D / k, Eu = 2 Δp / (ρ u_in² N), h rapporté à la surface
  totale côté gaz (tube + ailettes) et au DTLM vers la paroi T_w ;
* corrélations p. 250, éq. 18 (Nu) et 19 (Eu), régression sur des calculs CFD
  pour N = 10 rangs, domaine p. 250 : Re 2 100-21 000, D = 38 mm,
  Fp/D 0,158-0,474, Ft/D 0,026-0,105, S1/D 2,24-3,42, S2/D 2,37-3,95,
  H/D 1,32-2,36, W/D 0,158-0,632. Hors domaine : ``HFinRangeError``.

Notation (Fig. 1) : H hauteur de l'ailette (côté de l'ailette carrée), W
largeur de la fente, Fp pas des ailettes, Ft épaisseur, S1 pas transversal,
S2 pas longitudinal. Le domaine est celui d'une étude NUMÉRIQUE à 10 rangs
(validée p. 244 contre les essais de Liu et al. à ±9,5 %) : l'article ne
fournit pas de facteur de rang, d'où le refus pour N ≠ 10.

Absent de ``ht`` 1.2.0 (``conv_tube_bank`` ne couvre pas l'ailette en H).

VALIDATION (test/HeatTransfer/test_h_fin_tube_jin.py, 2026-12-02)
--------------------------------------------------------------
* éq. 18-19 vérifiées terme à terme (1e-12) ;
* cas de base, Table 1 p. 243 (H 73,4 ; W 15 ; Fp 16,875 ; Ft 2,5 ; D 38 ;
  S1 108 ; S2 120 mm ; N 10), courbe CFD de la Fig. 14 p. 250 : Nu 19,3 / 74,1
  à Re 2 100 / 21 000 pour environ 18,5 / 71,5 lus, Eu 0,201 / 0,140 pour
  environ 0,207 / 0,141 lus : écarts ≤ 8 %, dans la bande ±10 % de la Fig. 15
  (écart moyen annoncé 2,3 %). Lecture de figure : tolérance 10 %.
"""
from __future__ import annotations

from ThermodynamicCycles.References import cite

CITATION = cite('jin_2013', page='243, 250', note='eq. 4-11 et 18-19, domaine p. 250')

#: Domaine des corrélations (p. 250), rapports adimensionnels.
DOMAINE = dict(Re=(2100.0, 21000.0), Fp=(0.158, 0.474), Ft=(0.026, 0.105),
               S1=(2.24, 3.42), S2=(2.37, 3.95), H=(1.32, 2.36), W=(0.158, 0.632))
D_REF = 0.038


class HFinRangeError(ValueError):
    """Point hors du domaine des corrélations de Jin et al. (2013)."""


def _rapports(D, Fp, Ft, S1, S2, H, W, Re, N, strict_D):
    if N != 10:
        raise HFinRangeError("Jin 2013 : corrélations établies pour N = 10 rangs seulement")
    if strict_D and abs(D - D_REF) > 1e-6:
        raise HFinRangeError("Jin 2013 : établi pour D = 38 mm (strict_D=False pour extrapoler)")
    r = dict(Re=Re, Fp=Fp / D, Ft=Ft / D, S1=S1 / D, S2=S2 / D, H=H / D, W=W / D)
    for k, v in r.items():
        lo, hi = DOMAINE[k]
        if not lo <= v <= hi:
            raise HFinRangeError("%s = %.4g hors de [%g ; %g] (Jin 2013 p. 250)" % (k, v, lo, hi))
    return r


def nusselt(Re, D, Fp, Ft, S1, S2, H, W, N=10, strict_D=True):
    """Nu = h D / k, éq. 18 (longueurs en m)."""
    r = _rapports(D, Fp, Ft, S1, S2, H, W, Re, N, strict_D)
    return (1.66 * Re ** 0.585 * r['Fp'] ** 0.389 * r['Ft'] ** 0.165 * r['S1'] ** -1.108
            * r['S2'] ** 0.293 * r['H'] ** -0.624 * r['W'] ** 0.029)


def euler(Re, D, Fp, Ft, S1, S2, H, W, N=10, strict_D=True):
    """Eu = 2 Δp / (ρ u_in² N), éq. 19."""
    r = _rapports(D, Fp, Ft, S1, S2, H, W, Re, N, strict_D)
    return (11.63 * Re ** -0.157 * r['Fp'] ** -0.693 * r['Ft'] ** 0.375 * r['S1'] ** -3.026
            * r['S2'] ** -0.388 * r['H'] ** 1.835 * r['W'] ** -0.002)


def h_et_dp(u_in, rho, mu, k, D, Fp, Ft, S1, S2, H, W, N=10, strict_D=True):
    """(h en W/m².K rapporté à la surface totale côté gaz, Δp en Pa) au point
    (u_in vitesse d'entrée, propriétés du gaz)."""
    Re = rho * u_in * D / mu
    geo = (D, Fp, Ft, S1, S2, H, W, N, strict_D)
    return (nusselt(Re, *geo) * k / D,
            euler(Re, *geo) * rho * u_in ** 2 * N / 2.0)
