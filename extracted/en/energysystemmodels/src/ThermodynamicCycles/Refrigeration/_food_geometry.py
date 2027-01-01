# -*- coding: utf-8 -*-
"""Formes, contrôles et courant de refroidissement communs à ``FoodCoolingTime`` et ``FoodFreezingTime``.

D : plus petite dimension (épaisseur ou diamètre) ; D2 et D3 : les deux autres, dans l'ordre croissant.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

SHAPES = ('plaque', 'cylindre', 'sphere', 'brique', 'cylindre_fini', 'ellipsoide')


class FoodError(ValueError):
    """Donnée impossible ou hors du domaine de la corrélation."""


def positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise FoodError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def not_negative(**values):
    for name, v in values.items():
        if v is None or not v >= 0:
            raise FoodError('%s : valeur >= 0 exigée (reçu %r)' % (name, v))


def ratios(shape, D, D2=None, D3=None):
    """(beta1, beta2) : deuxième et troisième dimensions rapportées à la plus petite (infini si absentes).

    ``cylindre_fini`` : D est le diamètre et D2 la hauteur ; la plus petite des deux devient la dimension caractéristique.
    """
    if shape not in SHAPES:
        raise FoodError('forme %r : %s' % (shape, ', '.join(SHAPES)))
    positive(D=D)
    if shape == 'plaque':
        return math.inf, math.inf
    if shape == 'cylindre':
        return 1.0, math.inf
    if shape == 'sphere':
        return 1.0, 1.0
    positive(D2=D2)
    if shape == 'cylindre_fini':
        return (1.0, D2 / D) if D2 >= D else (D / D2, D / D2)
    positive(D3=D3)
    if not D <= D2 <= D3:
        raise FoodError('dimensions à donner dans l\'ordre D <= D2 <= D3 (reçu %g, %g, %g)' % (D, D2, D3))
    return D2 / D, D3 / D


def smallest(shape, D, D2=None):
    """Plus petite dimension (m)."""
    return min(D, D2) if shape == 'cylindre_fini' else D


def volume_and_area(shape, D, D2=None, D3=None):
    """(volume m3, surface m2) ; plaque : par m² de face, cylindre : par mètre de longueur ; ellipsoïde : surface None."""
    if shape == 'plaque':
        return D, 2.0
    if shape == 'cylindre':
        return math.pi * D ** 2 / 4, math.pi * D
    if shape == 'sphere':
        return math.pi * D ** 3 / 6, math.pi * D ** 2
    if shape == 'brique':
        return D * D2 * D3, 2 * (D * D2 + D * D3 + D2 * D3)
    if shape == 'cylindre_fini':
        return math.pi * D ** 2 / 4 * D2, math.pi * D * D2 + math.pi * D ** 2 / 2
    return math.pi * D * D2 * D3 / 6, None


def effective_h(h, x_pack, k_pack):
    """Coefficient d'échange (W/m²/K) à travers l'emballage : 1/U = 1/h + x/k."""
    positive(h=h)
    if x_pack is None:
        return h
    positive(x_pack=x_pack, k_pack=k_pack)
    return 1.0 / (1.0 / h + x_pack / k_pack)


def medium_temperature(m):
    """Température du milieu (°C) : celle du courant relié à ``Medium_Inlet``, sinon ``T_medium``."""
    p = m.Medium_Inlet
    if p.fluid is not None and p.h is not None and p.P is not None:
        return ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid) - 273.15
    if m.T_medium is None:
        raise FoodError('T_medium : température du milieu à renseigner, ou relier un courant à Medium_Inlet')
    return m.T_medium


def load_and_outlet(m, heat, t):
    """Puissance à évacuer (W), masse en cours de traitement (kg) et courant de sortie ; ``heat`` en J/kg de produit."""
    m.Q_removed = m.holdup = m.T_medium_out = None
    if m.m_dot_product is not None:
        positive(m_dot_product=m.m_dot_product)
        m.Q_removed, m.holdup = m.m_dot_product * heat, m.m_dot_product * t
    a, b = m.Medium_Inlet, m.Medium_Outlet
    if a.fluid is None or a.h is None or a.P is None:
        return
    if m.Q_removed is not None:
        positive(**{'Medium_Inlet.F': a.F})
    b.fluid, b.P, b.F = a.fluid, a.P, a.F
    b.h = a.h + (m.Q_removed / a.F if m.Q_removed is not None else 0.0)
    m.T_medium_out = ThermoPropsSI('T', 'P', b.P, 'H', b.h, b.fluid) - 273.15
