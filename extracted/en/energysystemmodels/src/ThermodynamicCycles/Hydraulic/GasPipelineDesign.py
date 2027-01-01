# -*- coding: utf-8 -*-
"""Diamètre d'une longue conduite de gaz (DIMENSIONNEMENT : débit, P1 et P2 donnés).

Mêmes équations que ``GasPipeline`` (weymouth, panhandle_a, panhandle_b, isotherme) ; le diamètre est celui qui passe
exactement le débit. Avec une série de tubes, le premier diamètre intérieur suffisant est rendu par
``fluids.nearest_pipe``.

SOURCE (``references()``) : Menon 2004, ch. 7.

VALIDATION (test/Reference/test_vb144_gas_lines.py), calculé / publié
    Menon, Example 7.22, p. 432 et 433 (36 Mm3/j, 150 km, 8000 -> 5000 kPa) :
        Panhandle A 878,78 / 878,78 mm ; Panhandle B 903,93 / 903,92 mm ; Weymouth 951,96 / 951,96 mm.

LIMITES
    * Celles de ``GasPipeline``. L'épaisseur du tube (tenue à la pression) n'est pas calculée.
"""
import math

import fluids
from scipy.optimize import brentq

from ThermodynamicCycles._interface_model import T0, InterfaceModel, prop
from ThermodynamicCycles.Hydraulic.GasPipeline import GasLine
from ThermodynamicCycles.results_frame import vider_si_refus


class Object(InterfaceModel):
    INTERFACE = {
        'titre': "Diamètre d'une conduite de gaz",
        'entrees': ['Inlet'], 'sorties': [],
        'parametres': [
            {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': None},
            {'k': 'P_out', 'l': 'Pression de sortie', 'u': 'Pa', 'defaut': None},
            {'k': 'efficiency', 'l': 'Efficacité de la conduite E', 'u': '', 'defaut': 1.0},
            {'k': 'gravity', 'l': "Densité par rapport à l'air (vide : fluide de l'entrée)", 'u': '', 'defaut': None},
            {'k': 'T_avg_degC', 'l': "Température moyenne (vide : celle de l'entrée)", 'u': '°C', 'defaut': None},
            {'k': 'Z', 'l': 'Facteur Z donné', 'u': '', 'defaut': None},
            {'k': 'Tb_degC', 'l': 'Température de base', 'u': '°C', 'defaut': 15.0},
            {'k': 'Pb', 'l': 'Pression de base', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'roughness', 'l': 'Rugosité (isotherme)', 'u': 'm', 'defaut': 0.046e-3},
            {'k': 'f_darcy', 'l': 'Coefficient de frottement de Darcy donné (isotherme)', 'u': '', 'defaut': None},
            {'k': 'mu', 'l': 'Viscosité donnée (isotherme)', 'u': 'Pa.s', 'defaut': None},
        ],
        'choix': [
            {'k': 'method', 'l': 'Équation', 'options': ['isotherme', 'weymouth', 'panhandle_a', 'panhandle_b'],
             'defaut': 'isotherme'},
            {'k': 'z_model', 'l': 'Facteur Z', 'options': ['coolprop', 'cnga', 'impose'], 'defaut': 'coolprop'},
            {'k': 'schedule', 'l': 'Série de tubes', 'options': ['aucune', '10', '20', '30', '40', '80', 'STD', 'XS'],
             'defaut': 'aucune'},
        ],
        'resultats': [
            {'k': 'D', 'l': 'Diamètre intérieur calculé', 'u': 'm'},
            {'k': 'NPS', 'l': 'Tube retenu, diamètre nominal', 'u': 'in'},
            {'k': 'D_tube', 'l': 'Tube retenu, diamètre intérieur', 'u': 'm'},
            {'k': 'Q_base', 'l': 'Débit volumique aux conditions de base', 'u': 'm3/s'},
            {'k': 'Z_avg', 'l': 'Facteur Z moyen', 'u': ''},
            {'k': 'v_out', 'l': 'Vitesse à la sortie (diamètre calculé)', 'u': 'm/s'},
        ],
        'exemple_entrees': [{'fluide': 'Methane', 'debit_kg_s': 20.0, 't_c': 15.0, 'p_bar': 60.0}],
    }

    @property
    def T_avg(self):
        if self.T_avg_degC is not None:
            return self.T_avg_degC + T0
        return prop('T', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

    @vider_si_refus
    def calculate(self):
        self._start()
        self._positive('P_out')
        a, P2 = self.Inlet, self.P_out
        if not (a.F and a.F > 0):
            raise ValueError("débit d'entrée strictement positif attendu")
        if P2 >= a.P:
            raise ValueError("pression de sortie supérieure ou égale à celle de l'entrée")
        line = GasLine(self, a.fluid)
        lo, hi = 1e-3, 10.0
        if not line.flow(a.P, P2, lo) < a.F < line.flow(a.P, P2, hi):
            raise ValueError("aucun diamètre entre 1 mm et 10 m ne convient")
        D = math.exp(brentq(lambda y: math.log(line.flow(a.P, P2, math.exp(y)) / a.F), math.log(lo), math.log(hi),
                            xtol=1e-13))
        if self.schedule != 'aucune':
            try:
                self.NPS, self.D_tube = fluids.nearest_pipe(Di=D, schedule=self.schedule)[:2]
            except ValueError as e:
                raise ValueError("série %s : aucun tube d'au moins %.0f mm intérieur" % (self.schedule, D * 1e3)) from e
        self.D, self.Q_base, self.Z_avg = D, a.F / line.rho_b, line.z(a.P, P2)
        rho2 = P2 * line.MW / (self.Z_avg * 8.31446261815324 * line.T)
        self.v_out = a.F / rho2 / (math.pi * D ** 2 / 4)
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('menon_2004', chapter='7', page='432 et 433', note='Example 7.22')]
