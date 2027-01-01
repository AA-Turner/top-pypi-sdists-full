# -*- coding: utf-8 -*-
"""Lit fixe d'oxyde de zinc : masse et volume pour une durée donnée entre deux remplacements (DESIGN).

    m_ZnO = soufre retenu x durée / (capacité x utilization)      volume = m_ZnO/masse volumique apparente

Équations, capacité et refus de ``ZincOxideBed`` ; le lit choisi se vérifie avec cette classe.
Durée usuelle : un ou deux ans pour un lit de garde ; environ six mois par lit pour deux lits en série (Higman 2003, p. 312).

SOURCES (``references()``) : celles de ``ZincOxideBed``.

VALIDATION (test/Reference/test_vb130_zinc_oxide_bed.py), calculé / publié
    Higman et van der Burgt 2003, p. 312 et table 7-5 p. 253 : 397 kmol/h de gaz naturel, 100 ppmv, un an de 8 000 h :
        50,9 / « about 50 » t de ZnO (heures non données par la source ; 55,8 t à 8 760 h).

LIMITES : celles de ``ZincOxideBed``. La masse volumique apparente, la porosité et la taille des grains viennent du fournisseur.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Separation.ZincOxideBed import (
    bed_pressure_drop, check_positive, references, set_outlet, sulfur_uptake)
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

__all__ = ['Object', 'references']


class Object:
    INTERFACE = {
        'titre': "Lit d'oxyde de zinc (dimensionnement)", 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'duration_h', 'l': 'Durée entre deux remplacements', 'u': 'h', 'defaut': None},
            {'k': 'S_in_ppmv', 'l': "Teneur en soufre à l'entrée", 'u': 'ppmv', 'defaut': None},
            {'k': 'S_out_ppmv', 'l': 'Teneur en soufre à la sortie', 'u': 'ppmv', 'defaut': 0.0},
            {'k': 'capacity', 'l': 'Capacité en soufre (vide = 0,20 de 350 à 400 °C)', 'u': 'kg/kg', 'defaut': None},
            {'k': 'utilization', 'l': 'Part de la capacité utilisée avant percée', 'u': '', 'defaut': 1.0},
            {'k': 'M_gas', 'l': 'Masse molaire du gaz (vide = CoolProp)', 'u': 'g/mol', 'defaut': None},
            {'k': 'bulk_density', 'l': 'Masse volumique apparente du lit', 'u': 'kg/m3', 'defaut': None},
            {'k': 'D_bed', 'l': 'Diamètre du lit', 'u': 'm', 'defaut': None},
            {'k': 'd_particle', 'l': 'Diamètre des grains (perte de charge)', 'u': 'm', 'defaut': None},
            {'k': 'void_fraction', 'l': 'Porosité du lit (perte de charge)', 'u': '', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'm_ZnO', 'l': "Masse d'oxyde de zinc nécessaire", 'u': 'kg'},
            {'k': 'm_dot_S', 'l': 'Soufre retenu', 'u': 'kg/s'},
            {'k': 'V_bed', 'l': 'Volume du lit', 'u': 'm3'},
            {'k': 'L_bed', 'l': 'Hauteur du lit', 'u': 'm'},
            {'k': 'dP', 'l': 'Perte de charge (vide = non calculée)', 'u': 'Pa'},
            {'k': 'w', 'l': 'Vitesse superficielle', 'u': 'm/s'}],
        'exemple_entrees': [{'fluide': 'Methane', 'debit_kg_s': 1.7691, 't_c': 375.0, 'p_bar': 36.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.duration_h = self.S_in_ppmv = self.capacity = self.M_gas = None
        self.bulk_density = self.D_bed = self.d_particle = self.void_fraction = None
        self.S_out_ppmv, self.utilization = 0.0, 1.0
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_positive(duration_h=self.duration_h)
        for name in ('bulk_density', 'D_bed'):
            if getattr(self, name) is not None:
                check_positive(**{name: getattr(self, name)})
        self.m_dot_S, capacity, _ = sulfur_uptake(self)
        self.m_ZnO = self.m_dot_S * 3600.0 * self.duration_h / (capacity * self.utilization)
        if self.bulk_density is not None:
            self.V_bed = self.m_ZnO / self.bulk_density
            if self.D_bed is not None:
                self.L_bed = self.V_bed / (math.pi * self.D_bed ** 2 / 4.0)
        self.dP, self.w = bed_pressure_drop(self, self.L_bed)
        set_outlet(self, self.dP)
        self.df = build_df(self, {
            'Masse de ZnO (t)': self.m_ZnO / 1e3, 'Soufre retenu (kg/h)': 3600 * self.m_dot_S, 'Volume du lit (m3)': self.V_bed,
            'Hauteur du lit (m)': self.L_bed, 'Perte de charge (Pa)': self.dP})
