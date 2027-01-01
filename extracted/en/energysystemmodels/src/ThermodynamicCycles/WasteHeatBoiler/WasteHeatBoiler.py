# -*- coding: utf-8 -*-
"""Chaudière de récupération existante : production de vapeur, conductances UA données (COMPORTEMENT).

Gaz chauds -> surchauffeur (facultatif) -> vaporiseur -> économiseur (facultatif) -> cheminée ; un niveau de pression,
ballon, purge continue. Les conductances viennent de ``WasteHeatBoilerDesign`` ou du constructeur.

    gaz          Q = Fg (1 - pertes) (h_entrée - h_sortie)                                              éq. 4-11, 4-16, 4-20
    surface      Q = UA dTlm, contre-courant (vaporiseur : température d'eau constante)                 éq. 4-12, 4-17, 4-22
    ballon       Q_vaporiseur = Fv [(h_vap - h_eau) + purge (h_liq - h_eau)] ; F_eau = Fv (1 + purge)
    hors régime  UA = UA_ref (Fg/Fg_ref)^0,65 (Fcp/Fcp_ref) ; surchauffeur x (Fv/Fv_ref)^0,15           éq. 4-13 à 4-23
                 Fcp = cp^0,33 k^0,67/mu^0,32, à la température moyenne du gaz dans la surface          éq. 4-15

La puissance d'une surface est écrite avec l'efficacité NUT à contre-courant de ``HEX.TwoStreamSteadyHEX`` et les débits de
capacité MOYENS de la surface : même résultat que la DTLM, cp du gaz variable. L'inconnue unique, le débit de vapeur, annule
l'écart de bilan du ballon (``residual``, mesuré).

PORTS : ``FG_Inlet`` / ``FG_Outlet`` (gaz), ``Inlet`` (eau alimentaire), ``Outlet`` (vapeur), ``Outlet_blowdown`` (purge,
liquide saturé, à relier à ``FlashTank``). Le débit d'eau est un RÉSULTAT (régulation de niveau) : ``Inlet.F`` n'est pas lu.
Gaz : tout fluide de ``FluidPort`` ; fumées en mélange CoolProp, par exemple
``HEOS::Nitrogen[0.75]&Oxygen[0.15]&Water[0.07]&CarbonDioxide[0.03]`` (fractions molaires). Le mélange « gaz humide » à cinq
espèces a un cp CONSTANT : -8 % à 480 °C, à éviter ici.

REFUS : gaz pas plus chaud que la saturation ; économiseur vaporisant (l'eau atteint la saturation avant sa sortie) ; eau
alimentaire non liquide ou sous la pression du ballon ; purge ou pertes hors domaine.

SOURCES (``references()``) : Ganapathy 1991, *Waste Heat Boiler Deskbook*, ch. 4 p. 210 à 232 ; Ganapathy 2003, *Industrial
Boilers and Heat Recovery Steam Generators*, Q8.34 et Q8.35a.

VALIDATION (test/Reference/test_vb125_waste_heat_boiler.py), calculé / publié
    Ganapathy 1991, figure 4-3 p. 219, cas 2 (HORS DIMENSIONNEMENT : gaz 165 000 lb/h à 840 °F, 456 psig), UA du cas 1 :
        vapeur 17 685 / 17 822 lb/h (-0,8 %) à 633 / 634 °F ; gaz 794, 480, 382 / 793, 480, 381 °F ; eau 458 / 458 °F ;
        surchauffeur 2,05 / 2,08, vaporiseur 13,54 / 13,61, économiseur 4,15 / 4,19 MMBtu/h.
    Figure 4-4 p. 219, cas 3 (gaz de post-combustion 165 434 lb/h à 1 035 °F, 464 psig) :
        25 890 / 25 963 lb/h (-0,3 %) à 677 / 677 °F ; gaz 955, 490, 362 / 954, 490, 362 °F ; eau 436 / 436 °F.
    Figure 4-7 p. 232, exemple 2 avec feu (gaz à 1 289 puis 1 714 °F, vapeur saturée 200 psig) :
        39 967 / 40 029 et 60 245 / 60 128 lb/h ; cheminée 315 / 315 et 311 / 310 °F ; eau 336 / 336 et 314 / 315 °F.
    Ganapathy 2003, Q8.35a (165 000 lb/h à 880 °F, 150 psig), UA de Q8.34 : 24 767 / 25 310 lb/h (-2,1 %), gaz 388 / 388
        puis 301 / 301 °F, eau 364,5 / 366 °F. ÉCART DÉCLARÉ : la source garde un cp constant de 0,27 au vaporiseur (0,2645
        calculé) et arrondit l'eau à la saturation.

LIMITES : un niveau de pression, pas de brûleur (donner le gaz APRÈS combustion d'appoint), pas de désurchauffe ni de
soutirage de vapeur saturée, pas de rayonnement direct (la source exclut les foyers rayonnants), pertes de charge imposées,
point de rosée acide non contrôlé.
"""
import math

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort import composition as melange
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.HEX.TwoStreamSteadyHEX import effectiveness
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: Exposants des éq. 4-13, 4-19 et 4-23 (débit de gaz) et 4-13 (débit de vapeur, surchauffeur)
GAS_FLOW_EXPONENT = 0.65
STEAM_FLOW_EXPONENT = 0.15
#: Points de la table h(T) du gaz ; écart à la propriété directe mesuré < 1e-6 (test)
N_TABLE = 25


