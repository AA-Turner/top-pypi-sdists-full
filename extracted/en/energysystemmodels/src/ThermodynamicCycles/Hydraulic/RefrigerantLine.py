# -*- coding: utf-8 -*-
"""Tuyauterie frigorifique : aspiration, refoulement ou liquide, chute de température de saturation (COMPORTEMENT).

Frottement par ``StraightPipe`` (Darcy et Colebrook, rugosité du cuivre par défaut) sur la longueur droite plus la
longueur équivalente des raccords ; hauteur rho g ``rise``. La perte est exprimée en chute de température de
saturation, celle qui coûte au compresseur :

    dT_sat = T_sat(P1) - T_sat(P1 - dP)      point de rosée pour la vapeur, point de bulle pour le liquide

Ligne liquide : ``subcooling_required`` est le sous-refroidissement qui évite la revaporisation avant le détendeur,
frottement et hauteur compris. Colonne montante de vapeur : ``friction_gradient`` se compare au gradient minimal de
retour d'huile, champ ``oil_gradient_min``.

SOURCES (``references()``) : McQuay AG 31-011 ; ASHRAE Refrigeration 2018, ch. 1.

VALIDATION (test/Reference/test_vb144_two_phase_and_refrigerant.py), calculé / publié
    McQuay, p. 25 à 28 (R-134a, 50 tons, aspiration à 40 °F surchauffée de 10 °F, liquide à 120 °F) :
        3-1/8 in, 22 ft : 0,38 / 0,41 psi et 0,39 / 0,42 °F ; 2-5/8 in, 42 ft : 1,75 / 1,78 psi et 1,84 / 1,84 °F.
    McQuay, Table 7, p. 52 (R-134a, saturé à 40 °F, liquide à 105 °F) : débits de 1-3/8 à 4-1/8 in pour 1,93 psi
        par 100 ft : 1,93 à 1,94 psi calculés, 2,03 à 2,04 / 2 °F.
    McQuay, Table 8, p. 53 (R-410A, 140,8 tons, 3-1/8 in) : 4,52 / 4,50 psi ; 2,01 / 2 °F.
    McQuay, p. 20 et 21 (liquide R-410A, 60 tons, 1-3/8 in, 113,6 ft, montée de 20 ft) : colonne 7,94 / 8,6 psi ;
        frottement 3,93 / 3,23 psi (+22 %) ; total 11,87 / 11,83 psi ; sous-refroidissement 2,15 / 2,2 °F.
        ÉCART DÉCLARÉ : la source arrondit la colonne à 0,43 psi/ft (0,40 calculé à 120 °F) ; son frottement suit une
        table en débit^1,8 extrapolée d'une condensation à 105 °F.

LIMITES
    * Monophasique : une entrée à titre compris entre 0 et 1 est refusée (prendre ``StraightPipe``).
    * Si le liquide se vaporise en route (``flash`` = oui), la perte réelle dépasse celle affichée.
    * Pertes thermiques négligées (enthalpie constante) ; pas de chute de saturation au-dessus du point critique.
    * Aucune formule de débit minimal de retour d'huile : seul le gradient minimal d'ASHRAE est comparé. Valeurs
      publiées p. 1.18, à saisir : 80 Pa/m jusqu'à 50 mm et 45 Pa/m au-delà pour une aspiration à -18 °C ; 100 et
      57 Pa/m à -46 °C.
"""
import math

from ThermodynamicCycles._interface_model import InterfaceModel, prop, set_port
from ThermodynamicCycles.Hydraulic.StraightPipe import line_pressure_drop
from ThermodynamicCycles.results_frame import vider_si_refus

