# -*- coding: utf-8 -*-
"""Batteries à ailettes planes et tubes ronds -- facteurs j (Colburn) et f
(frottement) côté air de Wang, Chi & Chang (2000).

SOURCE : C.-C. Wang, K.-Y. Chi, C.-J. Chang, *Heat transfer and friction
characteristics of plain fin-and-tube heat exchangers, part II:
Correlation*, Int. J. Heat Mass Transfer 43 (2000) 2693-2700
(`wang_2000_plain`) : j éq. 3-5 (N = 1) et 6-10 (N ≥ 2), f éq. 12-15,
D_h = 4 A_c L / A_o éq. 11 (DONNÉE de l'utilisateur : la géométrie des aires
n'est pas dans l'article). Re_Dc construit sur le diamètre du collet D_c et
la vitesse maximale. Le j intègre la conductance de contact ailette/tube
(article § 3).

DOMAINE (conclusions p. 2700) : ailette plane, N = 1 à 6 rangs, D_o 6,35 à
12,7 mm, F_p 1,19 à 8,7 mm, P_t 17,7 à 31,75 mm, P_l 12,4 à 27,5 mm ; hors de
ce domaine : ``FinTubeRangeError``. Précision annoncée (Table 2) : 88,6 % des
j et 85,1 % des f à ±15 %, écart moyen 7,51 % et 8,31 %.

VALIDATION (test/HeatTransfer/test_fin_tube_wang.py, 2026-12-02)
--------------------------------------------------------------
Aucune valeur chiffrée n'est publiée (données en figures, base de 74
échangeurs non tabulée) : équations vérifiées terme à terme à 1e-12 ;
contrôles de sens (j et f décroissent avec Re_Dc ; f croît avec la densité
d'ailettes à N fixé) ; refus hors domaine. Valeurs de contrôle chiffrées à
fournir : Wang & Chi 2000 partie I (DOI 10.1016/S0017-9310(99)00332-4).
"""
from __future__ import annotations

import math

from ThermodynamicCycles.References import cite

CITATION = cite('wang_2000_plain', page='2697-2700', note='eq. 3-15 ; domaine des conclusions')

DOMAINE = dict(N=(1, 6), Do_mm=(6.35, 12.7), Fp_mm=(1.19, 8.7), Pt_mm=(17.7, 31.75),
               Pl_mm=(12.4, 27.5))


class FinTubeRangeError(ValueError):
    """Géométrie hors du domaine de la corrélation de Wang (2000)."""


def _check(N, Do, Fp, Pt, Pl):
    for nom, v, k in (('N', N, 'N'), ('D_o', Do * 1e3, 'Do_mm'), ('F_p', Fp * 1e3, 'Fp_mm'),
                      ('P_t', Pt * 1e3, 'Pt_mm'), ('P_l', Pl * 1e3, 'Pl_mm')):
        lo, hi = DOMAINE[k]
        if not lo <= v <= hi:
            raise FinTubeRangeError("%s = %.4g hors du domaine [%g ; %g] de Wang 2000" % (nom, v, lo, hi))


def j_factor(Re_Dc, N, Dc, Do, Fp, Pt, Pl, Dh):
    """Facteur de Colburn j (éq. 3-10). Longueurs en m."""
    _check(N, Do, Fp, Pt, Pl)
    if Re_Dc <= 1.0 or min(Dc, Dh) <= 0:
        raise FinTubeRangeError("Re_Dc > 1 et diamètres > 0 requis")
    ln = math.log(Re_Dc)
    if N == 1:
        P1 = 1.9 - 0.23 * ln
        P2 = -0.236 + 0.126 * ln
        return (0.108 * Re_Dc ** -0.29 * (Pt / Pl) ** P1 * (Fp / Dc) ** -1.084
                * (Fp / Dh) ** -0.786 * (Fp / Pt) ** P2)
    P3 = -0.361 - 0.042 * N / ln + 0.158 * math.log(N * (Fp / Dc) ** 0.41)
    P4 = -1.224 - 0.076 * (Pl / Dh) ** 1.42 / ln
    P5 = -0.083 + 0.058 * N / ln
    P6 = -5.735 + 1.21 * math.log(Re_Dc / N)
    return (0.086 * Re_Dc ** P3 * N ** P4 * (Fp / Dc) ** P5 * (Fp / Dh) ** P6
            * (Fp / Pt) ** -0.93)


