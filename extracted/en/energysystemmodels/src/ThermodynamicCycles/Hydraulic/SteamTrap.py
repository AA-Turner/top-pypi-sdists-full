# -*- coding: utf-8 -*-
"""Purgeur de vapeur EN LIGNE (modèle de COMPORTEMENT) : sépare le condensat
de la vapeur et le rejette vers le retour condensat ; s'il est défaillant
ouvert, il laisse aussi fuir de la vapeur vive.

    Inlet (vapeur humide) --> [ purgeur ] --> Outlet (vapeur sèche qui continue)
                                   |
                                   v Drain (condensat + fuite, à P_back)

RÉUTILISE, sans dupliquer :
* ``Fittings.Separator_Simple`` : séparation liquide/vapeur saturés au titre
  d'entrée (bilans de masse et d'énergie, refus d'une entrée monophasique) ;
* CoolProp (``ThermoPropsSI``) : débit de fuite par l'orifice, DÉTENTE
  ISENTROPIQUE de la vapeur saturée jusqu'à la pression de col,
  G = ρ(P, s₁) √(2 (h₁ − h(P, s₁))), maximisé sur P (débit critique) ou pris
  à P_back si la contre-pression dépasse la pression critique de col. Aucune
  corrélation recodée (pas de formule de Napier).

ÉTATS (``state``) :
* ``'ok'``          : condensat rejeté, aucune vapeur vive ne passe ;
* ``'failed_open'`` : orifice grand ouvert, fuite = G A (A = π d²/4) ;
* ``'leaking'``     : fuite partielle, fraction ``leak_area_fraction`` de A.
``leak_estimate`` : ``'high'`` (vapeur seule dans l'orifice) ou ``'low'``
(vapeur freinée par le condensat : estimation haute / 1,38, rapport des deux
estimations du Tableau 14.1 de Taplin pour 1/8" (3 175 / 2 300 = 1,380) et
1/2" (51 000 / 37 000 = 1,378)).

Modèle de COMPORTEMENT (matériel donné -> débits). Le DIMENSIONNEMENT
(capacité et facteur de sécurité) est un modèle distinct (règle de Zoheir :
design et consigne/bilan séparés).

VALIDATION (test/Hydraulic/test_purgeur_vapeur.py, 2026-12-02)
--------------------------------------------------------------
Taplin, *Boiler Plant and Distribution System Optimization Manual* 3e éd.
(2014), ch. 14, Tableau 14.1 p. 265 : coût annuel de la vapeur perdue par
un purgeur ouvert, vapeur à 100 psi, 5 $/1000 lb, 8 760 h. Estimation HAUTE
retrouvée : 1/8" 3 162 $ contre 3 175 (−0,4 %), 1/2" 50 588 $ contre 51 000
(−0,8 %). ÉCART DE LA SOURCE, DOCUMENTÉ : 1/4" haute publiée 16 600 $ alors
que la loi en d² de ses deux voisines (et la basse 9 250 = 4 × 2 300) donne
~12 700 ; le modèle rend 12 647 (−24 % de l'imprimé). Estimation BASSE
(÷ 1,38) : 2 291 / 9 164 / 36 658 $ contre 2 300 / 9 250 / 37 000 (< 1 %).
"""
from __future__ import annotations

import math

from scipy.optimize import minimize_scalar

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Fittings import Separator_Simple

#: rapport estimation haute / basse du Tableau 14.1 de Taplin (2014, p. 265)
TAPLIN_HIGH_OVER_LOW = 1.38
STATES = ('ok', 'failed_open', 'leaking')


class SteamTrapError(ValueError):
    """Spécification incomplète ou état non calculable."""


def steam_mass_flux(fluid, P1, h1, P_back):
    """Débit massique surfacique (kg/s/m²) d'une détente isentropique de
    l'état (P1, h1) vers P_back : critique (maximum de G sur la pression de
    col) si P_back est sous la pression de col, sinon G(P_back). Rend
    (G, P_col, critique)."""
    s1 = ThermoPropsSI('S', 'P', P1, 'H', h1, fluid)

    def G(P):
        h = ThermoPropsSI('H', 'P', P, 'S', s1, fluid)
        rho = ThermoPropsSI('D', 'P', P, 'S', s1, fluid)
        return rho * math.sqrt(max(2.0 * (h1 - h), 0.0))

    r = minimize_scalar(lambda P: -G(P), bounds=(0.2 * P1, 0.95 * P1),
                        method='bounded', options={'xatol': 1e-6 * P1})
    P_col = r.x
    if P_back <= P_col:
        return -r.fun, P_col, True
    return G(P_back), P_back, False


def annual_leak_cost(leak_kg_s, price_per_kg, hours=8760.0):
    """Coût annuel d'une fuite (même devise que ``price_per_kg``)."""
    return leak_kg_s * 3600.0 * hours * price_per_kg