G = 9.80665


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Tuyauterie frigorifique',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre intérieur', 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur droite', 'u': 'm', 'defaut': None},
            {'k': 'L_fittings', 'l': 'Longueur équivalente des raccords', 'u': 'm', 'defaut': 0.0},
            {'k': 'rise', 'l': 'Dénivelé montant', 'u': 'm', 'defaut': 0.0},
            {'k': 'roughness', 'l': 'Rugosité (cuivre 1,5e-6)', 'u': 'm', 'defaut': 1.5e-6},
            {'k': 'oil_gradient_min', 'l': "Gradient minimal de retour d'huile", 'u': 'Pa/m', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'dT_sat', 'l': 'Chute de température de saturation (frottement)', 'u': 'K'},
            {'k': 'dT_sat_total', 'l': 'Chute de température de saturation (totale)', 'u': 'K'},
            {'k': 'dP_friction', 'l': 'Perte par frottement', 'u': 'Pa'},
            {'k': 'dP_static', 'l': 'Hauteur statique', 'u': 'Pa'},
            {'k': 'dP', 'l': 'Perte de charge totale', 'u': 'Pa'},
            {'k': 'friction_gradient', 'l': 'Gradient de frottement', 'u': 'Pa/m'},
            {'k': 'velocity', 'l': "Vitesse à l'entrée", 'u': 'm/s'},
            {'k': 'subcooling_required', 'l': 'Sous-refroidissement nécessaire (liquide)', 'u': 'K'},
            {'k': 'subcooling_inlet', 'l': "Sous-refroidissement à l'entrée (liquide)", 'u': 'K'},
            {'k': 'flash', 'l': 'Revaporisation avant la sortie (liquide)', 'u': ''},
            {'k': 'oil_return', 'l': "Gradient de retour d'huile atteint", 'u': ''},
        ],
        'exemple_entrees': [{'fluide': 'R134a', 'debit_kg_s': 0.5, 't_c': 10.0, 'p_bar': 3.4966}],
    }

    @vider_si_refus
    def calculate(self):
        self._start()
        self._positive('D', 'L')
        self._not_negative('L_fittings', 'roughness')
        a = self.Inlet
        if not (a.F and a.F > 0):
            raise ValueError("débit d'entrée strictement positif attendu")
        if a.P >= prop('Pcrit', 'P', a.P, 'H', a.h, a.fluid):
            raise ValueError("pression au-dessus du point critique : pas de température de saturation")
        h_l, h_g = (prop('H', 'P', a.P, 'Q', q, a.fluid) for q in (0, 1))
        if h_l + 1 < a.h < h_g - 1:
            raise ValueError("entrée diphasique (titre %.3f) : prendre StraightPipe" % ((a.h - h_l) / (h_g - h_l)))
        liquid = a.h <= h_l + 1
        rho = prop('D', 'P', a.P, 'Q', 0, a.fluid) if abs(a.h - h_l) <= 1 else prop('D', 'P', a.P, 'H', a.h, a.fluid)
        if not liquid and abs(a.h - h_g) <= 1:
            rho = prop('D', 'P', a.P, 'Q', 1, a.fluid)
        length = self.L + self.L_fittings
        # liquide saturé : 5 J/kg sous la bulle, pour rester monophasique dans StraightPipe
        h = min(a.h, h_l - 5) if liquid else a.h
        self.dP_friction = line_pressure_drop(a.fluid, a.P, h, a.F, self.D, length, roughness=self.roughness)
        self.dP_static = rho * G * self.rise
        self.dP = self.dP_friction + self.dP_static
        if self.dP >= a.P:
            raise ValueError("perte de charge %.4g Pa supérieure à la pression d'entrée" % self.dP)
        self.velocity = a.F / (rho * math.pi * self.D ** 2 / 4)
        self.friction_gradient = self.dP_friction / length

        def t_sat(P):
            return prop('T', 'P', P, 'Q', 0 if liquid else 1, a.fluid)

        self.dT_sat = t_sat(a.P) - t_sat(a.P - self.dP_friction)
        self.dT_sat_total = t_sat(a.P) - t_sat(a.P - self.dP)
        if liquid:
            self.subcooling_required = max(self.dT_sat_total, 0.0)
            self.subcooling_inlet = t_sat(a.P) - prop('T', 'P', a.P, 'H', h, a.fluid)
            self.flash = 'oui' if a.h > prop('H', 'P', a.P - self.dP, 'Q', 0, a.fluid) else 'non'
        elif self.oil_gradient_min is not None:
            self._positive('oil_gradient_min')
            self.oil_return = 'oui' if self.friction_gradient >= self.oil_gradient_min else 'non'
        set_port(self.Outlet, a.fluid, a.F, a.P - self.dP, a.h)
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('mcquay_ag31_011', page='10, 20, 21, 25 à 28, 49, 52 et 53', note='Tables 3, 7 et 8'),
            cite('ashrae_refrigeration_2018', chapter='1', page='1.2 et 1.18', note="rugosité, retour d'huile")]