def f_factor(Re_Dc, N, Dc, Do, Fp, Pt, Pl):
    """Facteur de frottement f (éq. 12-15). Longueurs en m."""
    _check(N, Do, Fp, Pt, Pl)
    if Re_Dc <= 1.0 or Dc <= 0:
        raise FinTubeRangeError("Re_Dc > 1 et D_c > 0 requis")
    ln = math.log(Re_Dc)
    F1 = -0.764 + 0.739 * Pt / Pl + 0.177 * Fp / Dc - 0.00758 / N
    F2 = -15.689 + 64.021 / ln
    F3 = 1.696 - 15.695 / ln
    return 0.0267 * Re_Dc ** F1 * (Pt / Pl) ** F2 * (Fp / Dc) ** F3


# ---------------------------------------------------------------------------
# Ailettes à PERSIENNES (louvers), tubes ronds : Wang, Lee, Chang & Lin (1999)
# ---------------------------------------------------------------------------
# SOURCE : C.-C. Wang, C.-J. Lee, C.-T. Chang, S.-P. Lin, *Heat transfer and
# friction correlation for compact louvered fin-and-tube heat exchangers*,
# Int. J. Heat Mass Transfer 42 (1999) 1945-1956 (`wang_1999_louver`) ;
# couche texte du PDF illisible : équations relues sur l'IMAGE des p. 1953-1954.
# * j de Colburn : éq. 18-22 (Re_Dc < 1000), éq. 23-27 (Re_Dc >= 1000) ;
# * f de Fanning : éq. 29-33 (N = 1), éq. 34-39 (N > 1) ;
# * Re_Dc sur le diamètre de collet D_c et G_c (section minimale) ;
#   D_h = 4 A_c L / A_o (nomenclature p. 1945). ÉCART DE LA SOURCE : l'éq. 28
#   imprime « D_h = 4 A_c / L » ; la nomenclature fait foi (dimension).
# Domaine (Table 1 p. 1948, 49 échantillons) : F_p 1,21-2,49 mm, D_c 6,93-10,42,
# P_t 17,7-25,4, P_l 12,7-22, L_h 0,79-1,4, L_p 1,7-3,75 mm, N 1-6 ;
# Re_Dc ≈ 300-8 000 (axes des Fig. 5-6). Hors domaine : FinTubeRangeError.
# DISCONTINUITÉ DE LA SOURCE, NON CORRIGÉE : les deux branches de j ne se
# raccordent pas à Re_Dc = 1 000 (+40 % sur l'échantillon 8 de la Table 1,
# N = 4) ; f est continu à 1e-3 près.
# Précision annoncée (Table 3) : j 95,5 % à ±15 % (écart moyen 5,72 %),
# f 90,8 % à ±15 % (8,73 %).
CITATION_LOUVER = cite('wang_1999_louver', page='1945, 1948, 1953-1954',
                       note='eq. 18-39 relues sur image ; Table 1 (domaine)')

DOMAINE_LOUVER = dict(Fp_mm=(1.21, 2.49), Dc_mm=(6.93, 10.42), Pt_mm=(17.7, 25.4),
                      Pl_mm=(12.7, 22.0), Lh_mm=(0.79, 1.4), Lp_mm=(1.7, 3.75),
                      N=(1, 6), Re_Dc=(300.0, 8000.0))


