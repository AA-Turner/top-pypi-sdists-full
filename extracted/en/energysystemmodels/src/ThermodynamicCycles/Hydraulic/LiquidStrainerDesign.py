# -*- coding: utf-8 -*-
"""Choix d'un filtre ou d'une crépine sur liquide : Kv et surface de toile nécessaires (DESIGN).

Équations et refus de ``LiquidStrainer`` ; ici les pertes admissibles sont données et le matériel est cherché.

    Kv_required = 3600 Q (rho/rho0 / dP_clean_max)^0,5                       dP en bar : perte admise, filtre propre
    A_required  : [zeta(f (1 - c)) - zeta(f)] rho (Q/A)^2/2 = dP_max - dP_clean_max    c : colmatage avant nettoyage

Le filtre retenu (Kv et surface de toile supérieurs ou égaux) se vérifie avec ``LiquidStrainer``.
``Outlet`` porte la pression au bout du cycle, filtre encrassé (perte ``dP_max``).

SOURCES (``references()``) : celles de ``LiquidStrainer`` ; Karassik 2008, éq. 22b p. 11.57 (Kv = 0,04 d2/K^0,5).

VALIDATION (test/Reference/test_vb124_liquid_strainer.py), calculé / publié
    Han 2008, p. 177, lu à l'envers (14 L/s, 3,24 m d'eau) : Kv 89,4 contre 89,4 par Karassik éq. 22b avec K = 20 et
        d = 100 mm (coefficient 0,04 arrondi dans l'ouvrage).
    Surface de toile : aucun exemple publié trouvé ; seul l'aller-retour avec ``LiquidStrainer`` est vérifié (1e-9).

LIMITES : celles de ``LiquidStrainer``. Le colmatage admis avant nettoyage est un choix de l'exploitant ; la durée entre deux
    nettoyages n'est pas calculée. Aucun arrondi à une taille de catalogue.
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Hydraulic.GeneralValve import rho_eau_15C
from ThermodynamicCycles.Hydraulic.LiquidStrainer import (
    StrainerError, check_clogging, check_positive, check_screen, liquid_state, references, screen_loss, set_outlet)
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

__all__ = ['Object', 'references']


class Object:
    INTERFACE = {
        'titre': 'Filtre ou crépine sur liquide (dimensionnement)', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'dP_clean_max', 'l': 'Perte admise, filtre propre', 'u': 'Pa', 'defaut': None},
            {'k': 'dP_max', 'l': 'Perte admise avant nettoyage', 'u': 'Pa', 'defaut': None},
            {'k': 'clogging', 'l': 'Part des ouvertures bouchées avant nettoyage', 'u': '', 'defaut': 0.5},
            {'k': 'f_open', 'l': 'Fraction ouverte de la toile propre', 'u': '', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre intérieur de conduite (facultatif)', 'u': 'm', 'defaut': None},
            {'k': 'd_wire', 'l': 'Diamètre du fil (vide = pas de correction à bas Reynolds)', 'u': 'm', 'defaut': None},
            {'k': 'k0', 'l': "État de surface du fil (1 neuf ; 1,3 courant)", 'u': '', 'defaut': 1.3},
            {'k': 'plate_l_over_d', 'l': 'Tôle : épaisseur / diamètre des trous', 'u': '', 'defaut': None}],
        'choix': [{'k': 'screen', 'l': 'Toile', 'options': ['grillage', 'tole_perforee'], 'defaut': 'grillage'}],
        'resultats': [
            {'k': 'Kv_required', 'l': 'Kv nécessaire, filtre propre', 'u': 'm3/h'},
            {'k': 'A_required', 'l': 'Surface totale de toile nécessaire', 'u': 'm2'},
            {'k': 'A_open', 'l': 'Surface ouverte correspondante', 'u': 'm2'},
            {'k': 'area_ratio', 'l': 'Surface ouverte / section de conduite', 'u': ''},
            {'k': 'V_screen', 'l': 'Vitesse devant la toile', 'u': 'm/s'}],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 13.95, 't_c': 27.0, 'p_bar': 3.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.dP_clean_max = self.dP_max = self.f_open = self.D = self.d_wire = self.plate_l_over_d = None
        self.clogging, self.k0, self.screen = 0.5, 1.3, 'grillage'
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_positive(dP_clean_max=self.dP_clean_max, dP_max=self.dP_max, k0=self.k0, clogging=self.clogging)
        check_clogging(self.clogging)
        check_screen(self)
        if self.D is not None:
            check_positive(D=self.D)
        margin = self.dP_max - self.dP_clean_max
        if not margin > 0:
            raise StrainerError("la perte admise avant nettoyage doit dépasser celle du filtre propre")
        rho, F = liquid_state(self.Inlet), self.Inlet.F
        self.Kv_required = 3600.0 * F / rho * math.sqrt(rho / rho_eau_15C() * 1e5 / self.dP_clean_max)

        def excess(A):
            return screen_loss(self, F, A, self.clogging)[0] - screen_loss(self, F, A, 0.0)[0] - margin
        low = high = F / rho                                      # 1 m/s devant la toile
        while excess(low) < 0:
            low /= 2.0
        while excess(high) > 0:
            high *= 2.0
        self.A_required = low if low == high else brentq(excess, low, high, xtol=1e-15, rtol=1e-13)
        if abs(excess(self.A_required)) > 1e-6 * margin:
            raise StrainerError("aucune surface ne donne exactement la perte admise : saut de la corrélation d'Idel'chik à "
                                "Re = 50 (retirer d_wire)")
        self.A_open = self.A_required * self.f_open
        self.V_screen = F / rho / self.A_required
        if self.D is not None:
            self.area_ratio = self.A_open / (math.pi * self.D ** 2 / 4.0)
        set_outlet(self, F, self.dP_max)
        self.df = build_df(self, {
            'Débit (kg/s)': F, 'Kv nécessaire (m3/h)': self.Kv_required, 'Surface de toile (m2)': self.A_required,
            'Surface ouverte (m2)': self.A_open, 'Surface ouverte / conduite': self.area_ratio,
            'Vitesse devant la toile (m/s)': self.V_screen, 'Perte propre admise (kPa)': self.dP_clean_max / 1e3,
            'Perte avant nettoyage (kPa)': self.dP_max / 1e3})
