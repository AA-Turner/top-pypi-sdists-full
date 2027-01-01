# -*- coding: utf-8 -*-
"""Projet d'éclairage intérieur (DESIGN) : nombre de luminaires, méthode du flux.

    n = E A / (F UF MF)                       arrondi au-dessus (Beggs éq. 14.6)
    écartement moyen = racine(A / n) <= rapport_max x hauteur utile   (éq. 14.9)

Si l'écartement dépasse la limite du fabricant, n est augmenté jusqu'à la tenir.
L'installation retenue est relue par `Electrical.Lighting`.

SOURCES : Beggs 2009, chap. 14, p. 302 à 309 ; La Toison 1997, C 3 341, § 2.1.4.

HYPOTHÈSES ET LIMITES
* Celles d'`Electrical.Lighting`. Le module donne un nombre minimal ; la mise en
  rangées reste au projeteur (`ecartement_m` moyen seulement).
* `tolerance_pct` : déficit d'éclairement accepté avant d'ajouter un luminaire
  (0 par défaut).

VALIDATION (test/Reference/test_vb110_electrique.py, 22/12/2026)
----------------------------------------------------------------
Calculé / publié :
  Beggs Example 14.6 p. 307-309 (15 x 9 m, 500 lx, 8000 lm, MF 0,75) : n 17,8 / 17,8 -> 18
    pour le flux ; écartement 2,74 m > 1,2 x 2,2 m -> 20 / 20 luminaires, 2,60 / 2,598 m.
  La Toison § 2.1.4 p. 10-11 (8 x 5 m, 600 lx, 12 000 lm, UF 0,33) : n 6,06, publié 6 ;
    le module rend 7 sans tolérance et 6 avec 1 % (594 lx).
"""
import math

from Electrical.Cable import _positif
from Electrical.Lighting import Lighting, lire_uf, references
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

__all__ = ['LightingDesign', 'references']


class LightingDesign:
    """Nombre de luminaires d'un local rectangulaire."""

    INTERFACE = {
        'titre': "Projet d'éclairage intérieur (dimensionnement)", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'longueur_m', 'l': 'Longueur du local', 'u': 'm', 'defaut': None},
            {'k': 'largeur_m', 'l': 'Largeur du local', 'u': 'm', 'defaut': None},
            {'k': 'hauteur_utile_m', 'l': 'Hauteur du luminaire au-dessus du plan utile', 'u': 'm', 'defaut': None},
            {'k': 'E_vise_lx', 'l': 'Éclairement moyen à maintenir', 'u': 'lx', 'defaut': None},
            {'k': 'flux_luminaire_lm', 'l': "Flux des lampes d'un luminaire", 'u': 'lm', 'defaut': None},
            {'k': 'UF', 'l': "Facteur d'utilisation (vide si table)", 'u': '', 'defaut': None},
            {'k': 'table_UF', 'l': 'Table du fabricant {K: UF}', 'u': '', 'defaut': None},
            {'k': 'MF', 'l': 'Facteur de maintenance', 'u': '', 'defaut': None},
            {'k': 'rapport_ecartement_max', 'l': 'Écartement maximal / hauteur utile', 'u': '', 'defaut': None},
            {'k': 'tolerance_pct', 'l': "Déficit d'éclairement accepté", 'u': '%', 'defaut': 0.0},
            {'k': 'P_luminaire_W', 'l': "Puissance d'un luminaire", 'u': 'W', 'defaut': None},
            {'k': 'heures_an', 'l': 'Heures de fonctionnement par an', 'u': 'h', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'K', 'l': 'Indice du local', 'u': ''},
            {'k': 'n_calcule', 'l': 'Nombre calculé pour le flux', 'u': ''},
            {'k': 'n_luminaires', 'l': 'Nombre de luminaires retenu', 'u': ''},
            {'k': 'ecartement_m', 'l': 'Écartement moyen', 'u': 'm'},
            {'k': 'E_lx', 'l': 'Éclairement obtenu', 'u': 'lx'},
            {'k': 'P_W_m2', 'l': 'Puissance surfacique', 'u': 'W/m2'},
            {'k': 'energie_kWh_an', 'l': 'Consommation annuelle', 'u': 'kWh'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.longueur_m = self.largeur_m = self.hauteur_utile_m = None
        self.E_vise_lx = self.flux_luminaire_lm = None
        self.UF = self.table_UF = self.MF = self.rapport_ecartement_max = None
        self.tolerance_pct = 0.0
        self.P_luminaire_W = self.heures_an = None
        self.K = self.n_calcule = self.n_luminaires = self.ecartement_m = None
        self.E_lx = self.P_W_m2 = self.energie_kWh_an = self.installation = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        self.K, UF = lire_uf(self)
        _positif('E_vise_lx', self.E_vise_lx)
        _positif('flux_luminaire_lm', self.flux_luminaire_lm)
        if not 0.0 <= self.tolerance_pct < 100.0:
            raise ValueError("tolerance_pct dans [0 ; 100[ attendue")
        A = self.longueur_m * self.largeur_m
        self.n_calcule = self.E_vise_lx * A / (self.flux_luminaire_lm * UF * self.MF)
        n = math.ceil(self.n_calcule * (1.0 - self.tolerance_pct / 100.0) - 1e-9)
        if self.rapport_ecartement_max is not None:
            _positif('rapport_ecartement_max', self.rapport_ecartement_max)
            n = max(n, math.ceil(A / (self.rapport_ecartement_max * self.hauteur_utile_m) ** 2 - 1e-9))
        self.n_luminaires, self.ecartement_m = n, math.sqrt(A / n)
        s = self.installation = Lighting()
        s.longueur_m, s.largeur_m, s.hauteur_utile_m = self.longueur_m, self.largeur_m, self.hauteur_utile_m
        s.n_luminaires, s.flux_luminaire_lm, s.UF, s.MF = n, self.flux_luminaire_lm, UF, self.MF
        s.P_luminaire_W, s.heures_an = self.P_luminaire_W, self.heures_an
        s.calculate()
        self.E_lx, self.P_W_m2, self.energie_kWh_an = s.E_lx, s.P_W_m2, s.energie_kWh_an
        self.df = build_df(self, {
            'Indice du local': self.K, 'Nombre calculé': self.n_calcule, 'Nombre retenu': n,
            'Écartement moyen (m)': self.ecartement_m, 'Éclairement obtenu (lx)': self.E_lx,
            'Puissance surfacique (W/m2)': self.P_W_m2, 'Consommation (kWh/an)': self.energie_kWh_an})
        return self.df