def _check_louver(Re, N, Dc, Fp, Pt, Pl, Lh, Lp):
    v = dict(Fp_mm=Fp * 1e3, Dc_mm=Dc * 1e3, Pt_mm=Pt * 1e3, Pl_mm=Pl * 1e3,
             Lh_mm=Lh * 1e3, Lp_mm=Lp * 1e3, N=N, Re_Dc=Re)
    for k, x in v.items():
        lo, hi = DOMAINE_LOUVER[k]
        if not lo - 1e-9 <= x <= hi + 1e-9:
            raise FinTubeRangeError("%s = %.4g hors de [%g ; %g] (Wang 1999, Table 1)" % (k, x, lo, hi))


def j_louver(Re_Dc, N, Dc, Fp, Pt, Pl, Lh, Lp, Dh):
    """Facteur de Colburn, éq. 18-27 (longueurs en m)."""
    _check_louver(Re_Dc, N, Dc, Fp, Pt, Pl, Lh, Lp)
    ln = math.log
    if Re_Dc < 1000.0:
        J1 = -0.991 - 0.1055 * (Pl / Pt) ** 3.1 * ln(Lh / Lp)
        J2 = -0.7344 + 2.1059 * (N ** 0.55 / (ln(Re_Dc) - 3.2))
        J3 = 0.08485 * (Pl / Pt) ** -4.4 * N ** -0.68
        J4 = -0.1741 * ln(N)
        return (14.3117 * Re_Dc ** J1 * (Fp / Dc) ** J2 * (Lh / Lp) ** J3 * (Fp / Pl) ** J4
                * (Pl / Pt) ** -1.724)
    J5 = -0.6027 + 0.02593 * (Pl / Dh) ** 0.52 * N ** -0.5 * ln(Lh / Lp)
    J6 = -0.4776 + 0.40774 * (N ** 0.7 / (ln(Re_Dc) - 4.4))
    J7 = -0.58655 * (Fp / Dh) ** 2.3 * (Pl / Pt) ** -1.6 * N ** -0.65
    J8 = 0.0814 * (ln(Re_Dc) - 3.0)
    return 1.1373 * Re_Dc ** J5 * (Fp / Pl) ** J6 * (Lh / Lp) ** J7 * (Pl / Pt) ** J8 * N ** 0.3545


def f_louver(Re_Dc, N, Dc, Fp, Pt, Pl, Lh, Lp, Dh, Ao_At):
    """Facteur de frottement de Fanning, éq. 29-39. ``Ao_At`` : surface totale
    / surface extérieure des tubes."""
    _check_louver(Re_Dc, N, Dc, Fp, Pt, Pl, Lh, Lp)
    ln = math.log
    if N == 1:
        F1 = 0.1691 + 4.4118 * (Fp / Pl) ** -0.3 * (Lh / Lp) ** -2 * ln(Pl / Pt) * (Fp / Pt) ** 3
        F2 = -2.6642 - 14.3809 * (1.0 / ln(Re_Dc))
        F3 = -0.6816 * ln(Fp / Pl)
        F4 = 6.4668 * (Fp / Pt) ** 1.7 * ln(Ao_At)
        return (0.00317 * Re_Dc ** F1 * (Fp / Pl) ** F2 * (Dh / Dc) ** F3 * (Lh / Lp) ** F4
                * ln(Ao_At) ** -6.0483)
    F5 = 0.1395 - 0.0101 * (Fp / Pl) ** 0.58 * (Lh / Lp) ** -2 * ln(Ao_At) * (Pl / Pt) ** 1.9
    F6 = -6.4367 * (1.0 / ln(Re_Dc))
    F7 = 0.07191 * ln(Re_Dc)
    F8 = -2.0585 * (Fp / Pt) ** 1.67 * ln(Re_Dc)
    F9 = 0.1036 * ln(Pl / Pt)
    return (0.06393 * Re_Dc ** F5 * (Fp / Dc) ** F6 * (Dh / Dc) ** F7 * (Lh / Lp) ** F8
            * N ** F9 * (ln(Re_Dc) - 4.0) ** -1.093)
