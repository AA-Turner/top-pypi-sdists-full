# -*- coding: utf-8 -*-
"""Lit d'adsorption : longueur et masse d'adsorbant pour une durée de service donnée (DIMENSIONNEMENT).

Section : ``D_bed`` donné, sinon débit/``w_max``. La longueur est celle dont la percée (``AdsorptionBed``, mêmes modèles)
arrive exactement au bout de ``t_service``, puis ``margin`` s'y ajoute.

SOURCES (``references()``) : celles d'``AdsorptionBed``.

VALIDATION (test/Reference/test_vb145_adsorption_bed.py), calculé / publié
    Tan 2014, Example 5.3, p. 130 et 131 (wheeler, charbon actif, 60 jours) : 66,36 / 66,3 kg et 1,659 / 1,66 m.
    Seader 2011, Example 15.13, p. 603 et 604, pris à l'envers (97,1 min) : 6,04 / 6 ft.

LIMITES : celles d'``AdsorptionBed`` ; régénération, nombre de lits et tenue mécanique non traités.
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus
from ThermodynamicCycles.Separation.AdsorptionBed import (
    XI_MAX, AdsorptionBedError, BedModel, check_common, check_positive, pressure_drop_and_outlet, references, volume_flow)

__all__ = ['Object', 'references']


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'un lit d'adsorption", 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 't_service', 'l': 'Durée de service avant percée', 'u': 's', 'defaut': None},
            {'k': 'D_bed', 'l': 'Diamètre du lit (vide = par la vitesse)', 'u': 'm', 'defaut': None},
            {'k': 'w_max', 'l': 'Vitesse superficielle', 'u': 'm/s', 'defaut': None},
            {'k': 'void_fraction', 'l': 'Porosité du lit', 'u': '', 'defaut': 0.4},
            {'k': 'rho_b', 'l': "Masse d'adsorbant par volume de lit", 'u': 'kg/m3', 'defaut': None},
            {'k': 'Q_vol', 'l': 'Débit de gaz (sans effet si relié)', 'u': 'm3/s', 'defaut': None},
            {'k': 'c_in', 'l': "Teneur du gaz à l'entrée", 'u': 'kg/m3', 'defaut': None},
            {'k': 'c_ratio', 'l': 'Teneur admise en sortie sur entrée', 'u': '', 'defaut': 0.05},
            {'k': 'q_e', 'l': "Charge d'équilibre à la teneur d'entrée", 'u': 'kg/kg', 'defaut': None},
            {'k': 'k_ads', 'l': 'Coefficient de transfert k (exacte, klinkenberg)', 'u': '1/s', 'defaut': None},
            {'k': 'K_v', 'l': 'Constante de vitesse globale (wheeler)', 'u': '1/s', 'defaut': None},
            {'k': 'margin', 'l': 'Marge sur la longueur', 'u': '', 'defaut': 0.0},
            {'k': 'd_particle', 'l': 'Diamètre des grains (perte de charge)', 'u': 'm', 'defaut': None}],
        'choix': [{'k': 'method', 'l': 'Modèle', 'options': ['exacte', 'klinkenberg', 'wheeler'], 'defaut': 'exacte'}],
        'resultats': [
            {'k': 'L_bed', 'l': 'Longueur du lit', 'u': 'm'},
            {'k': 'm_bed', 'l': "Masse d'adsorbant", 'u': 'kg'},
            {'k': 'V_bed', 'l': 'Volume du lit', 'u': 'm3'},
            {'k': 'D', 'l': 'Diamètre retenu', 'u': 'm'},
            {'k': 'm_ideal', 'l': "Masse d'un lit idéal", 'u': 'kg'},
            {'k': 'utilization', 'l': 'Durée de service sur durée idéale', 'u': ''},
            {'k': 'NTU', 'l': "Nombre d'unités de transfert", 'u': ''},
            {'k': 'w', 'l': 'Vitesse superficielle', 'u': 'm/s'},
            {'k': 'dP', 'l': 'Perte de charge', 'u': 'Pa'}],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 0.12, 't_c': 25.0, 'p_bar': 1.01325}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_common(self)
        check_positive(t_service=self.t_service)
        if not self.margin >= 0:
            raise AdsorptionBedError('margin : valeur >= 0 exigée (reçu %r)' % (self.margin,))
        Q = volume_flow(self)
        if self.D_bed is not None:
            check_positive(D_bed=self.D_bed)
            area = math.pi * self.D_bed ** 2 / 4
        else:
            check_positive(w_max=self.w_max)
            area = Q / self.w_max

        def model(L):
            return BedModel(self, Q, area, L)
        one = model(1.0)
        # un lit idéal est toujours trop court ; borne haute : la marge de front croît comme la racine de xi
        lo = self.t_service / one.t_stoich
        if model(lo).xi > XI_MAX / 1.5:
            raise AdsorptionBedError('%.3g unités de transfert : front raide, prendre la masse du lit idéal (%.4g kg)'
                                     % (model(lo).xi, model(lo).W))
        hi = 2 * lo + 60 / one.xi
        while model(hi).breakthrough() < self.t_service:
            hi *= 1.5
        if model(lo).breakthrough() >= self.t_service:            # c_ratio > 1/2 : percée après la durée idéale
            lo = 0.0 if self.method == 'wheeler' else 1e-6 * lo
        L = brentq(lambda x: model(x).breakthrough() - self.t_service, lo, hi, xtol=1e-9 * hi)
        bed = model(L)
        self.utilization = self.t_service / bed.t_stoich
        self.m_ideal = bed.W * self.utilization
        self.L_bed = L * (1 + self.margin)
        self.D, self.w, self.NTU = math.sqrt(4 * area / math.pi), bed.u, bed.xi * (1 + self.margin)
        self.V_bed, self.m_bed = area * self.L_bed, self.rho_b * area * self.L_bed
        self.dP = pressure_drop_and_outlet(self, self.D, self.L_bed)
        self.df = build_df(self, {
            'Longueur (m)': self.L_bed, 'Diamètre (m)': self.D, "Masse d'adsorbant (kg)": self.m_bed, 'Volume (m3)': self.V_bed,
            'Masse idéale (kg)': self.m_ideal, 'Part utilisée': self.utilization, 'Unités de transfert': self.NTU,
            'Vitesse superficielle (m/s)': self.w, 'Perte de charge (kPa)': None if self.dP is None else self.dP / 1e3})