class WasteHeatBoilerError(ValueError):
    """Donnée impossible ou régime que la source ne traite pas."""


# ------------------------------------------------------------------ aides communes aux deux classes
def check_common(m):
    """Contrôle des données communes au dimensionnement et au comportement."""
    for name, v in (('P_drum', m.P_drum), ('FG_Inlet.F', m.FG_Inlet.F), ('FG_Inlet.P', m.FG_Inlet.P)):
        if v is None or not v > 0:
            raise WasteHeatBoilerError("%s : valeur > 0 exigée (reçu %r)" % (name, v))
    for name, v, top in (('blowdown_ratio', m.blowdown_ratio, 1.0), ('heat_loss', m.heat_loss, 1.0),
                         ('dP_superheater', m.dP_superheater, m.P_drum), ('dP_gas', m.dP_gas, m.FG_Inlet.P)):
        if v is None or not 0 <= v < top:
            raise WasteHeatBoilerError("%s : valeur de 0 à %g exclu exigée (reçu %r)" % (name, top, v))
    for name, p in (('FG_Inlet', m.FG_Inlet), ('Inlet', m.Inlet)):
        if p.fluid is None or p.P is None or p.h is None:
            raise WasteHeatBoilerError("%s : fluide, pression et enthalpie exigés" % name)
    if m.Inlet.P < m.P_drum * (1 - 1e-9):
        raise WasteHeatBoilerError("eau alimentaire à %.2f bar, sous la pression du ballon (%.2f bar)"
                                   % (m.Inlet.P / 1e5, m.P_drum / 1e5))


class Water:
    """Enthalpies de l'eau et de la vapeur à la pression du ballon."""

    def __init__(self, m):
        self.fluid, self.P = m.Inlet.fluid, m.P_drum
        if self.P >= ThermoPropsSI('PCRIT', 'P', self.P, 'T', 400.0, self.fluid):
            raise WasteHeatBoilerError("ballon à %.0f bar : au-delà de la pression critique" % (self.P / 1e5))
        self.T_sat = ThermoPropsSI('T', 'P', self.P, 'Q', 0, self.fluid)
        self.h_f = ThermoPropsSI('H', 'P', self.P, 'Q', 0, self.fluid)
        self.h_g = ThermoPropsSI('H', 'P', self.P, 'Q', 1, self.fluid)
        self.h_in = m.Inlet.h
        self.T_in = self.T(self.h_in)
        if self.h_in >= self.h_f:
            raise WasteHeatBoilerError("eau alimentaire à %.1f °C : déjà à saturation (ballon à %.1f °C)"
                                       % (self.T_in - 273.15, self.T_sat - 273.15))

    def T(self, h, P=None):
        return ThermoPropsSI('T', 'P', P or self.P, 'H', h, self.fluid)

    def h(self, T, P=None):
        return ThermoPropsSI('H', 'P', P or self.P, 'T', T, self.fluid)


