# -*- coding: utf-8 -*-
"""Venturi, diaphragme ou débitmètre à coin sur liquide visqueux : C variable avec le Reynolds (COMPORTEMENT).

``DifferentialPressureMeter`` applique les coefficients ISO 5167, constants pour un Venturi : à Re = 100, C vaut 0,727 et non
0,995. Cette classe prend C(Re) dans les tables de Hollingshead et al. 2011, de Re = 1 à 5e7.

    m = C(Re_D) A_col [2 rho dP/(1 - beta^4)]^0,5        A_col = beta^2 pi D^2/4,  Re_D = 4 m/(pi D mu)

``mode='debit'`` : dP mesurée -> débit (équation implicite en Re, résolue). ``mode='dp'`` : débit -> dP.

    organe              beta admis         ``d``                      C(Re)
    venturi_lisse       0,661              col                        table 4, par ``fluids``
    venturi_aretes      0,661              col                        table 4, valeurs de l'article
    venturi_024         0,24               col                        table 4, valeurs de l'article
    diaphragme          0,50 à 0,70        orifice                    table 5, par ``fluids``
    coin                0,5023 à 0,611     hauteur libre H            table 6, par ``fluids`` ; beta par l'éq. 4

SOURCE (``references()``) : Hollingshead, Johnson, Barfuss et Spall 2011, tables 4 à 6 p. 564, éq. 3 et 4 p. 561.

VALIDATION (test/Reference/test_vb129_low_reynolds_meter.py), calculé / publié
    Exemple p. 565 : coin H/D = 0,4, D = 15,41 cm, huile à 2,64e-4 m2/s, 1,27 cm d'eau : beta 0,6112 / 0,6111 ;
        2,479 / 2,475 L/s ; C 0,661 / 0,66. (L'article ne donne pas rho ; son débit de départ, 2,625 L/s, impose 1 000 kg/m3.)
    Tables 4 à 6 : C rendu à 0,0015 près pour les Venturis et les diaphragmes 0,60 à 0,70 ; au pire 0,003 pour 0,50, 0,005 pour
        le coin 0,5023 et 0,007 pour le coin 0,611 à Re = 1e5.
    ``fluids`` 1.3.1 donne 0,940 et 0,947 au Venturi à arêtes pour Re = 2 000 et 3 000 ; l'article imprime 0,930 et 0,937 :
        les valeurs de l'article sont retenues.

LIMITES
    * Liquide seulement (détente non comptée) ; Re hors de [1 ; 5e7] et beta hors des essais : refusés.
    * C vient de calculs CFD, à 3 % au plus des essais des auteurs (p. 561) ; essais de Re = 3 980 à 506 000 pour les Venturis
      (p. 562).
    * Perte permanente : la source n'en donne pas. À partir de Re = 75 000 elle vient de ``fluids`` (ISO 5167) selon
      l'organe ; sinon elle se saisit (``dP_permanent_impose`` ; elle ne peut pas dépasser la dP mesurée).
"""
import math

import numpy as np
from fluids import flow_meter as _fm
from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic.fluid_regime import detect_regime
from ThermodynamicCycles.Metering.DifferentialPressureMeter import (
    DifferentialPressureMeterError, PermanentLossUnknownError)
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

RE_MIN, RE_MAX = 1.0, 5.0e7
#: « the discharge coefficient remains constant (varying less than 1%) for 75,000 <= Re », p. 561
RE_CONSTANT = 7.5e4
#: Table 4, p. 564 : Re, C du Venturi à arêtes (beta 0,661), C du Venturi beta 0,24
VENTURI_TABLE = ((1, .146, .254), (5, .300, .458), (10, .401, .540), (20, .498, .621), (30, .554, .665), (40, .596, .694),
                 (60, .650, .734), (80, .688, .758), (100, .715, .774), (200, .801, .831), (300, .841, .855), (500, .883, .879),
                 (1000, .914, .913), (2000, .930, .933), (3000, .937, .943), (5000, .944, .959), (1e4, .952, .962),
                 (3e4, .959, .969), (5e4, .962, .970), (7.5e4, .963, .971), (1e5, .965, .971), (1e6, .967, .973),
                 (1e7, .967, .974), (5e7, .967, .974))
