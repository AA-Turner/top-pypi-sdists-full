# -*- coding: utf-8 -*-
"""Circulateur à vitesse variable réglé en pression constante ou proportionnelle (COMPORTEMENT).

Le régulateur suit une courbe de consigne, la vitesse s'en déduit (ASHRAE 2024, ch. 44, p. 44.14-44.15) :

    'pression_constante'        H = H_set                                  réseau peu résistant
    'pression_proportionnelle'  H = H_zero + (H_set - H_zero)(Q/Q_set)     réseau résistant
    'quadratique'               H = H_zero + (H_set - H_zero)(Q/Q_set)^n   réseau connu et équilibré, n = ``exponent``

La consigne est bornée par la courbe à la vitesse maximale (``N_ref``) et, si ``N_min`` est donnée, par la courbe
à la vitesse minimale ; ``regime`` dit laquelle s'applique. Débit : celui d'``Inlet``, ou, si ``R_sys`` est donnée,
l'équilibre avec le circuit H = R_sys Q^2 (vannes dans leur position du moment). Vitesse et rendement viennent du
point homologue sur la courbe maximale (Rishel et al. 2006, éq. 10.1).

``H_zero`` (HMT à débit nul) est un réglage de l'appareil : sans défaut.

SOURCES (``references()``) : ASHRAE HVAC Systems and Equipment 2024, ch. 44 ; Rishel et al. 2006, § 9.3.1 et 10.5.

VALIDATION (test/Reference/test_vb103_pump_selection.py), calculé / publié
    Rishel, table 10.1, p. 285, une pompe, 600, 900 et 1200 gal/min, consigne de 20 à 48,8 ft : HMT 24,9 ; 30,7 ;
        38,7 / 24,9 ; 30,7 ; 38,7 ft. Vitesse 831 ; 1004 ; 1201 / 829 ; 1001 ; 1188 tr/min. Puissance 4,4 ; 8,1 ;
        14,6 / 4,5 ; 8,2 ; 14,7 hp. Courbe reprise des autres lignes de la table : les trois points rejoués n'y sont pas.
    Rishel, table 9.1, p. 252 (consigne seule, n = 1,9) : 10 points à 0,1 ft près.
    'pression_constante' et 'pression_proportionnelle' : loi d'ASHRAE (figures 46 et 47), sans exemple chiffré
    publié ; mêmes équations de vitesse et de puissance que le cas ci-dessus.

LIMITES
    * Rendement hydraulique conservé avec la vitesse ; rendements du moteur et du variateur non comptés (à basse
      vitesse ils chutent : 56 % à 41 % de la vitesse dans la table 10.1).
    * Toute la puissance à l'arbre passe dans le fluide. Régime établi, sans dynamique de régulation.
"""
from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Pump import pump_hydraulics
from ThermodynamicCycles.Pump._pump_curve import (
    PumpCurve, PumpSelectionError, clear_results, not_negative, positive)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

MODES = ('pression_constante', 'pression_proportionnelle', 'quadratique')


