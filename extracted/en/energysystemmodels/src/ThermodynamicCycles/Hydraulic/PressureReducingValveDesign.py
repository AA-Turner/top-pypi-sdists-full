# -*- coding: utf-8 -*-
"""Choix d'un détendeur autonome : Kv nécessaire pour un débit et une pression aval (DESIGN, gaz et vapeur).

    Kv = W/(31,6 Fp Y (x P1 rho1)^0,5)     équations et refus de ``PressureReducingValve``

``Kvs_list`` (facultatif) : Kvs du catalogue du constructeur ; le plus petit qui couvre le Kv nécessaire est retenu.
``Outlet`` porte le débit à la pression aval, détendu à enthalpie constante.

SOURCES (``references()``) : celles de ``PressureReducingValve``.

VALIDATION (test/ThermodynamicCycles/Hydraulic/test_detendeur_autonome.py), calculé / publié
    ANSI/ISA-75.01.01-2002, exemple 3 (CO2, 3 800 m3/h, 680 -> 310 kPa, 160 °C) : Kv 62,8 / 62,7 sans raccords (p. 60) ;
        70,9 / 72,2 avec réducteurs, Fp = 0,868 et xTP = 0,626 (p. 64). Écart -1,8 % : l'exemple garde Y = 0,674 calculé avec
        xT, alors que l'éq. 32 avec xTP donne 0,688 ; avec Y = 0,674 on retrouve 72,2. DOCUMENTÉ, NON CORRIGÉ.
    Fisher 2001, problème 2 p. 122-123 (vapeur, 125 000 lb/h, 500 -> 250 psig, 500 °F) : Cv 174,9 / 176 (k = 1,28, xTP et Fp de la source).
    Fisher 2001, problème 1 p. 120-122 (gaz naturel, écoulement critique) : Cv 1 517, 1 119 et 980 / 1 515, 1 118 et 980
        (équation ``mass_flow``, gaz parfait comme la source).

LIMITES : celles de ``PressureReducingValve``. Aucune marge n'est ajoutée au Kv nécessaire.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Hydraulic import control_valve
from ThermodynamicCycles.Hydraulic.PressureReducingValve import (  # noqa: F401 (references réexporté)
    PressureReducerError, check_positive, inlet_state, mass_flow, references, throttle)
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class Object:
    INTERFACE = {
        'titre': 'Détendeur autonome (dimensionnement)', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'P_out_set', 'l': 'Pression aval voulue (absolue)', 'u': 'Pa', 'defaut': None},
            {'k': 'x_T', 'l': 'Rapport de pression critique xT (constructeur)', 'u': '', 'defaut': None},
            {'k': 'F_P', 'l': 'Facteur de géométrie de tuyauterie Fp', 'u': '', 'defaut': 1.0},
            {'k': 'k_gas', 'l': 'Rapport des chaleurs massiques (vide = CoolProp)', 'u': '', 'defaut': None},
            {'k': 'Kvs_list', 'l': 'Kvs du catalogue (liste, facultatif)', 'u': 'm3/h', 'defaut': []}],
        'choix': [],
        'resultats': [
            {'k': 'Kv_required', 'l': 'Kv nécessaire', 'u': 'm3/h'},
            {'k': 'Cv_required', 'l': 'Cv nécessaire', 'u': ''},
            {'k': 'Kvs', 'l': 'Kvs retenu', 'u': 'm3/h'},
            {'k': 'load', 'l': 'Part du Kvs utilisée', 'u': ''},
            {'k': 'choked', 'l': 'Écoulement critique', 'u': ''},
            {'k': 'Y', 'l': 'Facteur de détente Y', 'u': ''},
            {'k': 'T_out', 'l': 'Température aval', 'u': 'K'},
            {'k': 'dT', 'l': 'Variation de température', 'u': 'K'},
            {'k': 'x_out', 'l': 'Titre vapeur aval (si humide)', 'u': ''}],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 0.1, 't_c': 20.0, 'p_bar': 8.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.P_out_set = self.x_T = self.k_gas = None
        self.F_P = 1.0
        self.Kvs_list = []
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_positive(P_out_set=self.P_out_set)
        P1, rho1, Fg = inlet_state(self)
        check_positive(**{'Inlet.F (débit)': self.Inlet.F})
        if self.P_out_set >= P1:
            raise PressureReducerError("pression aval voulue %.3g bar >= pression amont %.3g bar : rien à détendre"
                                       % (self.P_out_set / 1e5, P1 / 1e5))
        x = 1.0 - self.P_out_set / P1
        self.Kv_required = self.Inlet.F / mass_flow(1.0, P1, rho1, x, Fg, self.x_T, self.F_P)
        self.Cv_required = control_valve.kv_to_cv(self.Kv_required)
        self.choked = control_valve.is_choked(x, Fg, self.x_T)
        self.Y = control_valve.expansion_factor_y(x, Fg, self.x_T)
        if self.Kvs_list:
            check_positive(Kvs_list=min(self.Kvs_list))
            fits = [k for k in self.Kvs_list if k >= self.Kv_required * (1 - 1e-9)]
            if not fits:
                raise PressureReducerError("Kv nécessaire %.4g m3/h : au-delà du plus grand Kvs de la liste (%.4g)"
                                           % (self.Kv_required, max(self.Kvs_list)))
            self.Kvs = min(fits)
            self.load = self.Kv_required / self.Kvs
        throttle(self, self.P_out_set)
        self.df = build_df(self, {
            'Pression amont (bar abs)': P1 / 1e5, 'Pression aval (bar abs)': self.P_out_set / 1e5,
            'Débit (kg/h)': 3600 * self.Inlet.F, 'Kv nécessaire (m3/h)': self.Kv_required, 'Kvs retenu (m3/h)': self.Kvs,
            'Écoulement critique': self.choked, 'Température aval (°C)': self.T_out - 273.15,
            'Variation de température (K)': self.dT})