class Gas:
    """Enthalpie du gaz tabulée entre l'eau la plus froide et l'entrée (une propriété de mélange coûte ~30 ms)."""

    def __init__(self, port, T_low, heat_loss):
        self.fluid, self.P = port.fluid, port.P
        if self.fluid == 'mixture' and getattr(port, 'composition', None):
            self.fluid = dict(fluid='mixture', backend='mixture', composition=dict(port.composition),
                              phase=getattr(port, '_mix_phase', 'auto'), eos=getattr(port, '_mix_eos', 'internal'))
        elif self.fluid == 'humid_gas_mixture':
            self.fluid = dict(port.composition)
        self.T_in = ThermoPropsSI('T', 'P', self.P, 'H', port.h, self.fluid)
        self.h_in = port.h
        self.F = port.F * (1.0 - heat_loss)            # facteur hlf de la source
        if self.T_in <= T_low:
            raise WasteHeatBoilerError("gaz à %.1f °C, pas plus chaud que l'eau (%.1f °C) : aucune récupération"
                                       % (self.T_in - 273.15, T_low - 273.15))
        self.grid = np.linspace(T_low, self.T_in, N_TABLE)
        values = [ThermoPropsSI('H', 'P', self.P, 'T', t, self.fluid) for t in self.grid]
        self.h = CubicSpline(self.grid, values)
        self.T = CubicSpline(values, self.grid)
        self._factor = None

    def factor(self, T):
        """Fcp = cp^0,33 k^0,67/mu^0,32 (SI), éq. 4-15 ; tabulé sur 9 points."""
        if self._factor is None:
            try:
                grid = self.grid[::3]
                self._factor = CubicSpline(grid, [
                    ThermoPropsSI('C', 'P', self.P, 'T', t, self.fluid) ** 0.33
                    * ThermoPropsSI('L', 'P', self.P, 'T', t, self.fluid) ** 0.67
                    / ThermoPropsSI('V', 'P', self.P, 'T', t, self.fluid) ** 0.32 for t in grid])
            except ValueError as e:
                raise WasteHeatBoilerError("viscosité ou conductivité du gaz non calculable (%s) : laisser vides les facteurs "
                                           "de propriétés de référence" % e)
        return float(self._factor(T))


def lmtd(d1, d2):
    return d1 if abs(d1 - d2) < 1e-9 * abs(d1) else (d1 - d2) / math.log(d1 / d2)


def set_outlets(m, water, F_steam, h_steam, h_gas_out):
    """Ports de sortie et grandeurs de synthèse communes."""
    m.steam_flow = F_steam
    m.blowdown_flow = m.blowdown_ratio * F_steam
    m.feedwater_flow = F_steam + m.blowdown_flow
    for port, F, h, P in ((m.Outlet, F_steam, h_steam, m.P_drum - m.dP_superheater),
                          (m.Outlet_blowdown, m.blowdown_flow, water.h_f, m.P_drum)):
        port.fluid = water.fluid
        port.h, port.F, port.P = h, F, P
    out = m.FG_Outlet
    out.fluid = m.FG_Inlet.fluid
    melange.carry(m.FG_Inlet, out)
    out.h, out.F, out.P = float(h_gas_out), m.FG_Inlet.F, m.FG_Inlet.P - m.dP_gas
    m.T_sat = water.T_sat
    m.Q_total = m.Q_superheater + m.Q_evaporator + m.Q_economizer
    m.Q_loss = m.FG_Inlet.F * (m.FG_Inlet.h - out.h) * m.heat_loss
    m.pinch = m.T_gas_evaporator - water.T_sat
    m.approach = water.T_sat - m.T_water_economizer


