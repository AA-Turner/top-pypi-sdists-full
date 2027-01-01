# -*- coding: utf-8 -*-
"""Diamètre d'une tuyauterie frigorifique en cuivre (DIMENSIONNEMENT).

Plus petit tube de type L (McQuay AG 31-011, Table 3) dont la chute de température de saturation par frottement
reste sous ``dT_sat_max`` et, si elle est donnée, la vitesse sous ``v_max``. Calcul de chaque tube : ``RefrigerantLine``.
Pour une colonne montante, donner ``v_min`` ou ``oil_gradient_min`` : un tube trop gros est alors refusé au lieu
d'être retenu.

SOURCE (``references()``) : McQuay AG 31-011, p. 10 (moins de 2 °F par ligne) et Table 3, p. 49.

VALIDATION (test/Reference/test_vb144_two_phase_and_refrigerant.py), calculé / publié
    McQuay, p. 25 à 28 (R-134a, 50 tons, 64 ft équivalents, moins de 2 °F) : 3-1/8 in / 3-1/8 in ; 1,15 / 1,2 °F ;
        le tube 2-5/8 in dépasse 2 °F.

LIMITES
    * Tubes de 1/2 à 8-1/8 in ; un seul tube, pas de colonne double. Mêmes limites que ``RefrigerantLine``.
"""
import math

from ThermodynamicCycles._interface_model import InterfaceModel
from ThermodynamicCycles.Hydraulic import RefrigerantLine
from ThermodynamicCycles.results_frame import vider_si_refus

#: McQuay AG 31-011, Table 3, p. 49 : diamètre extérieur (in) -> diamètre intérieur (in), type L
COPPER_TYPE_L = {'1/2': 0.430, '5/8': 0.545, '3/4': 0.666, '7/8': 0.785, '1-1/8': 1.025, '1-3/8': 1.265,
                 '1-5/8': 1.505, '2-1/8': 1.985, '2-5/8': 2.465, '3-1/8': 2.945, '3-5/8': 3.425, '4-1/8': 3.905,
                 '5-1/8': 4.875, '6-1/8': 5.845, '8-1/8': 7.725}


