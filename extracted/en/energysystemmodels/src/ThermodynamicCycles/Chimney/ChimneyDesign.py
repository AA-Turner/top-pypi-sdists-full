# -*- coding: utf-8 -*-
"""Dimensionnement d'une cheminée (DESIGN) : diamètre, hauteur ou surpression de ventilateur.

    k(d, H) rho V(d)^2 / 2 = Dt(H) - Da_requis + Db

``inconnue`` : 'diametre' (H donnée), 'hauteur' (d donné) ou 'surpression' (d et H donnés).
``Da_requis_Pa`` : dépression exigée par l'appareil ; négative s'il pousse (surpression admise).
La surpression à la température des fumées est aussi rendue à l'air ambiant, pour lire une
courbe de ventilateur : Db x Tm / To (exemples 5 et 6).

SOURCES, HYPOTHÈSES ET LIMITES : celles de ``Chimney``. Le diamètre est la valeur calculée ;
prendre le diamètre commercial au-dessus, puis relire le tirage avec ``Chimney``.

VALIDATION (test/Reference/test_ashrae_2008_cheminee.py) : calculé / publié
    Ex. 2 p. 34.15, hauteur en 610 mm : 9,43 / 9,464 m ; pertes 85,98 / 85,95 Pa.
    Ex. 3 p. 34.15 (deux chaudières fioul) : 275,4 / 276, 263,7 / 264 et 362,6 / 364 mm.
    Ex. 4 p. 34.16 (six chaudières gaz) : 544,5 / 547, 688,0 / 691 et 672,0 / 675 mm.
    Ex. 5 p. 34.16 : pertes 118,6 / 119 Pa ; surpression 92,4 / 93 Pa, 145,3 / 146 Pa à l'air ambiant.
    Ex. 6 p. 34.17 : pertes 150,4 / 150 Pa ; surpression 49,9 / 51,1 et 78,5 / 80,4 Pa. Écart de 1,2 Pa :
        la source lit 4,3 Pa/m sur la table 6, l'éq. 7 donne 4,37.
"""
from scipy.optimize import brentq

from ThermodynamicCycles.Chimney.Chimney import (
    ChimneyError, masse_volumique, perte_de_charge, references, tirage_theorique)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

__all__ = ['Object', 'NoChimneySolutionError', 'references']

INCONNUES = ('diametre', 'hauteur', 'surpression')
#: bornes de recherche (limites numériques, pas des limites d'emploi)
D_MIN, D_MAX, H_MAX = 0.02, 20.0, 1000.0


class NoChimneySolutionError(ChimneyError):
    """Aucune cheminée des bornes de recherche ne satisfait la demande."""