def results_table(m):
    return build_df(m, {
        'Vapeur produite (t/h)': 3.6 * m.steam_flow, 'Température de vapeur (°C)': m.T_steam - 273.15,
        'Eau alimentaire (t/h)': 3.6 * m.feedwater_flow, 'Purge (t/h)': 3.6 * m.blowdown_flow,
        'Puissance récupérée (kW)': m.Q_total / 1e3, 'Surchauffeur (kW)': m.Q_superheater / 1e3,
        'Vaporiseur (kW)': m.Q_evaporator / 1e3, 'Économiseur (kW)': m.Q_economizer / 1e3,
        'Gaz après surchauffeur (°C)': m.T_gas_superheater - 273.15,
        'Gaz après vaporiseur (°C)': m.T_gas_evaporator - 273.15, 'Gaz à la cheminée (°C)': m.T_gas_out - 273.15,
        'Pincement (K)': m.pinch, 'Approche (K)': m.approach})


class Object:
    INTERFACE = {
        'titre': 'Chaudière de récupération (existante)',
        'entrees': ['FG_Inlet', 'Inlet'], 'sorties': ['FG_Outlet', 'Outlet', 'Outlet_blowdown'],
        'parametres': [
            {'k': 'P_drum', 'l': 'Pression du ballon (absolue)', 'u': 'Pa', 'defaut': None},
            {'k': 'UA_superheater', 'l': 'Conductance du surchauffeur (vide = sans surchauffeur)', 'u': 'W/K', 'defaut': None},
            {'k': 'UA_evaporator', 'l': 'Conductance du vaporiseur', 'u': 'W/K', 'defaut': None},
            {'k': 'UA_economizer', 'l': 'Conductance de l’économiseur (vide = sans économiseur)', 'u': 'W/K', 'defaut': None},
            {'k': 'blowdown_ratio', 'l': 'Purge continue / débit de vapeur', 'u': '', 'defaut': 0.02},
            {'k': 'heat_loss', 'l': 'Pertes / chaleur cédée par le gaz', 'u': '', 'defaut': 0.01},
            {'k': 'dP_superheater', 'l': 'Perte de charge du surchauffeur', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'dP_gas', 'l': 'Perte de charge côté gaz', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'F_gas_ref', 'l': 'Débit de gaz de référence des UA (vide = UA inchangés)', 'u': 'kg/s', 'defaut': None},
            {'k': 'F_steam_ref', 'l': 'Débit de vapeur de référence (surchauffeur)', 'u': 'kg/s', 'defaut': None},
            {'k': 'gas_factor_superheater', 'l': 'Facteur de propriétés de référence, surchauffeur', 'u': '', 'defaut': None},
            {'k': 'gas_factor_evaporator', 'l': 'Facteur de propriétés de référence, vaporiseur', 'u': '', 'defaut': None},
            {'k': 'gas_factor_economizer', 'l': 'Facteur de propriétés de référence, économiseur', 'u': '', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'steam_flow', 'l': 'Vapeur produite', 'u': 'kg/s'},
            {'k': 'T_steam', 'l': 'Température de la vapeur', 'u': 'K'},
            {'k': 'feedwater_flow', 'l': 'Eau alimentaire', 'u': 'kg/s'},
            {'k': 'blowdown_flow', 'l': 'Purge continue', 'u': 'kg/s'},
            {'k': 'Q_total', 'l': 'Puissance récupérée', 'u': 'W'},
            {'k': 'Q_superheater', 'l': 'Puissance du surchauffeur', 'u': 'W'},
            {'k': 'Q_evaporator', 'l': 'Puissance du vaporiseur', 'u': 'W'},
            {'k': 'Q_economizer', 'l': 'Puissance de l’économiseur', 'u': 'W'},
            {'k': 'Q_loss', 'l': 'Pertes', 'u': 'W'},
            {'k': 'T_gas_superheater', 'l': 'Gaz après surchauffeur', 'u': 'K'},
            {'k': 'T_gas_evaporator', 'l': 'Gaz après vaporiseur', 'u': 'K'},
            {'k': 'T_gas_out', 'l': 'Gaz à la cheminée', 'u': 'K'},
            {'k': 'T_water_economizer', 'l': 'Eau en sortie d’économiseur', 'u': 'K'},
            {'k': 'T_sat', 'l': 'Saturation au ballon', 'u': 'K'},
            {'k': 'pinch', 'l': 'Pincement', 'u': 'K'},
            {'k': 'approach', 'l': 'Approche', 'u': 'K'},
            {'k': 'residual', 'l': 'Résidu du bilan du ballon', 'u': ''}],
        'exemple_entrees': [
            {'fluide': 'HEOS::Nitrogen[0.75]&Oxygen[0.15]&Water[0.07]&CarbonDioxide[0.03]', 'debit_kg_s': 18.9, 't_c': 482.0,
             'p_bar': 1.013},
            {'fluide': 'Water', 'debit_kg_s': 2.4, 't_c': 115.6, 'p_bar': 33.0}]}

    def __init__(self):
        self.Timestamp = None
        self.FG_Inlet, self.Inlet = FluidPort(), FluidPort()
        self.FG_Outlet, self.Outlet, self.Outlet_blowdown = FluidPort(), FluidPort(), FluidPort()
        self.P_drum = self.UA_superheater = self.UA_evaporator = self.UA_economizer = None
        self.blowdown_ratio, self.heat_loss = 0.02, 0.01
        self.dP_superheater = self.dP_gas = 0.0
        self.F_gas_ref = self.F_steam_ref = None
        self.gas_factor_superheater = self.gas_factor_evaporator = self.gas_factor_economizer = None
        clear_results(self)

    # -------------------------------------------------------------- une surface
    def _duty(self, name, gas, h_gas, F_cold, h_cold, T_cold, F_steam, h_hot=None):
        """Puissance d'une surface ; ``F_cold`` None au vaporiseur ; ``T_cold(h)`` et ``h_hot(T)`` : fluide froid."""
        UA_ref = getattr(self, 'UA_' + name)
        if F_cold == 0:
            return 0.0
        if self.F_gas_ref:
            UA_ref = UA_ref * (self.FG_Inlet.F / self.F_gas_ref) ** GAS_FLOW_EXPONENT
        if name == 'superheater' and self.F_steam_ref:
            UA_ref = UA_ref * (F_steam / self.F_steam_ref) ** STEAM_FLOW_EXPONENT
        factor_ref = getattr(self, 'gas_factor_' + name)
        Tg1, Tc1 = float(gas.T(h_gas)), T_cold(h_cold)
        Q_max = gas.F * (h_gas - float(gas.h(Tc1)))
        if F_cold is not None:                     # le fluide froid ne dépasse pas la température du gaz à l'entrée
            Q_max = min(Q_max, F_cold * (h_hot(Tg1) - h_cold))
        if not Q_max > 0:
            return 0.0

        def gap(Q):
            Tg2 = float(gas.T(h_gas - Q / gas.F))
            UA = UA_ref * (gas.factor(0.5 * (Tg1 + Tg2)) / factor_ref if factor_ref else 1.0)
            C_gas, C_star = Q / (Tg1 - Tg2), 0.0
            C_min = C_gas
            if F_cold is not None:
                C_cold = Q / max(T_cold(h_cold + Q / F_cold) - Tc1, 1e-9)
                C_min, C_star = min(C_gas, C_cold), min(C_gas, C_cold) / max(C_gas, C_cold)
            return effectiveness(UA / C_min, C_star) * C_min * (Tg1 - Tc1) / Q - 1.0
        if gap(Q_max) > -1e-9:                     # surface surabondante : efficacité 1
            return Q_max
        return brentq(gap, 1e-6 * Q_max, Q_max, xtol=1e-9 * Q_max, rtol=1e-12)

    def _profile(self, F_steam, gas, water):
        """Puissances et enthalpies pour un débit de vapeur supposé."""
        P_steam = self.P_drum - self.dP_superheater         # T_cold n'est lue qu'aux deux extrémités
        Q1 = 0.0
        if self.UA_superheater:
            Q1 = self._duty('superheater', gas, gas.h_in, F_steam, water.h_g,
                            lambda h: water.T(h, P_steam) if h > water.h_g else water.T_sat, F_steam,
                            lambda T: water.h(T, P_steam))
        h2 = gas.h_in - Q1 / gas.F
        Q2 = self._duty('evaporator', gas, h2, None, water.h_f, lambda h: water.T_sat, F_steam)
        h3, h_w, Q3 = h2 - Q2 / gas.F, water.h_in, 0.0
        if self.UA_economizer:
            F_water = F_steam * (1 + self.blowdown_ratio)
            Q3 = self._duty('economizer', gas, h3, F_water, water.h_in, water.T, F_steam,
                            lambda T: water.h(T) if T > water.T_sat + 1e-6 else water.h_g)
            h_w += Q3 / F_water
        need = F_steam * ((water.h_g - h_w) + self.blowdown_ratio * (water.h_f - h_w))
        return Q1, Q2, Q3, h2, h3, h_w, (Q2 - need) / Q2

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_common(self)
        if self.UA_evaporator is None:
            raise WasteHeatBoilerError("UA_evaporator : exigée (dimensionnement : WasteHeatBoilerDesign)")
        for name in ('UA_superheater', 'UA_evaporator', 'UA_economizer', 'F_gas_ref', 'F_steam_ref',
                     'gas_factor_superheater', 'gas_factor_evaporator', 'gas_factor_economizer'):
            v = getattr(self, name)
            if v is not None and not v > 0:
                raise WasteHeatBoilerError("%s : valeur > 0 exigée, ou vide (reçu %r)" % (name, v))
        water = Water(self)
        gas = Gas(self.FG_Inlet, water.T_in, self.heat_loss)
        if gas.T_in <= water.T_sat:
            raise WasteHeatBoilerError("gaz à %.1f °C, pas plus chaud que la saturation au ballon (%.1f °C) : pas de vapeur"
                                       % (gas.T_in - 273.15, water.T_sat - 273.15))
        # majorant : tout le gaz refroidi jusqu'à l'eau alimentaire (vrai aussi si l'économiseur vaporise)
        F_max = gas.F * (gas.h_in - float(gas.h(water.T_in))) / (water.h_g - water.h_in)
        F = brentq(lambda f: self._profile(f, gas, water)[-1], 1e-4 * F_max, F_max, xtol=1e-9 * F_max, rtol=1e-12)
        Q1, Q2, Q3, h2, h3, h_w, self.residual = self._profile(F, gas, water)
        if h_w >= water.h_f:
            raise WasteHeatBoilerError(
                "économiseur vaporisant : l'eau atteint la saturation (%.1f °C) avant sa sortie, titre %.3f ; augmenter "
                "l'approche au dimensionnement ou réduire UA_economizer"
                % (water.T_sat - 273.15, (h_w - water.h_f) / (water.h_g - water.h_f)))
        self.Q_superheater, self.Q_evaporator, self.Q_economizer = Q1, Q2, Q3
        self.T_gas_superheater, self.T_gas_evaporator = float(gas.T(h2)), float(gas.T(h3))
        h_out = h3 - Q3 / gas.F
        self.T_gas_out, self.T_water_economizer = float(gas.T(h_out)), water.T(h_w)
        h_steam = water.h_g + Q1 / F
        self.T_steam = water.T(h_steam, self.P_drum - self.dP_superheater)
        set_outlets(self, water, F, h_steam, h_out)
        self.df = results_table(self)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ganapathy_1991', chapter='4', page='210 à 232', note='éq. 4-11 à 4-24, figures 4-2 à 4-4 et 4-7'),
            cite('ganapathy_2003', chapter='8', note='Q8.34 et Q8.35a')]
