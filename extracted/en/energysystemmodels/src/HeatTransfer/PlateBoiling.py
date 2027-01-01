# -*- coding: utf-8 -*-
"""Évaporation dans un échangeur à plaques -- Yan & Lin (1999).

SOURCE : Y.-Y. Yan, T.-F. Lin, *Evaporation Heat Transfer and Pressure Drop
of Refrigerant R-134a in a Plate Heat Exchanger*, J. Heat Transfer 121
(1999) 118-127 (`yan_lin_1999`), p. 125 :
* coefficient d'échange (éq. 33-36) : Nu = 1,926 Pr_l^(1/3) Bo_eq^0,3
  Re^0,5 [(1 − x) + x (ρ_l/ρ_g)^0,5], 2 000 < Re_eq < 10 000 ;
  DÉLÉGUÉ à ``ht.boiling_plate.h_boiling_Yan_Lin`` (invariant n°6), vérifié
  contre l'article terme à terme ;
* frottement diphasique (éq. 37-38, ABSENT de ``ht``) :
  f_tp Re^0,5 = 6,947·10^5 Re_eq^-1,109 (Re_eq < 6 000) ;
  31,21 Re_eq^0,04557 (Re_eq ≥ 6 000).
G_eq = G [(1 − x) + x (ρ_l/ρ_g)^0,5] (éq. 35, Akers 1958).

DOMAINE : R-134a, plaques à chevrons de 60° verticales, écoulement
ascendant (l'article le dit, § 4.4 : « can only be applied to the vertical
PHE tested here ») ; hors 2 000 < Re_eq < 10 000 : ``PlateBoilingRangeError``.

VALIDATION (test/HeatTransfer/test_plate_boiling.py, 2026-12-02)
--------------------------------------------------------------
Aucune valeur chiffrée publiée (données en figures, écart moyen annoncé
8,3 % pour h, 7 % pour f) : ``ht`` retrouve les éq. 33-36 de l'article à
1e-12 ; éq. 37-38 vérifiées terme à terme ; continuité de f à Re_eq = 6 000
mesurée (saut de +3,4 %, documenté : les deux branches ne se raccordent pas).
"""
from __future__ import annotations

from ThermodynamicCycles.References import cite

CITATION = cite('yan_lin_1999', page='125', note='eq. 33-38')


class PlateBoilingRangeError(ValueError):
    """Point hors du domaine de Yan & Lin (1999)."""


def _G_eq(G, x, rho_l, rho_g):
    return G * ((1.0 - x) + x * (rho_l / rho_g) ** 0.5)


def h_yan_lin(m, x, Dh, rho_l, rho_g, mu_l, k_l, h_fg, cp_l, q, A_flow):
    """Coefficient d'échange d'évaporation (W/m².K), délégué à ``ht``."""
    from ht.boiling_plate import h_boiling_Yan_Lin
    Re_eq = _G_eq(m / A_flow, x, rho_l, rho_g) * Dh / mu_l
    if not 2000.0 < Re_eq < 10000.0:
        raise PlateBoilingRangeError("Re_eq = %.0f hors de ]2 000 ; 10 000[ (Yan & Lin, éq. 33)" % Re_eq)
    return h_boiling_Yan_Lin(m=m, x=x, Dh=Dh, rhol=rho_l, rhog=rho_g, mul=mu_l, kl=k_l,
                             Hvap=h_fg, Cpl=cp_l, q=q, A_channel_flow=A_flow)


def f_yan_lin(G, x, Dh, rho_l, rho_g, mu_l):
    """Facteur de frottement diphasique f_tp (éq. 37-38)."""
    Re = G * Dh / mu_l
    Re_eq = _G_eq(G, x, rho_l, rho_g) * Dh / mu_l
    if Re_eq <= 0 or Re <= 0:
        raise PlateBoilingRangeError("Re et Re_eq > 0 requis")
    produit = 6.947e5 * Re_eq ** -1.109 if Re_eq < 6000.0 else 31.21 * Re_eq ** 0.04557
    return produit / Re ** 0.5


