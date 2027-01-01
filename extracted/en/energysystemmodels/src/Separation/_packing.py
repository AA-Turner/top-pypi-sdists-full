# -*- coding: utf-8 -*-
"""Données et contrôles communs aux colonnes à garnissage.

``PACKINGS`` : Stichlmair, Bravo et Fair 1989, table 1, p. 22, toutes les lignes ; plus la selle de Berl 25 mm de
leur exemple (annexe A, p. 27), absente de la table 1. Valeur : (a m2/m3, porosité, C1, C2, C3).
"""
from fluids.packed_tower import Stichlmair_dry, Stichlmair_flood, Stichlmair_wet

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

G = 9.80665                 # m/s2
CUSTOM = 'personnalise'

PACKINGS = {
    'Montz B1-300': (300, 0.97, 2, 3, 0.9),
    'Montz B1-200': (200, 0.98, 2, 4, 1.0),
    'Montz B1-100': (100, 0.99, 3, 7, 1.0),
    'Gempak 2A': (394, 0.92, 3, 2.4, 0.31),
    'Gempak 3A': (262, 0.93, 3, 2.3, 0.28),
    'Mellapak 250Y plastique': (250, 0.85, 1, 1, 0.32),
    'Mellapak 250Y metal': (250, 0.96, 5, 3, 0.45),
    'Sulzer BX': (450, 0.86, 15, 2, 0.35),
    'Raschig ceramique 10 mm (472 m2/m3)': (472, 0.655, 48, 8, 2.0),
    'Raschig ceramique 10 mm (327 m2/m3)': (327, 0.657, 10, 8, 1.8),
    'Raschig ceramique 15 mm (314 m2/m3)': (314, 0.676, 48, 10, 2.3),
    'Raschig ceramique 15 mm (264 m2/m3)': (264, 0.698, 48, 8, 2.0),
    'Raschig ceramique 30 mm': (137, 0.775, 48, 8, 2.0),
    'Raschig ceramique 35 mm': (126, 0.773, 48, 8, 2.15),
    'Pall ceramique 25 mm (192 m2/m3)': (192, 0.742, 10, 3, 1.2),
    'Pall ceramique 25 mm (219 m2/m3)': (219, 0.74, 1, 4, 1.0),
    'Pall ceramique 35 mm (139 m2/m3)': (139, 0.773, 33, 7, 1.4),
    'Pall ceramique 35 mm (165 m2/m3)': (165, 0.76, 1, 6, 1.1),
    'Reflux Rings ceramique 50 mm': (120, 0.78, 75, 15, 1.6),
    'Hiflow ceramique 20 mm': (291, 0.75, 10, 5, 1.1),
    'Selle de Berl 15 mm': (300, 0.561, 32, 6, 0.9),
    'Selle de Berl 25 mm': (260, 0.68, 32, 7, 1.0),
    'Selle de Berl 35 mm': (133, 0.75, 33, 14, 1.0),
    'Selle Intalox ceramique 20 mm': (300, 0.672, 30, 6, 1.4),
    'Selle Intalox ceramique 25 mm': (183, 0.732, 32, 7, 1.0),
    'Selle Intalox ceramique 35 mm': (135, 0.76, 30, 6, 1.2),
    'Selle torique 25 mm': (255, 0.73, 19, 1, 0.85),
    'Selle torique 50 mm': (120, 0.75, 10, 8, 0.75),
    'Raschig metal 12 mm': (416, 0.94, 60, 1, 7.5),
    'Raschig metal 15 mm': (317, 0.924, 40, 1, 6),
    'Pall metal 25 mm': (215, 0.94, 0.05, 1, 3),
    'Pall metal 35 mm': (130, 0.95, 0.1, 0.1, 2.1),
    'Bialecki metal 25 mm': (225, 0.94, 50, 7, 2.5),
    'Nutter metal 50 mm': (96.5, 0.978, 1, 1, 2.65),
    'Cascade Mini Rings metal 25 mm': (230, 0.96, -2, -2, 2),
    'Supersaddles metal 25 mm': (165, 0.978, 1, 1.6, 2.1),
    'Pall plastique 90 mm': (71, 0.95, -5, -4, 2.3),
    'NSW plastique 25 mm': (180, 0.927, 1, 1, 1.35),
    'Leva plastique 1': (190, 0.92, 1, 1, 2.0),
    'Leva plastique 2': (143, 0.94, 1, 1, 2.3),
}


class PackedColumnError(ValueError):
    """Donnée impossible, colonne engorgée ou cas non traité par la source."""


def positive(**values):
    for k, v in values.items():
        if v is None or not v > 0:
            raise PackedColumnError('%s : valeur > 0 exigée (reçu %r)' % (k, v))