#: organe -> (beta minimal, beta maximal, type de ``fluids`` ou colonne de VENTURI_TABLE)
METERS = {'venturi_lisse': (0.661, 0.661, 'Hollingshead venturi smooth'), 'venturi_aretes': (0.661, 0.661, 1),
          'venturi_024': (0.24, 0.242, 2), 'diaphragme': (0.50, 0.70, 'Hollingshead orifice'),
          'coin': (0.5023, 0.611, 'Hollingshead wedge')}
#: tolérance sur beta : arrondi des valeurs imprimées
BETA_TOL = 0.002


def discharge_coefficient(meter, D, d, Re):
    """C(Re) de l'organe : tables 4 à 6 de Hollingshead et al. 2011, interpolées selon ln(Re)."""
    if not RE_MIN * (1 - 1e-9) <= Re <= RE_MAX * (1 + 1e-9):
        raise DifferentialPressureMeterError("Re = %.3g : tables de Re = 1 à 5e7" % Re)
    kind = METERS[meter][2]
    if isinstance(kind, int):
        return float(np.interp(math.log(Re), [math.log(r[0]) for r in VENTURI_TABLE], [r[kind] for r in VENTURI_TABLE]))
    # rho = mu = 1 : seul Re intervient ; epsilon, sans objet pour un liquide, est imposé à 1
    return _fm.differential_pressure_meter_C_epsilon(
        D=D, D2=d, m=Re * math.pi * D / 4.0, P1=1e5, P2=9e4, rho=1.0, mu=1.0, k=1.3, meter_type=kind,
        epsilon_specified=1.0)[0]