# ---------------------------------------------------------------------------
# Amalfi, Vakili-Farahani & Thome (2016) -- base de 1 903 points, 13 fluides
# ---------------------------------------------------------------------------
# SOURCE : R. L. Amalfi, F. Vakili-Farahani, J. R. Thome, *Flow boiling and
# frictional pressure gradients in plate heat exchangers. Part 2*, Int. J.
# Refrig. 61 (2016) 185-203 (`amalfi_2016`), manuscrit accepté p. 12-14 :
# groupes éq. 5 (We_m = G² d_h/(ρ_m σ), ρ_m homogène, Re_lo, Re_v, ρ* = ρ_l/ρ_v,
# β* = β/β_max avec β_max = 70°, Bd = (ρ_l − ρ_v) g d_h²/σ, Bo = q/(G h_fg)) ;
# Nusselt éq. 14 (Bd < 4) et 15 (Bd ≥ 4) ; frottement de Fanning éq. 7-8.
#
# CODÉ D'APRÈS L'ARTICLE, PAS DÉLÉGUÉ : ``ht.h_boiling_Amalfi`` (ht 1.2.0)
# s'écarte de l'article sur deux points, verrouillés dans les tests :
# (1) β_max = 45° au lieu de 70° (p. 12) ; (2) en macro-échelle (éq. 15)
# l'exposant de β* vaut 0,135 (celui de Re_v) au lieu de 0,248.
# Précision annoncée : h 76,1 % des 1 903 points à ±30 % (écart absolu moyen
# 22,1 %) ; frottement 74,1 % des 1 513 points à ±30 % (21,5 %).

BETA_MAX_AMALFI = 70.0


def _groupes_amalfi(G, x, Dh, rho_l, rho_v, sigma, beta_deg):
    rho_m = 1.0 / (x / rho_v + (1.0 - x) / rho_l)
    We_m = G * G * Dh / (rho_m * sigma)
    Bd = (rho_l - rho_v) * 9.80665 * Dh * Dh / sigma   # g normale (CGPM)
    return rho_m, We_m, Bd, rho_l / rho_v, beta_deg / BETA_MAX_AMALFI


def h_amalfi(G, x, Dh, rho_l, rho_v, mu_l, mu_v, k_l, h_fg, sigma, q, beta_deg):
    """Coefficient d'échange d'évaporation (W/m².K), éq. 14-15 d'Amalfi 2016."""
    if not 0.0 < x < 1.0 or G <= 0 or q <= 0:
        raise PlateBoilingRangeError("Amalfi : 0 < x < 1, G > 0 et q > 0 requis")
    _, We_m, Bd, rho_s, beta_s = _groupes_amalfi(G, x, Dh, rho_l, rho_v, sigma, beta_deg)
    Bo = q / (G * h_fg)
    if Bd < 4.0:
        nu = 982.0 * beta_s ** 1.101 * We_m ** 0.315 * Bo ** 0.320 * rho_s ** -0.224
    else:
        Re_lo, Re_v = G * Dh / mu_l, G * x * Dh / mu_v
        nu = (18.495 * beta_s ** 0.248 * Re_v ** 0.135 * Re_lo ** 0.351 * Bd ** 0.235
              * Bo ** 0.198 * rho_s ** -0.223)
    return nu * k_l / Dh


def f_amalfi(G, x, Dh, rho_l, rho_v, sigma, beta_deg):
    """Facteur de frottement de FANNING diphasique, éq. 7-8 d'Amalfi 2016."""
    _, We_m, Bd, rho_s, beta_s = _groupes_amalfi(G, x, Dh, rho_l, rho_v, sigma, beta_deg)
    C = 2.125 * beta_s ** 9.993 + 0.955
    return C * 15.698 * We_m ** -0.475 * Bd ** 0.255 * rho_s ** -0.571
