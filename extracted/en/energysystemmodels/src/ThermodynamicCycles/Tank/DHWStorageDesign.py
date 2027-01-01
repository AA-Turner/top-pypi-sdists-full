"""DHWStorageDesign -- puissance et volume de stockage d'eau chaude sanitaire (DESIGN).

Deux méthodes d'ASHRAE Handbook, HVAC Applications 2007 (SI), ch. 49 :

1. PROFIL DE POINTE cumulé (immeubles d'habitation, p. 49.14-49.15). Pour une
   durée de pointe theta et le volume V(theta) puisé pendant cette durée :
       puissance absorbée  P = rho cp (V/theta) (T_ecs - T_ef) / rendement
       volume du ballon    V_ballon = V / part_utile
   Chaque durée donne un couple (P, V_ballon) suffisant ; le choix est
   économique : peu de stockage et forte puissance, ou l'inverse.
2. APPAREILS SANITAIRES (table 10 p. 49.19) : somme des débits horaires, puis
   coefficient de demande et coefficient de stockage du type de bâtiment.

La régulation, le comportement du ballon dans le temps et les pertes sont hors
de ce module : voir ``MixedStorage`` et ``StratifiedStorageTank``.

LIMITES
* Pertes du ballon et du bouclage NON comptées : à ajouter à la puissance
  (note des exemples p. 49.16).
* Table 8 : litres par personne à 49 °C au point de puisage. Table 10 : eau à
  60 °C, données antérieures aux appareils à faible débit, et coefficient de
  demande non valable pour très peu d'appareils (p. 49.17) ; la demande
  retenue n'est jamais inférieure à celle du plus gros appareil (même page).
* part_utile : 0,70 dans les exemples ; la source donne 0,60 à 0,80 (p. 49.15).
* Prévention des légionelles (température, bouclage) : non traitée.
* Tables américaines ; aucune équivalence avec un usage français n'est affirmée.

VALIDATION (test/Reference/test_ashrae_vase_expansion_ecs.py, 22/12/2026)
------------------------------------------------------------------------
* Example 1 p. 49.15 et table 9 : 198 personnes, profil moyen, 4 -> 50 °C,
  rendement 80 %, 70 % utile. Sept couples : volumes puisés et ballons à
  0,1 % près (515 L et 735 / 736 L à 5 min ; 3 604 et 5 148 / 5 149 L à
  60 min), 0,3 % sur le jour entier (185 L/pers. en table 8, 185,5 en table 9) ;
  puissances à 1,2 % près (413 / 409 kW à 5 min, 241 / 240 à 60 min), la
  source calculant sur un débit arrondi (1,716 -> 1,7 L/s).
* Example 6 p. 49.17 et 49.19 : appareils d'un immeuble. Demande possible
  9 576 L/h imprimée ; la somme de ses propres lignes, avec 60 lavabos x 7,6 =
  456 L/h, vaut 9 576 (la ligne « 46 L/h » est une coquille). Demande probable
  2 873 / 2 870 L/h ; 0,80 L/s ; stockage 3 591 / 3 590 L.
"""
import pandas as pd

from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('ashrae_hvac_applications_2007', chapter='49', page='49.14-49.19')

RHO = 1.0          # kg/L, éq. 14 p. 49.19
CP = 4186.8        # J/(kg.K), éq. 14 p. 49.19

#: Table 8 p. 49.14 : litres par personne à 49 °C, cumul par durée de pointe (min) ; 1440 = jour maximal
PROFILS = {
    'faible': {5: 1.5, 15: 3.8, 30: 6.4, 60: 10.6, 120: 17.0, 180: 23.1, 1440: 76.0},
    'moyen': {5: 2.6, 15: 6.4, 30: 11.0, 60: 18.2, 120: 30.3, 180: 41.6, 1440: 185.0},
    'eleve': {5: 4.5, 15: 11.4, 30: 19.3, 60: 32.2, 120: 54.9, 180: 71.9, 1440: 340.0},
}

#: Table 10 p. 49.19, colonnes
BATIMENTS = ('immeuble', 'club', 'gymnase', 'hopital', 'hotel', 'usine', 'bureaux', 'residence', 'ecole', 'ymca')
#: Table 10 p. 49.19 : L/h par appareil, eau à 60 °C ; None = pas de valeur publiée.
#: Le lave-vaisselle n'est pas repris : la source renvoie au constructeur.
APPAREILS = {
    'lavabo_prive': (7.6,) * 10,
    'lavabo_public': (15, 23, 30, 23, 30, 45.5, 23, None, 57, 30),
    'baignoire': (76, 76, 114, 76, 76, None, None, 76, None, 114),
    'pediluve': (11, 11, 46, 11, 11, 46, None, 11, 11, 46),
    'evier_cuisine': (38, 76, None, 76, 114, 76, 76, 38, 76, 76),
    'bac_a_laver': (76, 106, None, 106, 106, None, None, 76, None, 106),
    'evier_office': (19, 38, None, 38, 38, None, 38, 19, 38, 38),
    'douche': (114, 568, 850, 284, 284, 850, 114, 114, 850, 850),
    'evier_service': (76, 76, None, 76, 114, 76, 76, 57, 76, 76),
}
COEF_DEMANDE = (0.30, 0.30, 0.40, 0.25, 0.25, 0.40, 0.30, 0.30, 0.40, 0.40)
COEF_STOCKAGE = (1.25, 0.90, 1.00, 0.60, 0.80, 1.00, 2.00, 0.70, 1.00, 1.00)


