# -*- coding: utf-8 -*-
"""Éclairage intérieur d'un local rectangulaire (COMPORTEMENT, méthode du flux).

    K = L l / [H (L + l)]                  indice du local
    E = n F UF MF / (L l)                  éclairement moyen maintenu (lx)
    MF = LLMF LSF LMF RSMF                 facteur de maintenance

    économie = b [1 - exp(-a tau Av / Ap)] Ap / A      gradation selon la lumière du jour, en option (%)

n luminaires de flux F, UF facteur d'utilisation (donné, ou interpolé en K dans
la table du fabricant), H hauteur du luminaire au-dessus du plan utile.

SOURCES : Beggs 2009, chap. 14, éq. 14.6 à 14.9, p. 302 à 309 ; La Toison 1997,
C 3 341, § 2.1.3 et 2.1.4, p. 9 à 11 ; Krarti 2011, éq. 5.24 p. 5-13, éq. 5.25 et
table 5.6 p. PDF 120 (lumière du jour).

HYPOTHÈSES ET LIMITES
* Implantation régulière ; éclairement MOYEN : ni uniformité ponctuelle, ni
  éblouissement.
* Lumière du jour : moyenne annuelle d'une corrélation (a et b selon la ville, vitrage de
  transmission tau et de surface Av, zone éclairable Ap), pour des luminaires de la zone Ap gradués.
  Une autre ville demande ses propres coefficients. L'éclairement affiché reste celui des lampes seules.
* UF et flux viennent du fabricant : aucune valeur par défaut. Pas
  d'extrapolation hors de la table.
* EN 15193 (indicateur LENI) non détenue : non codée. EN 12464-1 non détenue :
  l'éclairement visé est une donnée.

VALIDATION (test/Reference/test_vb110_electrique.py, 22/12/2026)
----------------------------------------------------------------
Calculé / publié :
  Beggs Example 14.5 p. 307 : MF 0,743 / 0,74 ; Example 14.6 p. 307-308 : K 2,557 / 2,56 ;
    UF 0,632 / 0,632.
  La Toison § 2.1.4 p. 10-11 : K 1,23 / 1,23 ; UF 0,329 / 0,33 ; six luminaires de
    12 000 lm : 594 lx pour 600 lx visés (la source arrondit 72 727 lm à 72 000).
  Krarti Example 5.3 p. 5-18 : économie 32 000 / 32 000 kWh/an (énoncé « two 40-watt »,
    calcul imprimé avec quatre lampes de 32 W : c'est le calcul qui est rejoué).
  Krarti Example 5.4 p. PDF 121 (test_vb164_combustion_et_eclairage.py), lumière du jour à Denver :
    25,28 / 25,3 % ; 22 753 / 22 753 kWh/an.
"""

import math

from Electrical.Cable import _positif
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def references():
    return [cite('beggs_2009', chapter='14', page='302-309', note='éq. 14.6 à 14.9, Examples 14.5 et 14.6'),
            cite('la_toison_1997_c3341', section='2.1.3-2.1.4', table='3', page='9-11'),
            cite('krarti_2011', chapter='5', page='5-13, 5-18', note='éq. 5.24, Example 5.3'),
            cite('krarti_2011', chapter='5', table='5.6', page='PDF 120-121', note='éq. 5.25, Example 5.4')]


#: Krarti 2011, table 5.6, p. PDF 120 : coefficients a et b (%) de l'éq. 5.25, noms de villes du livre
LUMIERE_DU_JOUR = {
    'Atlanta': (19.63, 74.34), 'Chicago': (18.39, 71.66), 'Denver': (19.36, 72.86), 'Phoenix': (22.31, 74.75),
    'New York City': (18.73, 66.96), 'Washington DC': (18.69, 70.75), 'Boston': (18.69, 67.14),
    'Miami': (25.13, 74.82), 'San Francisco': (20.58, 73.95), 'Seattle': (16.60, 69.23),
    'Los Angeles': (21.96, 74.15), 'Madison': (18.79, 70.03), 'Houston': (21.64, 74.68),
    'Fort Worth': (19.70, 72.91), 'Bangor': (17.86, 70.73), 'Dodge City': (18.77, 72.62),
    'Nashville': (20.02, 70.35), 'Oklahoma City': (20.20, 74.43), 'Columbus': (18.60, 72.28),
    'Bismarck': (17.91, 71.50), 'Minneapolis': (18.16, 71.98), 'Omaha': (18.94, 72.30), 'Casper': (19.24, 72.66),
    'Portland': (17.79, 70.93), 'Montreal': (18.79, 69.83), 'Quebec': (19.07, 70.61), 'Vancouver': (16.93, 68.69),
    'Regina': (20.00, 70.54), 'Toronto': (19.30, 70.48), 'Winnipeg': (19.56, 70.85), 'Shanghai': (19.40, 67.29),
    'Kuala Lumpur': (20.15, 72.37), 'Singapore': (23.27, 73.68), 'Cairo': (26.98, 74.23),
    'Alexandria': (36.88, 74.74), 'Tunis': (25.17, 74.08), 'Sao Paulo': (29.36, 71.19), 'Mexico': (28.62, 73.63),
    'Melbourne': (19.96, 67.72), 'Rome': (16.03, 72.44), 'Frankfurt': (15.22, 69.69), 'Kuwait': (21.98, 65.31),
    'Riyadh': (21.17, 72.69),
}
SAISIS = 'Coefficients saisis'