class Object(InterfaceModel):
    INTERFACE = {
        'titre': "Diamètre d'une tuyauterie frigorifique",
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'L', 'l': 'Longueur droite', 'u': 'm', 'defaut': None},
            {'k': 'L_fittings', 'l': 'Longueur équivalente des raccords', 'u': 'm', 'defaut': 0.0},
            {'k': 'rise', 'l': 'Dénivelé montant', 'u': 'm', 'defaut': 0.0},
            {'k': 'dT_sat_max', 'l': 'Chute de température de saturation maximale', 'u': 'K', 'defaut': 1.11},
            {'k': 'v_max', 'l': 'Vitesse maximale', 'u': 'm/s', 'defaut': None},
            {'k': 'v_min', 'l': 'Vitesse minimale', 'u': 'm/s', 'defaut': None},
            {'k': 'oil_gradient_min', 'l': "Gradient minimal de retour d'huile", 'u': 'Pa/m', 'defaut': None},
            {'k': 'roughness', 'l': 'Rugosité (cuivre 1,5e-6)', 'u': 'm', 'defaut': 1.5e-6},
        ],
        'choix': [],
        'resultats': [
            {'k': 'tube', 'l': 'Tube retenu, diamètre extérieur', 'u': 'in'},
            {'k': 'D', 'l': 'Diamètre intérieur', 'u': 'm'},
            {'k': 'dT_sat', 'l': 'Chute de température de saturation (frottement)', 'u': 'K'},
            {'k': 'dP', 'l': 'Perte de charge totale', 'u': 'Pa'},
            {'k': 'velocity', 'l': 'Vitesse', 'u': 'm/s'},
            {'k': 'friction_gradient', 'l': 'Gradient de frottement', 'u': 'Pa/m'},
        ],
        'exemple_entrees': [{'fluide': 'R134a', 'debit_kg_s': 0.5, 't_c': 10.0, 'p_bar': 3.4966}],
    }

    @vider_si_refus
    def calculate(self):
        self._start()
        self._positive('L', 'dT_sat_max')
        for n in ('v_max', 'v_min', 'oil_gradient_min'):
            if getattr(self, n) is not None:
                self._positive(n)
        line = RefrigerantLine.Object()
        line.Inlet = self.Inlet
        for k in ('L', 'L_fittings', 'rise', 'roughness'):
            setattr(line, k, getattr(self, k))
        refusals = {}                           # tube -> refus du calcul de ce tube
        for tube, d_in in COPPER_TYPE_L.items():
            line.D = d_in * 0.0254
            try:
                line.calculate()
            except ValueError as e:             # tube trop petit, ou entrée refusée quel que soit le tube
                refusals[tube] = str(e)
                continue
            if line.dT_sat <= self.dT_sat_max and (self.v_max is None or line.velocity <= self.v_max):
                break
        else:
            raise ValueError(self._no_tube(tube, line, refusals))
        if self.v_min is not None and line.velocity < self.v_min:
            raise ValueError("tube %s : vitesse %.3g m/s sous le minimum %.3g : chute admise trop faible pour cette "
                             "vitesse" % (tube, line.velocity, self.v_min))
        if self.oil_gradient_min is not None and line.friction_gradient < self.oil_gradient_min:
            raise ValueError("tube %s : gradient %.3g Pa/m sous le minimum de retour d'huile %.3g Pa/m"
                             % (tube, line.friction_gradient, self.oil_gradient_min))
        self.tube, self.D = tube, line.D
        self.dT_sat, self.dP, self.velocity = line.dT_sat, line.dP, line.velocity
        self.friction_gradient = line.friction_gradient
        a, b = line.Outlet, self.Outlet
        b.fluid, b.F, b.P, b.h = a.fluid, a.F, a.P, a.h
        self._publish()


    def _no_tube(self, largest, line, refusals):
        """Message du refus : le critère que le plus gros tube ne tient pas."""
        head = "aucun tube de 1/2 à 8-1/8 in ne convient"
        if len(refusals) == len(COPPER_TYPE_L) and len(set(refusals.values())) == 1:
            return "%s : %s" % (head, refusals[largest])        # entrée refusée quel que soit le tube : motif de RefrigerantLine
        d_mm = line.D * 1e3
        if largest in refusals:
            # le calcul du plus gros tube échoue (perte de charge au-delà de la pression d'entrée, vitesse du son
            # atteinte, marche par tronçons non convergée) : le message de StraightPipe pour ce seul tube n'est pas repris
            flux = line.Inlet.F / (math.pi * line.D ** 2 / 4)
            return ("%s : la chute de température de saturation admise (%.3g K) n'est tenue par aucun tube ; même le plus "
                    "gros (%s in, %.1f mm intérieur) ne passe pas %.4g kg/s sur %.4g m équivalents (%.4g kg/m2/s : perte "
                    "de charge supérieure à la pression d'entrée, ou écoulement non calculable). Réduire le débit par tube ou la longueur"
                    % (head, self.dT_sat_max, largest, d_mm, line.Inlet.F, self.L + self.L_fittings, flux))
        missed = []
        if line.dT_sat > self.dT_sat_max:
            missed.append("chute de température de saturation %.3g K pour %.3g K admis" % (line.dT_sat, self.dT_sat_max))
        if self.v_max is not None and line.velocity > self.v_max:
            missed.append("vitesse %.3g m/s pour %.3g m/s admis" % (line.velocity, self.v_max))
        return "%s : au plus gros (%s in, %.1f mm intérieur), %s" % (head, largest, d_mm, " et ".join(missed))


def references():
    from ThermodynamicCycles.References import cite
    return [cite('mcquay_ag31_011', page='10, 25 à 28 et 49', note='Table 3')]