class Object:
    INTERFACE = {
        'titre': 'Débitmètre à pression différentielle, bas Reynolds', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre intérieur de conduite', 'u': 'm', 'defaut': None},
            {'k': 'd', 'l': "Diamètre du col ou de l'orifice (coin : hauteur libre)", 'u': 'm', 'defaut': None},
            {'k': 'dP', 'l': 'Pression différentielle mesurée (mode debit)', 'u': 'Pa', 'defaut': None},
            {'k': 'mu_impose', 'l': 'Viscosité dynamique mesurée (vide = CoolProp)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'rho_impose', 'l': 'Masse volumique mesurée (vide = CoolProp)', 'u': 'kg/m3', 'defaut': None},
            {'k': 'dP_permanent_impose', 'l': 'Perte permanente imposée', 'u': 'Pa', 'defaut': None}],
        'choix': [{'k': 'meter', 'l': 'Organe',
                   'options': ['venturi_lisse', 'venturi_aretes', 'venturi_024', 'diaphragme', 'coin'],
                   'defaut': 'venturi_lisse'},
                  {'k': 'mode', 'l': 'Calcul', 'options': ['debit', 'dp'], 'defaut': 'dp'}],
        'resultats': [
            {'k': 'm_dot', 'l': 'Débit-masse', 'u': 'kg/s'},
            {'k': 'V_dot', 'l': 'Débit-volume', 'u': 'm3/s'},
            {'k': 'dP_meter', 'l': 'Pression différentielle', 'u': 'Pa'},
            {'k': 'C', 'l': 'Coefficient de décharge', 'u': ''},
            {'k': 'beta', 'l': 'Rapport des diamètres', 'u': ''},
            {'k': 'Re_D', 'l': 'Reynolds de conduite', 'u': ''},
            {'k': 'dP_permanent', 'l': 'Perte de charge permanente', 'u': 'Pa'}],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 2.479, 't_c': 20.0, 'p_bar': 3.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.D = self.d = self.dP = self.mu_impose = self.rho_impose = self.dP_permanent_impose = None
        self.meter, self.mode = 'venturi_lisse', 'dp'
        clear_results(self)

    def _properties(self):
        p = self.Inlet
        if p.P is None or p.h is None or p.fluid is None:
            raise DifferentialPressureMeterError("Inlet : fluide, pression et enthalpie exigés")
        for name in ('mu_impose', 'rho_impose'):
            v = getattr(self, name)
            if v is not None and not v > 0:
                raise DifferentialPressureMeterError("%s : valeur > 0 exigée (reçu %r)" % (name, v))
        regime = detect_regime(p.fluid, p.P, p.h).regime
        if regime != 'liquid':
            raise DifferentialPressureMeterError("liquide exigé (état d'entrée %r)" % regime)
        rho = self.rho_impose or ThermoPropsSI('D', 'P', p.P, 'H', p.h, p.fluid)
        return rho, self.mu_impose or ThermoPropsSI('V', 'P', p.P, 'H', p.h, p.fluid)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.meter not in METERS:
            raise DifferentialPressureMeterError("organe %r inconnu : %s" % (self.meter, ', '.join(METERS)))
        if self.mode not in ('debit', 'dp'):
            raise DifferentialPressureMeterError("mode : 'debit' ou 'dp'")
        if self.D is None or self.d is None or not 0 < self.d < self.D:
            raise DifferentialPressureMeterError('0 < d < D exigé')
        beta = _fm.diameter_ratio_wedge_meter(D=self.D, H=self.d) if self.meter == 'coin' else self.d / self.D
        low, high = METERS[self.meter][:2]
        if not low - BETA_TOL <= beta <= high + BETA_TOL:
            raise DifferentialPressureMeterError("%s : beta = %.4f, tables de %.4g à %.4g" % (self.meter, beta, low, high))
        rho, mu = self._properties()
        re_of_m = 4.0 / (math.pi * self.D * mu)
        A_col = beta ** 2 * math.pi * self.D ** 2 / 4.0

        def C(m):
            return discharge_coefficient(self.meter, self.D, self.d, m * re_of_m)
        if self.mode == 'debit':
            if self.dP is None or not 0 < self.dP < self.Inlet.P:
                raise DifferentialPressureMeterError('0 < dP < P amont exigé')
            ideal = A_col * math.sqrt(2.0 * rho * self.dP / (1.0 - beta ** 4))         # débit à C = 1
            m_low, m_high = RE_MIN / re_of_m, min(ideal, RE_MAX / re_of_m)
            if not m_low < m_high or C(m_low) * ideal < m_low or C(m_high) * ideal > m_high * (1 + 1e-12):
                raise DifferentialPressureMeterError("cette dP donne un Reynolds hors des tables (1 à 5e7)")
            m, dP = brentq(lambda x: C(x) * ideal - x, m_low, m_high, rtol=1e-13), self.dP
        else:
            m = self.Inlet.F
            if m is None or not m > 0:
                raise DifferentialPressureMeterError("débit d'entrée > 0 exigé")
            dP = (m / (C(m) * A_col)) ** 2 * (1.0 - beta ** 4) / (2.0 * rho)
            if not dP < self.Inlet.P:
                raise DifferentialPressureMeterError('débit impossible : la dP dépasserait la pression amont')
        self.m_dot, self.V_dot, self.dP_meter, self.beta = m, m / rho, dP, beta
        self.Re_D, self.C = m * re_of_m, C(m)
        self.dP_permanent = self._permanent_loss()
        self.Outlet.fluid, self.Outlet.h = self.Inlet.fluid, self.Inlet.h
        self.Outlet.F, self.Outlet.P = m, self.Inlet.P - self.dP_permanent
        self.df = build_df(self, {
            'Organe': self.meter, 'Débit-masse (kg/s)': m, 'Débit-volume (m3/s)': self.V_dot, 'dP mesurée (Pa)': dP,
            'C (-)': self.C, 'beta (-)': beta, 'Re_D (-)': self.Re_D, 'Perte permanente (Pa)': self.dP_permanent})

    def _permanent_loss(self):
        given, P1 = self.dP_permanent_impose, self.Inlet.P
        if given is not None:
            if not 0 <= given <= self.dP_meter * (1 + 1e-9):
                raise DifferentialPressureMeterError("perte permanente entre 0 et la dP mesurée (%.4g Pa) exigée" % self.dP_meter)
            return given
        if self.Re_D < RE_CONSTANT:
            raise PermanentLossUnknownError(
                "perte permanente non publiée pour %s à Re = %.3g : saisir dP_permanent_impose (au plus la dP mesurée, %.4g Pa)"
                % (self.meter, self.Re_D, self.dP_meter))
        if self.meter == 'diaphragme':
            return _fm.dP_orifice(self.D, self.d, P1, P1 - self.dP_meter, self.C)
        if self.meter == 'coin':
            return _fm.dP_wedge_meter(self.D, self.d, P1, P1 - self.dP_meter)
        return _fm.dP_venturi_tube(self.D, self.d, P1, P1 - self.dP_meter)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('hollingshead_2011', table='4 à 6', page='561, 564, 565', note='éq. 3 et 4, exemple du coin')]