def indice_local(longueur_m, largeur_m, hauteur_utile_m):
    """Indice du local K (Beggs éq. 14.8)."""
    for nom, v in (('longueur_m', longueur_m), ('largeur_m', largeur_m), ('hauteur_utile_m', hauteur_utile_m)):
        _positif(nom, v)
    return longueur_m * largeur_m / (hauteur_utile_m * (longueur_m + largeur_m))


def facteur_utilisation(table, K):
    """UF interpolé linéairement dans la table du fabricant {K: UF} ; refus hors de la table."""
    points = sorted((float(k), float(v)) for k, v in table.items())
    if not points or not points[0][0] <= K <= points[-1][0]:
        raise ValueError(f"indice du local {K:.2f} hors de la table des facteurs d'utilisation")
    for (k0, u0), (k1, u1) in zip(points, points[1:]):
        if K <= k1:
            return u0 + (u1 - u0) * (K - k0) / (k1 - k0)
    return points[0][1]


def facteur_maintenance(LLMF, LSF, LMF, RSMF):
    """MF = flux de la lampe x survie x encrassement du luminaire x encrassement des parois (Example 14.5)."""
    produit = 1.0
    for nom, v in (('LLMF', LLMF), ('LSF', LSF), ('LMF', LMF), ('RSMF', RSMF)):
        if not 0.0 < v <= 1.0:
            raise ValueError(f"{nom} dans ]0 ; 1] attendu (reçu {v!r})")
        produit *= v
    return produit


def lire_uf(modele):
    """(K, UF) d'un objet portant dimensions, `UF` ou `table_UF`, et `MF` contrôlé."""
    K = indice_local(modele.longueur_m, modele.largeur_m, modele.hauteur_utile_m)
    if (modele.UF is None) == (modele.table_UF is None):
        raise ValueError("donner UF ou table_UF {K: UF} (fabricant), pas les deux")
    UF = modele.UF if modele.UF is not None else facteur_utilisation(modele.table_UF, K)
    _positif('UF', UF)
    if modele.MF is None or not 0.0 < modele.MF <= 1.0:
        raise ValueError(f"MF (facteur de maintenance) dans ]0 ; 1] exigé (reçu {modele.MF!r})")
    return K, UF


def economie_lumiere_du_jour(a, b, transmission, surface_vitree_m2, surface_peripherie_m2, surface_eclairee_m2):
    """Part de la consommation d'éclairage économisée par gradation, en % (Krarti éq. 5.25)."""
    for nom, v in (('coefficient a', a), ('coefficient b', b), ('surface vitrée', surface_vitree_m2),
                   ('surface éclairable par le jour', surface_peripherie_m2)):
        _positif(nom, v)
    if transmission is None or not 0.0 < transmission <= 1.0:
        raise ValueError(f"transmission lumineuse du vitrage dans ]0 ; 1] attendue (reçu {transmission!r})")
    if b > 100.0:
        raise ValueError(f"coefficient b : 100 % au plus (reçu {b!r})")
    if surface_peripherie_m2 > surface_eclairee_m2:
        raise ValueError("surface éclairable par le jour supérieure à la surface éclairée")
    return (b * (1.0 - math.exp(-a * transmission * surface_vitree_m2 / surface_peripherie_m2))
            * surface_peripherie_m2 / surface_eclairee_m2)


