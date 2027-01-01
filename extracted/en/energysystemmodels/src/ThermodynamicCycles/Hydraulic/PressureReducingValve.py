# -*- coding: utf-8 -*-
"""Détendeur autonome existant : pression aval tenue à la consigne, dans la limite de son Kvs (COMPORTEMENT, gaz et vapeur).

    W = 31,6 Fp Kv Y (x P1 rho1)^0,5       Y = 1 - x/(3 Fg xT)      x = dP/P1, borné à Fg xT (écoulement critique)
    (W kg/h, P1 bar absolus, rho1 kg/m3 ; Fg = k/1,4)

* 'régulée' : le Kv nécessaire tient dans le Kvs ; la pression aval est ``P_out_set`` et ``load`` = Kv/Kvs ;
* 'grande ouverte' : le Kvs ne suffit plus, ou l'amont est sous la consigne ; la pression aval est celle que donne le
  Kvs à ce débit. Un débit supérieur au débit critique du Kvs est refusé (``ChokedFlowError``).

Le détendeur ne prélève ni chaleur ni travail : la température aval est celle de la détente isenthalpe
(``Expansion_Valve``), effet Joule-Thomson compris.

EXISTANT NON REPRIS ICI : ``Expansion_Valve`` (pression aval imposée, sans Kv), ``network.ControlledValveElement`` 'PRV'
(consigne dans un réseau d'EAU, solveur nodal), ``SteamLetdownStation`` (détente puis désurchauffe), ``GeneralValve`` (Kv d'un
liquide). Le facteur Y, le critère critique et Fg viennent de ``control_valve``.

SOURCES (``references()``) : ANSI/ISA-75.01.01-2002 (CEI 60534-2-1 modifiée), éq. 6 p. 16, table 1 p. 25 (N6), table 2 p. 26
(xT usuels : soupape à cage 0,70 à 0,75, clapet profilé 0,72), § 8.7 p. 23, exemple 3 p. 59 à 64 ; Fisher 2001, *Control Valve
Handbook*, ch. 5 p. 118 à 123 ; Commission européenne 2009, BREF Efficacité énergétique, annexe 7.2 p. 339 et 340.

VALIDATION (test/ThermodynamicCycles/Hydraulic/test_detendeur_autonome.py), calculé / publié
    ANSI/ISA, exemple 3 p. 60 (CO2, 680 -> 310 kPa, 160 °C) : débit rendu par Kv = 62,7 : 3 792 / 3 800 m3/h (0 °C).
    BREF 2009, p. 339-340 (vapeur 40 -> 8 kg/cm2, 350 °C) : 318,0 / 319 °C ; h 3 095,1 / 3 091,95 kJ/kg
        (tables de vapeur de la source, non nommées).
    Kv nécessaire (ISA exemple 3, Fisher problèmes 1 et 2) : ``PressureReducingValveDesign``.

LIMITES
    * Gaz ou vapeur seulement ; un liquide est refusé (``GeneralValve`` ou nœud PRV).
    * Statique idéale : ni statisme (écart de pression avec le débit), ni débit de fuite à l'arrêt, ni bruit.
    * Écoulement turbulent (FR = 1) : les très petits clapets ne sont pas traités.
    * xT, donnée du constructeur, dépend de l'ouverture ; une seule valeur est utilisée. Avec réducteurs, saisir Fp et xTP.
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.Expansion_Valve import Expansion_Valve
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic import control_valve
from ThermodynamicCycles.Hydraulic.fluid_regime import ChokedFlowError, detect_regime
from ThermodynamicCycles.Hydraulic.SafetyReliefValve import ideal_gas_k, is_water
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: N6 pour un Kv, kg/h, bar, kg/m3 : ANSI/ISA-75.01.01-2002, table 1, p. 25
N6_KV_BAR = 31.6


class PressureReducerError(ValueError):
    """Donnée impossible ou cas que la source ne traite pas."""


def check_positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise PressureReducerError("%s : valeur > 0 exigée (reçu %r)" % (name, v))


def mass_flow(Kv, P1, rho1, x, Fg, x_T, F_P=1.0):
    """Débit (kg/s) d'un Kv sous x = dP/P1 : éq. 6 et 9 (sous-critique), 12 (critique : x borné à Fg xT)."""
    x_eff = min(x, Fg * x_T)
    Y = control_valve.expansion_factor_y(x, Fg, x_T)
    return N6_KV_BAR * F_P * Kv * Y * math.sqrt(x_eff * P1 / 1e5 * rho1) / 3600.0


def inlet_state(m):
    """(P1, rho1, Fg) ; refuse le liquide et le diphasique."""
    p = m.Inlet
    if p.fluid is None or p.P is None or p.h is None or p.F is None:
        raise PressureReducerError("Inlet : fluide, débit, pression et enthalpie exigés")
    if not p.F >= 0:
        raise PressureReducerError("débit négatif : un détendeur ne laisse passer que l'amont vers l'aval")
    r = detect_regime(p.fluid, p.P, p.h)
    if r.regime == 'liquid':
        raise PressureReducerError("liquide à l'entrée : détendeur de gaz ou de vapeur ; pour un liquide, GeneralValve ou le "
                                   "réducteur de pression du réseau (PRV)")
    if r.regime == 'two_phase' and r.quality < 0.9999:
        raise PressureReducerError("mélange liquide-vapeur à l'entrée (titre %.3f) : non traité" % r.quality)
    check_positive(x_T=m.x_T, F_P=m.F_P)
    if m.x_T >= 1 or m.F_P > 1:
        raise PressureReducerError("x_T < 1 et F_P <= 1 exigés (reçu %g et %g)" % (m.x_T, m.F_P))
    k = m.k_gas
    if k is None:
        if r.regime == 'undetermined':
            raise PressureReducerError("k_gas à saisir : non calculable pour ce fluide (%s)" % r.reason)
        # ISA, annexe C note 1 : k à l'ambiance, sauf pour la vapeur d'eau
        k = ideal_gas_k(p.fluid, ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid)) if is_water(p.fluid) else ideal_gas_k(p.fluid)
    if not k > 1:
        raise PressureReducerError("rapport des chaleurs massiques k = %r : valeur > 1 exigée" % (k,))
    return p.P, ThermoPropsSI('D', 'P', p.P, 'H', p.h, p.fluid), control_valve.fk_factor(k)


