# -*- coding: utf-8 -*-
"""Refroidissement, chauffage ou séchage d'un corps simple par diffusion interne : solution exacte en série.

Plaque (demi-épaisseur L), cylindre infini et sphère (rayon L), propriétés constantes, état initial uniforme, milieu
constant, échange convectif en surface. Même équation pour la chaleur et pour l'humidité :

    Y = (T - T_milieu)/(T_initial - T_milieu) = somme de C_n exp(-z_n² Fo)      Fo = a t/L²      Bi = h L/k
    plaque : z tan z = Bi        cylindre : z J1(z) = Bi J0(z)        sphère : 1 - z cot z = Bi

``Bi`` infini (``math.inf``) : surface à l'équilibre avec le milieu dès le départ. Parallélépipède, barreau et cylindre court :
produit des solutions simples (Newman), voir ``product``. ``ht`` et ``fluids`` ne donnent pas ces séries.

SOURCES (``references()``) : Çengel et Ghajar 2015, éq. 4-10 à 4-22 et table 4-2 p. 251 ; Seader, Henley et Roper 2011,
éq. 3-80 à 3-87 p. 103 à 105 (moyennes et produit de Newman).

VALIDATION (test/Reference/test_vb145_diffusion_drying.py)
    Çengel et Ghajar 2015, table 4-2 p. 251 : z_1 et C_1 au centre, 3 formes, Bi = 0,1 ; 1 ; 10 ; 100 et infini : 30 valeurs
    retrouvées à 1,3e-4 près (le C_1 imprimé du cylindre à Bi infini, 1,6021, vaut 1,60197).
    Seader 2011, éq. 3-85 : la moyenne de la plaque à Bi infini est la série 8/pi² somme 1/(2n+1)² exp(-(2n+1)² pi² Fo/4).

LIMITES : Fo d'au moins 1e-5 ou nul (200 termes) ; en dessous, refus. Pas de changement d'état ni de retrait du solide.
"""
import math
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq
from scipy.special import j0, j1, jn_zeros

SHAPES = ('plaque', 'cylindre', 'sphere')
WHERE = ('centre', 'moyenne', 'surface')
N_TERMS = 200
FO_MIN = 1e-5


class TransientSeriesError(ValueError):
    """Donnée impossible ou hors du domaine de la série."""


@lru_cache(maxsize=256)
def eigenvalues(shape, Bi):
    """Les ``N_TERMS`` premières racines z_n de l'équation de la forme (tableau)."""
    if shape not in SHAPES:
        raise TransientSeriesError('forme %r : %s' % (shape, ', '.join(SHAPES)))
    if not Bi > 0:
        raise TransientSeriesError('Bi : valeur > 0 exigée (reçu %r)' % (Bi,))
    n = np.arange(N_TERMS)
    if shape == 'plaque':
        lo, hi = n * math.pi, (n + 0.5) * math.pi
        f = lambda z: z * math.sin(z) - Bi * math.cos(z)                       # noqa: E731
    elif shape == 'cylindre':
        hi, lo = jn_zeros(0, N_TERMS), np.concatenate(([0.0], jn_zeros(1, N_TERMS - 1)))
        f = lambda z: z * j1(z) - Bi * j0(z)                                   # noqa: E731
    else:
        lo, hi = n * math.pi, (n + 1.0) * math.pi
        f = lambda z: (1.0 - Bi) * math.sin(z) - z * math.cos(z)               # noqa: E731
    if math.isinf(Bi):
        return hi
    if shape == 'sphere':                                                      # z = 0 annule toujours f : racine écartée
        lo = lo + 1e-9
    return np.array([brentq(f, a, b, xtol=1e-13) for a, b in zip(lo, hi)])


def coefficients(shape, Bi, where='centre'):
    """(z_n, C_n) de la série au centre, en moyenne de volume ou en surface."""
    if where not in WHERE:
        raise TransientSeriesError('position %r : %s' % (where, ', '.join(WHERE)))
    z = eigenvalues(shape, Bi)
    s, c = np.sin(z), np.cos(z)
    if shape == 'plaque':
        A, mean, surface = 2 * s / (z + s * c), s / z, c
    elif shape == 'cylindre':
        A, mean, surface = 2 * j1(z) / (z * (j0(z) ** 2 + j1(z) ** 2)), 2 * j1(z) / z, j0(z)
    else:
        A, mean, surface = 2 * (s - z * c) / (z - s * c), 3 * (s - z * c) / z ** 3, s / z
    return z, A * {'centre': 1.0, 'moyenne': mean, 'surface': surface}[where]


def unaccomplished(shape, Fo, Bi=math.inf, where='centre'):
    """Écart restant Y (1 au départ, 0 à l'équilibre) au nombre de Fourier ``Fo``."""
    if Fo == 0:
        return 1.0 if where != 'surface' or not math.isinf(Bi) else 0.0
    if not Fo >= FO_MIN:
        raise TransientSeriesError('Fo = %r : au moins %g (ou 0) avec %d termes' % (Fo, FO_MIN, N_TERMS))
    z, C = coefficients(shape, Bi, where)
    return float(np.sum(C * np.exp(-z ** 2 * Fo)))


def product(factors, t, where='centre'):
    """Y d'un corps composé (Newman) ; ``factors`` : [(forme, L en m, Bi, diffusivité en m²/s), ...], ``t`` en s."""
    Y = 1.0
    for shape, L, Bi, a in factors:
        Y *= unaccomplished(shape, a * t / L ** 2, Bi, where)
    return Y


def time_to_reach(factors, Y, where='centre'):
    """Durée (s) pour que l'écart restant du corps composé descende à ``Y``."""
    if not 0 < Y < 1:
        raise TransientSeriesError('écart restant Y = %r : il faut 0 < Y < 1' % (Y,))
    t_min = max(FO_MIN * L ** 2 / a for _, L, _, a in factors)
    # borne haute : le premier terme seul, C_1 <= 2 par facteur
    rate = sum(eigenvalues(s, Bi)[0] ** 2 * a / L ** 2 for s, L, Bi, a in factors)
    t_max = max(2 * t_min, (len(factors) * math.log(2.0) - math.log(Y)) / rate * 1.0001)
    if product(factors, t_min, where) < Y:
        raise TransientSeriesError('durée trop courte pour la série (Fo < %g)' % FO_MIN)
    return brentq(lambda t: product(factors, t, where) - Y, t_min, t_max, xtol=1e-9 * t_max, rtol=1e-13)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('cengel_2015', chapter='4', table='4-2', page='251', note='z_1 et C_1 de la solution à un terme'),
            cite('seader_2011', section='3.3', page='103 à 105', note='éq. 3-80 à 3-87, produit de Newman')]