class Lighting:
    """Installation d'éclairage existante : éclairement, puissance et consommation."""

    INTERFACE = {
        'titre': 'Éclairage intérieur (installation existante)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'longueur_m', 'l': 'Longueur du local', 'u': 'm', 'defaut': None},
            {'k': 'largeur_m', 'l': 'Largeur du local', 'u': 'm', 'defaut': None},
            {'k': 'hauteur_utile_m', 'l': 'Hauteur du luminaire au-dessus du plan utile', 'u': 'm', 'defaut': None},
            {'k': 'n_luminaires', 'l': 'Nombre de luminaires', 'u': '', 'defaut': None},
            {'k': 'flux_luminaire_lm', 'l': "Flux des lampes d'un luminaire", 'u': 'lm', 'defaut': None},
            {'k': 'UF', 'l': "Facteur d'utilisation (vide si table)", 'u': '', 'defaut': None},
            {'k': 'table_UF', 'l': 'Table du fabricant {K: UF}', 'u': '', 'defaut': None},
            {'k': 'MF', 'l': 'Facteur de maintenance', 'u': '', 'defaut': None},
            {'k': 'P_luminaire_W', 'l': "Puissance d'un luminaire", 'u': 'W', 'defaut': None},
            {'k': 'heures_an', 'l': 'Heures de fonctionnement par an', 'u': 'h', 'defaut': None},
            {'k': 'transmission_vitrage', 'l': 'Lumière du jour : transmission lumineuse du vitrage (0 à 1)', 'u': '',
             'defaut': None},
            {'k': 'surface_vitree_m2', 'l': 'Lumière du jour : surface vitrée', 'u': 'm2', 'defaut': None},
            {'k': 'surface_peripherie_m2', 'l': 'Lumière du jour : surface au sol dont les lampes sont graduées',
             'u': 'm2', 'defaut': None},
            {'k': 'coefficient_a', 'l': 'Lumière du jour : coefficient a saisi', 'u': '', 'defaut': None},
            {'k': 'coefficient_b', 'l': 'Lumière du jour : coefficient b saisi', 'u': '%', 'defaut': None},
        ],
        'choix': [
            {'k': 'lumiere_du_jour', 'l': 'Gradation selon la lumière du jour', 'options': ['Non', 'Oui'],
             'defaut': 'Non'},
            {'k': 'ville', 'l': 'Lumière du jour : ville (Krarti, table 5.6)', 'options': [
                'Coefficients saisis',
                'Atlanta', 'Chicago', 'Denver', 'Phoenix', 'New York City', 'Washington DC', 'Boston', 'Miami',
                'San Francisco', 'Seattle', 'Los Angeles', 'Madison', 'Houston', 'Fort Worth', 'Bangor',
                'Dodge City', 'Nashville', 'Oklahoma City', 'Columbus', 'Bismarck', 'Minneapolis', 'Omaha', 'Casper',
                'Portland', 'Montreal', 'Quebec', 'Vancouver', 'Regina', 'Toronto', 'Winnipeg', 'Shanghai',
                'Kuala Lumpur', 'Singapore', 'Cairo', 'Alexandria', 'Tunis', 'Sao Paulo', 'Mexico', 'Melbourne',
                'Rome', 'Frankfurt', 'Kuwait', 'Riyadh'],
             'defaut': 'Coefficients saisis'},
        ],
        'resultats': [
            {'k': 'K', 'l': 'Indice du local', 'u': ''},
            {'k': 'UF_retenu', 'l': "Facteur d'utilisation", 'u': ''},
            {'k': 'E_lx', 'l': 'Éclairement moyen maintenu', 'u': 'lx'},
            {'k': 'P_W', 'l': 'Puissance installée', 'u': 'W'},
            {'k': 'P_W_m2', 'l': 'Puissance surfacique', 'u': 'W/m2'},
            {'k': 'W_m2_100lx', 'l': 'Puissance surfacique pour 100 lx', 'u': 'W/m2'},
            {'k': 'energie_kWh_an', 'l': 'Consommation annuelle', 'u': 'kWh'},
            {'k': 'economie_jour_pct', 'l': 'Lumière du jour : part économisée', 'u': '%'},
            {'k': 'economie_jour_kWh_an', 'l': 'Lumière du jour : économie annuelle', 'u': 'kWh'},
            {'k': 'energie_apres_kWh_an', 'l': 'Consommation annuelle avec gradation', 'u': 'kWh'},
            {'k': 'message', 'l': 'À retenir', 'u': ''},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.longueur_m = self.largeur_m = self.hauteur_utile_m = None
        self.n_luminaires = self.flux_luminaire_lm = None
        self.UF = self.table_UF = self.MF = None
        self.P_luminaire_W = self.heures_an = None
        self.lumiere_du_jour, self.ville = 'Non', SAISIS
        self.transmission_vitrage = self.surface_vitree_m2 = self.surface_peripherie_m2 = None
        self.coefficient_a = self.coefficient_b = None
        self.economie_jour_pct = self.economie_jour_kWh_an = self.energie_apres_kWh_an = self.message = None
        self.K = self.UF_retenu = self.E_lx = None
        self.P_W = self.P_W_m2 = self.W_m2_100lx = self.energie_kWh_an = None
        self.df = []

    def _lumiere_du_jour(self, A):
        """Option : lignes du tableau. Sans elle, une saisie restée remplie est signalée."""
        saisis = self.coefficient_a is not None or self.coefficient_b is not None
        if self.lumiere_du_jour not in ('Non', 'Oui'):
            raise ValueError(f"lumiere_du_jour : 'Non' ou 'Oui' attendu (reçu {self.lumiere_du_jour!r})")
        if self.lumiere_du_jour == 'Non':
            if not (saisis or self.ville != SAISIS or self.transmission_vitrage is not None
                    or self.surface_vitree_m2 is not None or self.surface_peripherie_m2 is not None):
                self.message = ''
                return {}
            self.message = 'Saisies de lumière du jour ignorées : gradation sur « Non ».'
            return {'À retenir': self.message}
        messages = []
        if self.ville == SAISIS:
            a, b = self.coefficient_a, self.coefficient_b
        elif self.ville in LUMIERE_DU_JOUR:
            a, b = LUMIERE_DU_JOUR[self.ville]
            if saisis:
                messages.append('Coefficients saisis ignorés : ceux de %s sont utilisés.' % self.ville)
        else:
            raise ValueError(f"ville {self.ville!r} absente de la table 5.6 de Krarti : saisir a et b")
        self.economie_jour_pct = economie_lumiere_du_jour(a, b, self.transmission_vitrage, self.surface_vitree_m2,
                                                          self.surface_peripherie_m2, A)
        if self.energie_kWh_an is None:
            messages.append("Économie en kWh non calculée : puissance d'un luminaire ou heures par an manquantes.")
        else:
            self.economie_jour_kWh_an = self.energie_kWh_an * self.economie_jour_pct / 100.0
            self.energie_apres_kWh_an = self.energie_kWh_an - self.economie_jour_kWh_an
        self.message = ' '.join(messages)
        return {'Lumière du jour, part économisée (%)': self.economie_jour_pct,
                'Lumière du jour, économie (kWh/an)': self.economie_jour_kWh_an,
                'Consommation avec gradation (kWh/an)': self.energie_apres_kWh_an, 'À retenir': self.message}

    @vider_si_refus
    def calculate(self):
        self.economie_jour_pct = self.economie_jour_kWh_an = self.energie_apres_kWh_an = self.message = None
        self.K, self.UF_retenu = lire_uf(self)
        _positif('n_luminaires', self.n_luminaires)
        _positif('flux_luminaire_lm', self.flux_luminaire_lm)
        A = self.longueur_m * self.largeur_m
        self.E_lx = self.n_luminaires * self.flux_luminaire_lm * self.UF_retenu * self.MF / A
        self.P_W = self.P_W_m2 = self.W_m2_100lx = self.energie_kWh_an = None
        if self.P_luminaire_W is not None:
            _positif('P_luminaire_W', self.P_luminaire_W)
            self.P_W = self.n_luminaires * self.P_luminaire_W
            self.P_W_m2 = self.P_W / A
            self.W_m2_100lx = 100.0 * self.P_W_m2 / self.E_lx
        if self.heures_an is not None:
            if self.P_W is None or not 0.0 <= self.heures_an <= 8784.0:
                raise ValueError("heures_an : entre 0 et 8784, avec P_luminaire_W")
            self.energie_kWh_an = self.P_W * self.heures_an / 1000.0
        jour = self._lumiere_du_jour(A)
        self.df = build_df(self, {
            'Indice du local': self.K, "Facteur d'utilisation": self.UF_retenu, 'Éclairement (lx)': self.E_lx,
            'Puissance (W)': self.P_W, 'Puissance surfacique (W/m2)': self.P_W_m2,
            'W/m2 pour 100 lx': self.W_m2_100lx, 'Consommation (kWh/an)': self.energie_kWh_an, **jour})
        return self.df