def throttle(m, P2):
    """Détente isenthalpe jusqu'à P2 (``Expansion_Valve``) : remplit ``Outlet``, températures et titre."""
    v = Expansion_Valve.Object()
    for a in ('fluid', 'P', 'h', 'F'):
        setattr(v.Inlet, a, getattr(m.Inlet, a))
    v.Outlet.P = P2
    v.calculate()
    for a in ('fluid', 'h', 'F', 'P'):
        setattr(m.Outlet, a, getattr(v.Outlet, a))
    m.T_out = v.Outlet.T
    m.dT = m.T_out - ThermoPropsSI('T', 'P', m.Inlet.P, 'H', m.Inlet.h, m.Inlet.fluid)
    m.x_out = detect_regime(m.Outlet.fluid, P2, m.Outlet.h).quality


class Object:
    INTERFACE = {
        'titre': 'Détendeur autonome (existant)', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'P_out_set', 'l': 'Consigne de pression aval (absolue)', 'u': 'Pa', 'defaut': None},
            {'k': 'Kvs', 'l': 'Kv à pleine ouverture', 'u': 'm3/h', 'defaut': None},
            {'k': 'x_T', 'l': 'Rapport de pression critique xT (constructeur)', 'u': '', 'defaut': None},
            {'k': 'F_P', 'l': 'Facteur de géométrie de tuyauterie Fp', 'u': '', 'defaut': 1.0},
            {'k': 'k_gas', 'l': 'Rapport des chaleurs massiques (vide = CoolProp)', 'u': '', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'state', 'l': 'État du détendeur', 'u': ''},
            {'k': 'Kv_required', 'l': 'Kv nécessaire à la consigne', 'u': 'm3/h'},
            {'k': 'load', 'l': 'Part du Kvs utilisée', 'u': ''},
            {'k': 'F_max', 'l': 'Débit maximal à la consigne', 'u': 'kg/s'},
            {'k': 'choked', 'l': 'Écoulement critique', 'u': ''},
            {'k': 'P_out', 'l': 'Pression aval (absolue)', 'u': 'Pa'},
            {'k': 'T_out', 'l': 'Température aval', 'u': 'K'},
            {'k': 'dT', 'l': 'Variation de température', 'u': 'K'},
            {'k': 'x_out', 'l': 'Titre vapeur aval (si humide)', 'u': ''}],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 0.1, 't_c': 20.0, 'p_bar': 8.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.P_out_set = self.Kvs = self.x_T = self.k_gas = None
        self.F_P = 1.0
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_positive(P_out_set=self.P_out_set, Kvs=self.Kvs)
        P1, rho1, Fg = inlet_state(self)
        F, x_max = self.Inlet.F, Fg * self.x_T

        def flow(x):
            return mass_flow(self.Kvs, P1, rho1, x, Fg, self.x_T, self.F_P)

        x = max(0.0, 1.0 - self.P_out_set / P1)
        self.F_max = flow(x)
        if x > 0:
            self.Kv_required = self.Kvs * F / self.F_max
        if x > 0 and F <= self.F_max * (1 + 1e-9):
            self.state, self.load, self.P_out = 'régulée', F / self.F_max, self.P_out_set
        else:
            self.state, self.load = 'grande ouverte', 1.0
            F_crit = flow(x_max)
            if F > F_crit:
                raise ChokedFlowError("débit demandé %.4g kg/s supérieur au débit critique du Kvs %.4g (%.4g kg/s)"
                                      % (F, self.Kvs, F_crit))
            x = brentq(lambda v: flow(v) - F, 0.0, x_max, xtol=1e-13) if F > 0 else 0.0
            self.P_out = P1 * (1.0 - x)
        self.choked = control_valve.is_choked(x, Fg, self.x_T)
        throttle(self, self.P_out)
        self.df = build_df(self, {
            'État': self.state, 'Pression amont (bar abs)': P1 / 1e5, 'Pression aval (bar abs)': self.P_out / 1e5,
            'Débit (kg/h)': 3600 * F, 'Débit maximal à la consigne (kg/h)': 3600 * self.F_max,
            'Part du Kvs utilisée': self.load, 'Écoulement critique': self.choked,
            'Température aval (°C)': self.T_out - 273.15, 'Variation de température (K)': self.dT})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ansi_isa_75_01_01_2002', page='16, 23, 25, 26, 59 à 64', note='éq. 6, 9, 12, 32, 34 ; tables 1 et 2 ; exemple 3'),
            cite('fisher_cvh_2001', chapter='5', page='118 à 123', note='problèmes gaz et vapeur'),
            cite('ec_bref_ene_2009', page='339 et 340', note='annexe 7.2, laminage de vapeur')]
