# -*- coding: utf-8 -*-
"""Methode courte de distillation (Fenske - Underwood - Gilliland).

Pre-dimensionnement d'une colonne multiconstituants : nombre minimal d'etages
(reflux total), reflux minimal, puis nombre d'etages au reflux de marche.
Aucune bibliotheque installee ne la fournit (``thermo``, ``chemicals``,
``fluids``, ``ht`` : 0 occurrence) ; ``Distillation.Deethanizer`` resout une
colonne rigoureuse (Thiele-Geddes, dont le theta n'est PAS celui
d'Underwood).

SOURCES
-------
* Fenske : M. R. Fenske, Ind. Eng. Chem. 24 (1932) 482 (`fenske_1932`), sous
  la forme de Seader, Henley & Roper, *Separation Process Principles*, 3e ed.
  (`seader_2011`), eq. (9-12) et (9-13) p. 362 ;
* Underwood : Seader eq. (9-28), (9-29), (9-32), (9-33) p. 365-367 ;
* Gilliland : E. R. Gilliland, Ind. Eng. Chem. 32 (1940) 1220
  (`gilliland_1940`) -- correlation GRAPHIQUE (Fig. 4-5, points du Tableau I) ;
  l'equation de la courbe est celle de Molokanov et al., donnee par Seader
  eq. (9-34) p. 368 (article de Molokanov NON detenu : la formule est citee
  depuis Seader).

HYPOTHESES (Seader §9.1) : volatilites relatives constantes, debits molaires
constants ; la correlation de Gilliland ignore le rebouillage et peut sous-
estimer N quand l'epuisement domine (cas d'Oliver, Seader p. 368 : 10,3
etages pour 15,7 exacts) -- ecart documente, verrouille par un test.

VALIDATION (test/Distillation/test_methode_courte_fug.py, 2026-12-01)
--------------------------------------------------------------------
* Fenske -- Seader 2011, Exemple 9.2 p. 363 : alpha_m = 1,73, N_min = 8,88
  retrouves (5e-3) ;
* Underwood classe 2 -- Seader 2011, Exemple 9.5 p. 366-367 : theta = 1,04504
  et 0,78014, nC5 au distillat 2,56, D = 469,56, L_min = 219,8 retrouves ;
* Gilliland / Molokanov -- Seader 2011, Exemple 9.6 p. 369 : Y = 0,476,
  N = 17,85 (2e-3) ; cas binaire d'Oliver p. 368 : N_min = 4,04, R_min = 1,21,
  N = 10,3 retrouves (exact : 15,7, limite documentee) ;
* courbe de Molokanov contre les points ORIGINAUX de Gilliland 1940
  (Tableau I, cas V benzene-toluene) : ecart <= 0,055 sur Y.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq

from ThermodynamicCycles.References import cite

CITATION_FENSKE = cite('seader_2011', chapter='9', page='362',
                       note='eq. 9-12, 9-13 (Fenske 1932)')
CITATION_UNDERWOOD = cite('seader_2011', chapter='9', page='365-367',
                          note='eq. 9-28, 9-29, 9-32, 9-33')
CITATION_GILLILAND = cite('seader_2011', chapter='9', page='368',
                          note='eq. 9-34 (Molokanov) pour la courbe de Gilliland 1940')


class ShortcutSpecificationError(ValueError):
    """Specification incoherente ou hors du domaine de la methode courte."""


# ---------------------------------------------------------------- Fenske
def alpha_geometric_mean(alpha_top, alpha_bottom):
    """Volatilite relative moyenne alpha_m = (alpha_N alpha_1)^(1/2), eq. 9-13."""
    if alpha_top <= 0 or alpha_bottom <= 0:
        raise ShortcutSpecificationError("volatilites relatives > 0 requises")
    return math.sqrt(alpha_top * alpha_bottom)


def fenske_nmin(d_lk, b_lk, d_hk, b_hk, alpha_m):
    """Nombre minimal d'etages d'equilibre, eq. 9-12 :
    N_min = log[(d_LK/d_HK)(b_HK/b_LK)] / log alpha_m.

    Les d et b sont des debits (ou des fractions molaires) au distillat et au
    residu. N_min compte le rebouilleur partiel et, s'il existe, le
    condenseur partiel."""
    if min(d_lk, b_lk, d_hk, b_hk) <= 0:
        raise ShortcutSpecificationError(
            "Fenske : les deux cles doivent etre presentes aux deux bouts")
    if alpha_m <= 1.0:
        raise ShortcutSpecificationError(
            "Fenske : alpha_m = %.4g <= 1, la cle legere n'est pas plus "
            "volatile que la lourde" % alpha_m)
    return math.log((d_lk / d_hk) * (b_hk / b_lk)) / math.log(alpha_m)


# ---------------------------------------------------------------- Underwood
def underwood_roots(alpha, z, q, alpha_low, alpha_high):
    """Racines theta de l'eq. 9-28, Sum alpha_i z_i / (alpha_i - theta) = 1 - q,
    une par intervalle entre deux volatilites consecutives comprises dans
    [alpha_low, alpha_high] (cles et constituants non-cles distribues).

    ``alpha`` : volatilites relatives a la cle lourde ; ``z`` : fractions
    molaires de l'alimentation ; ``q`` : etat thermique de l'alimentation."""
    alpha = np.asarray(alpha, dtype=float)
    z = np.asarray(z, dtype=float)
    if alpha.shape != z.shape:
        raise ShortcutSpecificationError("alpha et z de longueurs differentes")

    def f(theta):
        return float(np.sum(alpha * z / (alpha - theta))) - (1.0 - q)

    bornes = sorted(a for a in set(alpha.tolist())
                    if alpha_low - 1e-12 <= a <= alpha_high + 1e-12)
    if len(bornes) < 2:
        raise ShortcutSpecificationError(
            "Underwood : il faut au moins les deux cles dans [alpha_low, alpha_high]")
    racines = []
    for bas, haut in zip(bornes[:-1], bornes[1:]):
        eps = 1e-10 * (haut - bas)
        racines.append(brentq(f, bas + eps, haut - eps, xtol=1e-14, rtol=1e-14))
    return sorted(racines, reverse=True)


def underwood_class2(alpha, z, q, d_specified, distributing, lk, hk):
    """Reflux minimal d'une separation de classe 2, eq. 9-32 et 9-33.

    ``d_specified`` : {indice: debit au distillat} des constituants fixes
    (cles, non-cles ne distribuant pas -- 0 pour les lourds) ;
    ``distributing`` : indices des non-cles distribues (debit inconnu) ;
    ``lk``, ``hk`` : indices des cles legere et lourde. Les racines theta sont
    cherchees entre alpha_LK et la plus petite volatilite parmi la cle lourde
    et les distribues, une par intervalle (Seader p. 366). Rend
    (d, D, L_inf_min, racines)."""
    alpha = [float(a) for a in alpha]
    n = len(alpha)
    distributing = list(distributing)
    if set(d_specified) & set(distributing):
        raise ShortcutSpecificationError("un constituant est a la fois fixe et distribue")
    if len(d_specified) + len(distributing) != n:
        raise ShortcutSpecificationError("chaque constituant doit etre fixe ou distribue")
    if lk not in d_specified or hk not in d_specified:
        raise ShortcutSpecificationError("les debits des deux cles doivent etre fixes")
    alpha_high = alpha[lk]
    alpha_low = min([alpha[hk]] + [alpha[j] for j in distributing])
    racines = underwood_roots(alpha, z, q, alpha_low, alpha_high)
    n_inc = len(distributing) + 1
    if len(racines) != n_inc:
        raise ShortcutSpecificationError(
            "Underwood : %d racine(s) pour %d inconnue(s)" % (len(racines), n_inc))
    A = np.zeros((n_inc, n_inc))
    rhs = np.zeros(n_inc)
    for k, th in enumerate(racines):
        for c, j in enumerate(distributing):
            A[k, c] = alpha[j] / (alpha[j] - th)
        A[k, -1] = -1.0                                   # - V_min = -(D + L_min)
        rhs[k] = -sum(alpha[i] * d / (alpha[i] - th)
                      for i, d in d_specified.items())
    sol = np.linalg.solve(A, rhs)
    d = [0.0] * n
    for i, v in d_specified.items():
        d[i] = float(v)
    for c, j in enumerate(distributing):
        d[j] = float(sol[c])
    D = math.fsum(d)
    V_min = float(sol[-1])
    return d, D, V_min - D, racines


# ---------------------------------------------------------------- Gilliland
def gilliland_molokanov(X):
    """Y = (N - N_min)/(N + 1) en fonction de X = (R - R_min)/(R + 1),
    eq. 9-34 (Molokanov, courbe de Gilliland)."""
    if not 0.0 < X <= 1.0:
        raise ShortcutSpecificationError(
            "Gilliland : X = %.4g hors de ]0 ; 1] (R doit depasser R_min)" % X)
    if X == 1.0:
        return 0.0
    return 1.0 - math.exp((1.0 + 54.4 * X) / (11.0 + 117.2 * X)
                          * (X - 1.0) / math.sqrt(X))


def gilliland_stages(N_min, R_min, R):
    """Nombre d'etages d'equilibre N au reflux R (Gilliland / Molokanov)."""
    if R <= R_min:
        raise ShortcutSpecificationError(
            "Gilliland : R = %.4g <= R_min = %.4g" % (R, R_min))
    Y = gilliland_molokanov((R - R_min) / (R + 1.0))
    return (N_min + Y) / (1.0 - Y)