class Object:
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Cheminée (dimensionnement)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'F_fumees_kg_s', 'l': 'Débit de fumées', 'u': 'kg/s', 'defaut': None},
            {'k': 'T_fumees_degC', 'l': 'Température moyenne des fumées', 'u': '°C', 'defaut': None},
            {'k': 'T_air_degC', 'l': 'Température extérieure', 'u': '°C', 'defaut': 15.0},
            {'k': 'B_Pa', 'l': 'Pression atmosphérique locale', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'Da_requis_Pa', 'l': "Dépression exigée par l'appareil", 'u': 'Pa', 'defaut': 0.0},
            {'k': 'H_m', 'l': 'Hauteur (si donnée)', 'u': 'm', 'defaut': None},
            {'k': 'd_m', 'l': 'Diamètre intérieur (si donné)', 'u': 'm', 'defaut': None},
            {'k': 'L_raccordement_m', 'l': 'Longueur du conduit de raccordement', 'u': 'm', 'defaut': 0.0},
            {'k': 'kf', 'l': 'Coefficient de perte des accidents (table 9)', 'u': '-', 'defaut': 0.0},
            {'k': 'F', 'l': 'Coefficient de frottement', 'u': '-', 'defaut': 0.033},
        ],
        'choix': [{'k': 'inconnue', 'l': 'Grandeur cherchée', 'options': ['diametre', 'hauteur', 'surpression'],
                    'defaut': 'diametre'}],
        'resultats': [
            {'k': 'd_calcule_m', 'l': 'Diamètre intérieur', 'u': 'm'},
            {'k': 'H_calculee_m', 'l': 'Hauteur', 'u': 'm'},
            {'k': 'Db_Pa', 'l': 'Surpression à la température des fumées', 'u': 'Pa'},
            {'k': 'Db_air_ambiant_Pa', 'l': "Surpression à l'air ambiant", 'u': 'Pa'},
            {'k': 'dp_Pa', 'l': 'Pertes de charge', 'u': 'Pa'},
            {'k': 'V_m_s', 'l': 'Vitesse des fumées', 'u': 'm/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.inconnue = 'diametre'
        self.F_fumees_kg_s = self.T_fumees_degC = self.H_m = self.d_m = None
        self.T_air_degC, self.B_Pa, self.Da_requis_Pa = 15.0, 101325.0, 0.0
        self.L_raccordement_m, self.kf, self.F = 0.0, 0.0, 0.033
        self.df = []

    @vider_si_refus
    def calculate(self):
        if self.inconnue not in INCONNUES:
            raise ChimneyError('inconnue %r : %s' % (self.inconnue, ', '.join(INCONNUES)))
        exiges = {'diametre': ('H_m',), 'hauteur': ('d_m',), 'surpression': ('H_m', 'd_m')}[self.inconnue]
        for nom in ('F_fumees_kg_s', 'B_Pa') + exiges:
            v = getattr(self, nom)
            if v is None or not v > 0:
                raise ChimneyError('%s strictement positif exigé (reçu %r)' % (nom, v))
        if self.T_fumees_degC is None or not self.T_fumees_degC > self.T_air_degC:
            raise ChimneyError("fumées plus chaudes que l'air exigées")
        if not (self.L_raccordement_m >= 0 and self.kf >= 0):
            raise ChimneyError('longueur et kf positifs ou nuls exigés')
        if self.F is None or not self.F >= 0:
            raise ChimneyError('F (coefficient de frottement) positif ou nul exigé : le calcul par Reynolds '
                               'est dans Chimney')
        rho = masse_volumique(self.T_fumees_degC, self.B_Pa)

        def pertes(d, H):
            return perte_de_charge(self.F_fumees_kg_s, d, H + self.L_raccordement_m, self.kf, rho, self.F)

        def moteur(H):
            return tirage_theorique(H, self.T_air_degC, self.T_fumees_degC, self.B_Pa) - self.Da_requis_Pa

        d, H, self.Db_Pa = self.d_m, self.H_m, 0.0
        if self.inconnue == 'diametre':
            if moteur(H) <= 0:
                raise NoChimneySolutionError('tirage de %.1f Pa sous la dépression exigée : aucune section ne '
                                             'suffit, augmenter la hauteur' % (moteur(H) + self.Da_requis_Pa))
            ecart = lambda x: pertes(x, H)[0] - moteur(H)
            if ecart(D_MIN) < 0 or ecart(D_MAX) > 0:
                raise NoChimneySolutionError('diamètre hors de %.2f à %.0f m' % (D_MIN, D_MAX))
            d = brentq(ecart, D_MIN, D_MAX, xtol=1e-9)
        elif self.inconnue == 'hauteur':
            ecart = lambda x: pertes(d, x)[0] - moteur(x)
            if ecart(0.0) <= 0:
                raise NoChimneySolutionError("l'appareil vainc seul les pertes : aucune hauteur minimale de tirage")
            if ecart(H_MAX) > 0:
                raise NoChimneySolutionError('le frottement croît plus vite que le tirage : augmenter le diamètre')
            H = brentq(ecart, 0.0, H_MAX, xtol=1e-9)
        else:
            self.Db_Pa = max(0.0, pertes(d, H)[0] - moteur(H))
        self.d_calcule_m, self.H_calculee_m = d, H
        self.dp_Pa, self.V_m_s, self.k_total, _ = pertes(d, H)
        self.Dt_Pa = moteur(H) + self.Da_requis_Pa
        self.Db_air_ambiant_Pa = self.Db_Pa * (self.T_fumees_degC + 273.15) / (self.T_air_degC + 273.15)
        self.df = build_df(self, {
            'Inconnue': self.inconnue, 'Diamètre (m)': d, 'Hauteur (m)': H, 'k (-)': self.k_total,
            'Vitesse (m/s)': self.V_m_s, 'Tirage théorique (Pa)': self.Dt_Pa, 'Pertes de charge (Pa)': self.dp_Pa,
            'Surpression aux fumées (Pa)': self.Db_Pa, "Surpression à l'air ambiant (Pa)": self.Db_air_ambiant_Pa})
