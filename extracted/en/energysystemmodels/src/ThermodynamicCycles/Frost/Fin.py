"""Fin -- ailette froide (Modelica Croissance_Du_Givre.Fin).

Fournit la temperature de paroi Tp et la surface d'echange A_T au modele de
croissance du givre. Equivalent du connecteur Paroi cote Modelica.
"""

import math
import pandas as pd
from ThermodynamicCycles.results_frame import with_timestamp


class Object:
    INTERFACE = {'titre': 'Ailette givrante (surface d’échange)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'R_tube', 'l': 'Rayon du tube', 'u': 'm', 'defaut': 0.0127}, {'k': 'h_fin', 'l': 'Hauteur d’ailette', 'u': 'm', 'defaut': 0.015075}, {'k': 'Tp', 'l': 'Température de paroi', 'u': 'K', 'defaut': 248.0}, {'k': 'A_T_override', 'l': 'Surface imposée', 'u': 'm²', 'defaut': None}], 'choix': [{'k': 'surface', 'l': 'Surface transmise au givre', 'options': ['plaque_modelica', 'ailette'], 'defaut': 'plaque_modelica'}], 'resultats': [{'k': 'A_fin', 'l': 'Surface de l’ailette annulaire', 'u': 'm²'}, {'k': 'A_T', 'l': 'Surface transmise', 'u': 'm²'}, {'k': 'A_T_source', 'l': 'Origine de la surface', 'u': ''}]}

    def __init__(self):
        # Parametres geometriques (defauts du Modelica)
        self.Timestamp = None
        self.R_tube = 0.0254 / 2     # m  -- rayon tube
        self.h_fin = 0.015075        # m  -- hauteur ailette
        self.Tp = 248.0              # K  -- temp paroi (-25 degC)
        self.A_T_override = None     # m2 -- prioritaire si renseigné
        # Surface transmise au givre (corrigé le 28/09/2026 : A_fin était
        # calculée puis ignorée, sans le dire) :
        #   'plaque_modelica' (défaut) : 0.506 x 0.304 m², la plaque du
        #       modèle Modelica porté (L = 0.506 m côté Air) ;
        #   'ailette' : A_fin, l'ailette annulaire double face calculée ici.
        self.surface = 'plaque_modelica'
        self.A_T_source = None       # d'où vient A_T (publié)

        # Sorties
        self.A_fin = None
        self.A_T = None
        self.df = None

    def calculate(self):
        self.A_fin = 2 * math.pi * ((self.R_tube + self.h_fin) ** 2 - self.R_tube ** 2)
        if self.A_T_override is not None:
            self.A_T, self.A_T_source = self.A_T_override, 'A_T_override'
        elif self.surface == 'plaque_modelica':
            # Modelica fixe A_T = 0.506 * 0.304 directement
            self.A_T, self.A_T_source = 0.506 * 0.304, 'plaque_modelica'
        elif self.surface == 'ailette':
            self.A_T, self.A_T_source = self.A_fin, 'ailette'
        else:
            raise ValueError("Frost.Fin : surface = %r inconnue ('plaque_modelica' "
                             "ou 'ailette')." % (self.surface,))

        self.df = pd.DataFrame(
            {'Fin': [self.Tp - 273.15, self.A_fin, self.A_T, self.R_tube, self.h_fin]},
            index=['Tp_degC', 'A_fin_m2', 'A_T_m2', 'R_tube_m', 'h_fin_m'])
        with_timestamp(self)