def packing_data(model):
    """(a, porosité, C1, C2, C3) du garnissage choisi, ou saisi si ``packing`` = 'personnalise'."""
    if model.packing != CUSTOM:
        if model.packing not in PACKINGS:
            raise PackedColumnError('garnissage %r absent de la table 1 de Stichlmair 1989' % (model.packing,))
        return PACKINGS[model.packing]
    positive(a_packing=model.a_packing, voidage=model.voidage)
    if model.voidage >= 1:
        raise PackedColumnError('porosité du garnissage inférieure à 1 exigée')
    if None in (model.C1, model.C2, model.C3):
        raise PackedColumnError('garnissage personnalisé : donner C1, C2 et C3')
    return model.a_packing, model.voidage, model.C1, model.C2, model.C3


def read_streams(model):
    """(m_gas, rho_gas, mu_gas, m_liquid, rho_liquid).

    Une entrée raccordée donne le débit et les propriétés ; les champs ne servent alors que si CoolProp ne sait
    pas calculer la propriété (viscosité d'un mélange, par exemple)."""
    out = []
    for port, flow, props in ((model.Gas_Inlet, 'm_gas', (('D', 'rho_gas'), ('V', 'mu_gas'))),
                              (model.Liquid_Inlet, 'm_liquid', (('D', 'rho_liquid'),))):
        linked = port.F is not None
        out.append(port.F if linked else getattr(model, flow))
        for key, name in props:
            v = None
            if linked:
                try:
                    v = ThermoPropsSI(key, 'P', port.P, 'H', port.h, port.fluid)
                except ValueError:
                    v = None
            out.append(getattr(model, name) if v is None else v)
    m_gas, rho_gas, mu_gas, m_liquid, rho_liquid = out
    positive(m_gas=m_gas, rho_gas=rho_gas, mu_gas=mu_gas, m_liquid=m_liquid, rho_liquid=rho_liquid)
    if rho_liquid <= rho_gas:
        raise PackedColumnError('liquide plus léger que le gaz : débits ou masses volumiques inversés')
    return m_gas, rho_gas, mu_gas, m_liquid, rho_liquid


def copy_outlets(model, dP):
    """Sorties raccordées : états d'entrée, le gaz perd ``dP`` à enthalpie constante."""
    for a, b, loss in ((model.Gas_Inlet, model.Gas_Outlet, dP), (model.Liquid_Inlet, model.Liquid_Outlet, 0.0)):
        if a.F is None:
            b.F = None
            continue
        b.fluid, b.F, b.P, b.h = a.fluid, a.F, a.P - loss, a.h


def check_viscosity(mu_liquid):
    """Rétention : corrélation vérifiée jusqu'à 5 cP environ (Stichlmair 1989, p. 23)."""
    if mu_liquid is not None and not 0 < mu_liquid <= 5e-3:
        raise PackedColumnError('viscosité du liquide %.3g Pa.s : corrélation de rétention vérifiée jusqu\'à 5 mPa.s'
                                % mu_liquid)


def flood_velocity(u_l, rho_g, rho_l, mu_g, packing):
    """Vitesse superficielle du gaz à l'engorgement (m/s) pour la vitesse de liquide ``u_l`` (``fluids``)."""
    a, eps, C1, C2, C3 = packing
    try:
        u = Stichlmair_flood(Vl=u_l, rhog=rho_g, rhol=rho_l, mug=mu_g, voidage=eps, specific_area=a, C1=C1, C2=C2,
                             C3=C3)
    except Exception:                       # solveur de fluids sans solution
        u = 0.0
    if not u > 0:
        raise PackedColumnError("vitesse d'engorgement non trouvée : débit de liquide (%.3g m/s) hors du domaine de ce "
                                "garnissage" % u_l)
    return u


def pressure_drop(u_g, u_l, rho_g, rho_l, mu_g, packing):
    """(perte de charge sèche, arrosée) en Pa/m (``fluids``), sous l'engorgement."""
    a, eps, C1, C2, C3 = packing
    dry = Stichlmair_dry(Vg=u_g, rhog=rho_g, mug=mu_g, voidage=eps, specific_area=a, C1=C1, C2=C2, C3=C3)
    if not dry > 0:
        raise PackedColumnError('frottement négatif : vitesse du gaz hors du domaine des constantes de ce garnissage')
    try:
        wet = Stichlmair_wet(Vg=u_g, Vl=u_l, rhog=rho_g, rhol=rho_l, mug=mu_g, voidage=eps, specific_area=a, C1=C1,
                             C2=C2, C3=C3)
    except Exception:                       # solveur de fluids : au-delà de l'engorgement, pas de racine réelle
        wet = 0.0
    if not dry <= wet < rho_l * G:
        raise PackedColumnError('perte de charge arrosée non trouvée : colonne engorgée')
    return dry, wet


def holdup(u_l, dP_wet, rho_l, packing):
    """Rétention de liquide (m3/m3), Stichlmair 1989, éq. 14 et 15."""
    a, eps = packing[:2]
    h0 = 0.555 * (u_l ** 2 * a / (G * eps ** 4.65)) ** (1 / 3)
    return h0 * (1 + 20 * (dP_wet / (rho_l * G)) ** 2)