class Object:
    INTERFACE = {
        'titre': 'Purgeur de vapeur',
        'entrees': ['Inlet'], 'sorties': ['Outlet', 'Drain'],
        'parametres': [
            {'k': 'P_back', 'l': 'Pression du retour condensat', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'orifice_diameter', 'l': "Diamètre de l'orifice", 'u': 'm', 'defaut': 0.00635},
            {'k': 'leak_area_fraction', 'l': "Part de l'orifice ouverte (fuite)", 'u': '-', 'defaut': 1.0},
        ],
        'choix': [
            {'k': 'state', 'l': 'État du purgeur', 'options': ['ok', 'failed_open', 'leaking'], 'defaut': 'ok'},
            {'k': 'leak_estimate', 'l': 'Estimation de la fuite', 'options': ['high', 'low'], 'defaut': 'high'},
        ],
        'resultats': [
            {'k': 'condensate_flow', 'l': 'Débit de condensat', 'u': 'kg/s'},
            {'k': 'leak_flow', 'l': 'Débit de vapeur vive perdue', 'u': 'kg/s'},
            {'k': 'mass_flux', 'l': 'Flux massique', 'u': 'kg/s/m2'},
            {'k': 'choked', 'l': 'Écoulement critique', 'u': '-'},
            {'k': 'x_in', 'l': "Titre vapeur à l'entrée", 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.Drain = FluidPort()
        self.P_back = None                 # Pa, pression du retour condensat
        self.orifice_diameter = None       # m (nécessaire si fuite)
        self.state = 'ok'
        self.leak_area_fraction = 1.0      # 'leaking' : part de l'orifice ouverte
        self.leak_estimate = 'high'        # 'high' | 'low' (Taplin Tableau 14.1)
        # résultats
        self.condensate_flow = None        # kg/s
        self.leak_flow = None              # kg/s de vapeur vive perdue
        self.mass_flux = None              # kg/s/m²
        self.choked = None
        self.x_in = None

    def calculate(self):
        if self.state not in STATES:
            raise SteamTrapError("state : %s" % ", ".join(STATES))
        if self.leak_estimate not in ('high', 'low'):
            raise SteamTrapError("leak_estimate : 'high' ou 'low'")
        if None in (self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.Inlet.F):
            raise SteamTrapError("Purgeur : Inlet (fluid, P, h, F) à spécifier")
        if self.P_back is None:
            raise SteamTrapError("Purgeur : P_back (retour condensat) à spécifier")
        f, P, h, F = self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.Inlet.F
        if not self.P_back < P:
            raise SteamTrapError("Purgeur : P_back doit être inférieure à la "
                                 "pression de la ligne")
        h_l = ThermoPropsSI('H', 'P', P, 'Q', 0, f)
        h_g = ThermoPropsSI('H', 'P', P, 'Q', 1, f)
        if h >= h_g:                       # vapeur sèche ou surchauffée : rien à purger
            m_liq, m_vap, h_vap, self.x_in = 0.0, F, h, 1.0
        elif h < h_l:                      # condensat seul (échangeur qui condense tout)
            m_liq, m_vap, h_vap, self.x_in, h_l = F, 0.0, h_g, 0.0, h
        else:
            sep = Separator_Simple.Object()
            sep.Inlet.fluid, sep.Inlet.P, sep.Inlet.h, sep.Inlet.F = f, P, h, F
            sep.calculate()
            m_liq, m_vap, h_vap, self.x_in = (sep.Outlet_liquid.F, sep.Outlet_vapor.F,
                                              sep.Outlet_vapor.h, sep.x)
        leak = 0.0
        self.mass_flux = self.choked = None
        if self.state != 'ok' and m_vap > 0:   # sans vapeur, rien à perdre par l'orifice
            if self.orifice_diameter is None:
                raise SteamTrapError("Purgeur défaillant : orifice_diameter à spécifier")
            frac = 1.0 if self.state == 'failed_open' else float(self.leak_area_fraction)
            if not 0.0 <= frac <= 1.0:
                raise SteamTrapError("leak_area_fraction hors de [0, 1]")
            G, _, self.choked = steam_mass_flux(f, P, h_vap, self.P_back)
            self.mass_flux = G
            leak = G * math.pi * self.orifice_diameter ** 2 / 4.0 * frac
            if self.leak_estimate == 'low':
                leak /= TAPLIN_HIGH_OVER_LOW
            if leak > m_vap:
                raise SteamTrapError("fuite (%.4g kg/s) supérieure au débit de vapeur "
                                     "(%.4g kg/s)" % (leak, m_vap))
        self.condensate_flow, self.leak_flow = m_liq, leak
        self.Outlet.fluid, self.Outlet.P, self.Outlet.h, self.Outlet.F = f, P, h_vap, m_vap - leak
        d = self.Drain
        d.fluid, d.P, d.F = f, self.P_back, m_liq + leak
        # laminage isenthalpique vers P_back : enthalpie de mélange
        d.h = (m_liq * h_l + leak * h_vap) / d.F if d.F > 0 else h_l
        return self


SteamTrap = Object