def option_chauffage_stockage(volume_L, duree_min, T_ecs_degC, T_ef_degC, rendement, part_utile):
    """Couple (puissance absorbée W, volume du ballon L) pour un volume puisé en ``duree_min`` (p. 49.15)."""
    if not (volume_L > 0.0 and duree_min > 0.0):
        raise ValueError("volume puisé et durée strictement positifs attendus (reçu %r L, %r min)."
                         % (volume_L, duree_min))
    if not T_ecs_degC > T_ef_degC:
        raise ValueError("eau chaude (%.1f °C) plus chaude que l'eau froide (%.1f °C) attendue."
                         % (T_ecs_degC, T_ef_degC))
    for nom, v in (('rendement', rendement), ('part_utile', part_utile)):
        if not 0.0 < v <= 1.0:
            raise ValueError("%s attendu dans ]0, 1] (reçu %r)." % (nom, v))
    debit = volume_L / (duree_min * 60.0)
    return debit * RHO * CP * (T_ecs_degC - T_ef_degC) / rendement, volume_L / part_utile


def demande_appareils(batiment, appareils):
    """Méthode par appareils (table 10). ``appareils`` = {nom: nombre}.

    Rend un dict : demande possible et probable (L/h), débit du producteur
    (L/s) et volume de stockage (L).
    """
    if batiment not in BATIMENTS:
        raise ValueError("bâtiment %r absent de la table 10 (admis : %s)." % (batiment, ', '.join(BATIMENTS)))
    j = BATIMENTS.index(batiment)
    possible, plus_gros = 0.0, 0.0
    for nom, n in appareils.items():
        if nom not in APPAREILS:
            raise ValueError("appareil %r absent de la table 10 (admis : %s)." % (nom, ', '.join(APPAREILS)))
        if n < 0:
            raise ValueError("nombre d'appareils négatif pour %s." % nom)
        unitaire = APPAREILS[nom][j]
        if n and unitaire is None:
            raise ValueError("la table 10 ne donne pas de valeur pour %s en %s." % (nom, batiment))
        if n:
            possible += n * unitaire
            plus_gros = max(plus_gros, unitaire)
    if possible <= 0.0:
        raise ValueError("aucun appareil : rien à dimensionner.")
    probable = max(possible * COEF_DEMANDE[j], plus_gros)
    return {'demande_possible_L_h': possible, 'demande_probable_L_h': probable,
            'debit_producteur_L_s': probable / 3600.0, 'stockage_L': probable * COEF_STOCKAGE[j]}


class Object:
    """Immeuble d'habitation : couples puissance / stockage par le profil de pointe (table 8)."""
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': "Eau chaude sanitaire : puissance et stockage (dimensionnement)",
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'n_personnes', 'l': "Nombre d'occupants", 'u': '-', 'defaut': 100},
            {'k': 'T_ecs_degC', 'l': 'Température de production', 'u': '°C', 'defaut': 50.0},
            {'k': 'T_ef_degC', 'l': "Température d'eau froide", 'u': '°C', 'defaut': 4.0},
            {'k': 'rendement', 'l': 'Rendement du producteur', 'u': '-', 'defaut': 0.8},
            {'k': 'part_utile', 'l': 'Part utile du ballon', 'u': '-', 'defaut': 0.7},
        ],
        'choix': [
            {'k': 'profil', 'l': 'Niveau de consommation', 'options': ['faible', 'moyen', 'eleve'],
             'defaut': 'moyen'},
            {'k': 'duree_pointe_min', 'l': 'Durée de pointe retenue (min)',
             'options': [5, 15, 30, 60, 120, 180, 1440], 'defaut': 60},
        ],
        'resultats': [
            {'k': 'V_puise_L', 'l': 'Volume puisé pendant la pointe', 'u': 'L'},
            {'k': 'P_W', 'l': 'Puissance absorbée par le producteur', 'u': 'W'},
            {'k': 'V_ballon_L', 'l': 'Volume du ballon', 'u': 'L'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.n_personnes = 100
        self.profil = 'moyen'
        self.duree_pointe_min = 60
        self.T_ecs_degC = 50.0
        self.T_ef_degC = 4.0
        self.rendement = 0.8
        self.part_utile = 0.7
        self.V_puise_L = None
        self.P_W = None
        self.V_ballon_L = None
        self.options = None         # toutes les durées de la table 8
        self.df = []

    @vider_si_refus
    def calculate(self):
        if self.profil not in PROFILS:
            raise ValueError("profil %r inconnu (admis : %s)." % (self.profil, ', '.join(PROFILS)))
        table = PROFILS[self.profil]
        if self.duree_pointe_min not in table:
            raise ValueError("durée de pointe %r absente de la table 8 (admises : %s min)."
                             % (self.duree_pointe_min, ', '.join(map(str, table))))
        lignes = []
        for duree, litres in table.items():
            volume = litres * self.n_personnes
            P, V = option_chauffage_stockage(volume, duree, self.T_ecs_degC, self.T_ef_degC,
                                             self.rendement, self.part_utile)
            lignes.append({'duree_min': duree, 'V_puise_L': volume, 'P_W': P, 'V_ballon_L': V})
            if duree == self.duree_pointe_min:
                self.V_puise_L, self.P_W, self.V_ballon_L = volume, P, V
        self.options = pd.DataFrame(lignes).set_index('duree_min')
        self.df = pd.DataFrame({'DHWStorageDesign': [
            self.Timestamp, self.profil, self.n_personnes, self.duree_pointe_min, self.V_puise_L,
            self.P_W / 1000.0, self.V_ballon_L]},
            index=['Timestamp', 'profil', 'n_personnes', 'duree_pointe_min', 'V_puise_L', 'P_kW', 'V_ballon_L'])