class Object:
    INTERFACE = {
        'titre': 'Circulateur à pression régulée', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'X_F', 'l': 'Débits de la courbe à vitesse maximale', 'u': 'm3/h', 'defaut': [0, 2, 4, 6]},
            {'k': 'Y_hmt', 'l': 'HMT de la courbe', 'u': 'm', 'defaut': [8, 7.5, 6, 3.5]},
            {'k': 'Y_eta', 'l': 'Rendements de la courbe', 'u': '-', 'defaut': [0, 0.4, 0.5, 0.4]},
            {'k': 'N_ref', 'l': 'Vitesse maximale (celle de la courbe)', 'u': 'tr/min', 'defaut': 2900.0},
            {'k': 'N_min', 'l': 'Vitesse minimale (vide = sans limite)', 'u': 'tr/min', 'defaut': None},
            {'k': 'Q_set', 'l': 'Débit nominal de la consigne', 'u': 'm3/h', 'defaut': 3.0},
            {'k': 'H_set', 'l': 'HMT de consigne au débit nominal', 'u': 'm', 'defaut': 5.0},
            {'k': 'H_zero', 'l': 'HMT de consigne à débit nul (sauf pression constante)', 'u': 'm', 'defaut': None},
            {'k': 'exponent', 'l': 'Exposant de la consigne (quadratique)', 'u': '-', 'defaut': 2.0},
            {'k': 'R_sys', 'l': 'Résistance du circuit (vide = débit imposé)', 'u': 'm/(m3/h)2', 'defaut': None}],
        'choix': [
            {'k': 'mode', 'l': 'Régulation', 'options': ['pression_constante', 'pression_proportionnelle',
                                                         'quadratique'], 'defaut': 'pression_constante'}],
        'resultats': [
            {'k': 'F', 'l': 'Débit massique', 'u': 'kg/s'},
            {'k': 'F_m3h', 'l': 'Débit volumique', 'u': 'm3/h'},
            {'k': 'hmt', 'l': 'HMT', 'u': 'm'},
            {'k': 'delta_p', 'l': 'Élévation de pression', 'u': 'Pa'},
            {'k': 'regime', 'l': 'Régime', 'u': ''},
            {'k': 'N_rpm', 'l': 'Vitesse', 'u': 'tr/min'},
            {'k': 'eta', 'l': 'Rendement hydraulique', 'u': '-'},
            {'k': 'W_hydraulic', 'l': 'Puissance hydraulique', 'u': 'W'},
            {'k': 'W_pump', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'To', 'l': 'Température au refoulement', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.mode = 'pression_constante'
        self.X_F, self.Y_hmt, self.Y_eta = [0, 2, 4, 6], [8, 7.5, 6, 3.5], [0, 0.4, 0.5, 0.4]
        self.N_ref, self.N_min = 2900.0, None
        self.Q_set, self.H_set, self.H_zero, self.exponent = 3.0, 5.0, None, 2.0
        self.R_sys = None
        self.F_upstream = None      # débit porté par Inlet avant calcul (kg/s)
        clear_results(self)

    def control_head(self, Q):
        """HMT de consigne (m) au débit Q (m3/h), sans les limites de vitesse."""
        if self.mode == 'pression_constante':
            return self.H_set
        n = 1.0 if self.mode == 'pression_proportionnelle' else self.exponent
        return self.H_zero + (self.H_set - self.H_zero) * (Q / self.Q_set) ** n

    def _delivered(self, curve, Q):
        """(HMT, régime) au débit Q : consigne bornée par les courbes extrêmes."""
        H, regime = self.control_head(Q), 'regulation'
        if self.N_min is not None:
            r = self.N_min / self.N_ref
            if curve.q_min <= Q / r <= curve.q_max and curve.head(Q / r) * r ** 2 > H:
                H, regime = curve.head(Q / r) * r ** 2, 'vitesse_minimale'
        H_max = curve.head(Q)
        return (H_max, 'vitesse_maximale') if H >= H_max else (H, regime)

    def _check(self):
        if self.mode not in MODES:
            raise PumpSelectionError('mode : ' + ', '.join(MODES))
        positive(N_ref=self.N_ref, H_set=self.H_set)
        if self.mode != 'pression_constante':
            positive(Q_set=self.Q_set, exponent=self.exponent)
            not_negative(H_zero=self.H_zero)
            if self.H_zero > self.H_set:
                raise PumpSelectionError('H_zero doit rester inférieure ou égale à H_set')
        if self.N_min is not None and not 0 < self.N_min <= self.N_ref:
            raise PumpSelectionError('N_min : entre 0 et N_ref')
        if self.Y_eta is None:
            raise PumpSelectionError('Y_eta : courbe de rendement exigée')
        if self.Inlet.P is None or self.Inlet.h is None:
            raise PumpSelectionError("pression et enthalpie d'entrée requises")

    def _balance(self, curve):
        """Débit d'équilibre avec le circuit H = R_sys Q^2."""
        positive(R_sys=self.R_sys)

        def gap(q):
            return self._delivered(curve, q)[0] - self.R_sys * q ** 2

        low = max(curve.q_min, 1e-6 * curve.q_max)
        if gap(low) <= 0 or gap(curve.q_max) > 0:
            raise PumpSelectionError("aucun équilibre avec le circuit entre %.4g et %.4g m3/h" % (low, curve.q_max))
        return brentq(gap, low, curve.q_max, xtol=1e-12, rtol=1e-13)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self._check()
        curve = PumpCurve(self.X_F, self.Y_hmt, self.Y_eta)
        fluid, Pi, hi = self.Inlet.fluid, self.Inlet.P, self.Inlet.h
        rho = ThermoPropsSI('D', 'P', Pi, 'H', hi, fluid)
        F_upstream = self.Inlet.F
        if self.R_sys is None:
            positive(debit_entree=F_upstream)
            Q = F_upstream / rho * 3600
        else:
            Q = self._balance(curve)
        H, regime = self._delivered(curve, Q)
        positive(HMT=H)
        Q_eq = Q if regime == 'vitesse_maximale' else curve.homologous(Q, H)
        eta = curve.efficiency(Q_eq)

        self.F_upstream = F_upstream
        self.F_m3h, self.F, self.hmt, self.regime = Q, Q / 3600 * rho, H, regime
        self.delta_p = rho * pump_hydraulics.G * H
        self.N_rpm, self.eta = self.N_ref * Q / Q_eq, eta
        self.W_hydraulic = pump_hydraulics.hydraulic_power(Q / 3600, H, rho)
        self.W_pump = self.W_hydraulic / eta
        Po, ho = Pi + self.delta_p, hi + self.W_pump / self.F
        self.To = ThermoPropsSI('T', 'P', Po, 'H', ho, fluid)
        self.Outlet.fluid, self.Outlet.h, self.Outlet.F, self.Outlet.P = fluid, ho, self.F, Po
        self.Inlet.F = self.F
        self.df = build_df(self, {
            'Régulation': self.mode, 'Régime': regime, 'Débit (m3/h)': Q, 'Débit massique (kg/s)': self.F,
            'HMT (m)': H, 'Élévation de pression (Pa)': self.delta_p, 'Vitesse (tr/min)': self.N_rpm,
            'Rendement': eta, 'Puissance hydraulique (W)': self.W_hydraulic,
            "Puissance à l'arbre (W)": self.W_pump, 'Température au refoulement (°C)': self.To - 273.15})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ashrae_hvac_systems_equipment_2024', chapter=44, page='44.14 et 44.15'),
            cite('rishel_2006', section='9.3.1 et 10.5', table='9.1 et 10.1', page='251, 252, 284 et 285')]
