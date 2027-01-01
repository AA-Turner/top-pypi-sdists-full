# -*- coding: utf-8 -*-
"""Four industriel (DESIGN) : production visée -> débit de combustible et puissance des brûleurs.

    m_c = (Q_utile + Q_ouvertures + Q_parois) / (PCS + apport de l'air préchauffé - pertes fumées et eau par kg)

Mêmes pertes, mêmes données et mêmes options que ``IndustrialFurnace``, résolues pour le combustible.

SOURCE, HYPOTHÈSES ET LIMITES : celles de ``IndustrialFurnace``.

VALIDATION (test/Reference/test_bee_four_rechauffage.py) : calculé / publié
    Four du BEE, p. 99 à 104 : 379,7 kg/h de fioul contre 368 mesurés (+3,2 %), rendement 24,65 % contre
    25,43 % (direct) et 24,02 % (indirect) publiés. L'écart est celui des deux rendements de la source.
    Air préchauffé (test/Reference/test_four_options.py) : Trinks 2004, exemple 5.1 p. 201, 85,6 / 86,3 MBtu/h ; sans
    préchauffage, exemple 7.1 p. 316, 10,3 / 10,6 MBtu/h.
"""
from ThermodynamicCycles.IndustrialFurnace.IndustrialFurnace import FurnaceBalanceError, FurnaceData, references
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

__all__ = ['Object', 'references']


class Object(FurnaceData):
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Four industriel (dimensionnement)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'F_charge_kg_s', 'l': 'Débit de charge', 'u': 'kg/s', 'defaut': None},
            {'k': 'cp_charge', 'l': 'Chaleur massique moyenne de la charge', 'u': 'J/(kg.K)', 'defaut': None},
            {'k': 'T_charge_entree_degC', 'l': "Charge à l'entrée", 'u': '°C', 'defaut': None},
            {'k': 'T_charge_sortie_degC', 'l': 'Charge à la sortie', 'u': '°C', 'defaut': None},
            {'k': 'PCS_J_kg', 'l': 'Pouvoir calorifique supérieur', 'u': 'J/kg', 'defaut': None},
            {'k': 'air_theorique', 'l': "Air théorique par kg de combustible", 'u': 'kg/kg', 'defaut': None},
            {'k': 'H2', 'l': 'Hydrogène du combustible', 'u': 'kg/kg', 'defaut': None},
            {'k': 'humidite', 'l': 'Eau du combustible', 'u': 'kg/kg', 'defaut': 0.0},
            {'k': 'O2_pct', 'l': 'Oxygène des fumées', 'u': '%', 'defaut': None},
            {'k': 'T_fumees_degC', 'l': 'Fumées après récupérateur', 'u': '°C', 'defaut': None},
            {'k': 'T_four_degC', 'l': 'Température du four', 'u': '°C', 'defaut': None},
            {'k': 'T_amb_degC', 'l': 'Ambiance', 'u': '°C', 'defaut': 25.0},
            {'k': 'emissivite', 'l': 'Émissivité des ouvertures', 'u': '-', 'defaut': 0.8},
            {'k': 'ouvertures', 'l': 'Ouvertures : [(aire m2, facteur Fig. 4.13), ...]', 'u': '', 'defaut': []},
            {'k': 'parois', 'l': 'Parois : [(aire m2, T °C, flux W/m2 ou vide), ...]', 'u': '', 'defaut': []},
            {'k': 'T_air_degC', 'l': "Air de combustion préchauffé (vide : air ambiant)", 'u': '°C', 'defaut': None},
            {'k': 'dH_charge_J_kg', 'l': 'Fusion ou réaction de la charge (> 0 absorbée)', 'u': 'J/kg', 'defaut': 0.0},
            {'k': 'emissivite_paroi', 'l': 'Émissivité des parois (convection et rayonnement)', 'u': '-', 'defaut': None},
            {'k': 'dimension_paroi_m', 'l': 'Hauteur ou diamètre des parois', 'u': 'm', 'defaut': None},
        ],
        'choix': [
            {'k': 'relation_parois', 'l': 'Perte des parois sans flux donné', 'defaut': 'BEE (200 °C au plus)',
             'options': ['BEE (200 °C au plus)', 'convection et rayonnement']},
            {'k': 'forme_parois', 'l': 'Forme des parois (convection et rayonnement)', 'defaut': 'paroi verticale',
             'options': ['paroi verticale', 'cylindre horizontal']},
        ],
        'resultats': [
            {'k': 'F_combustible_calcule_kg_s', 'l': 'Débit de combustible', 'u': 'kg/s'},
            {'k': 'P_bruleurs_W', 'l': 'Puissance des brûleurs (PCS)', 'u': 'W'},
            {'k': 'rendement', 'l': 'Rendement (PCS)', 'u': '-'},
            {'k': 'Q_utile_W', 'l': 'Chaleur reçue par la charge', 'u': 'W'},
        ],
    }

    @vider_si_refus
    def calculate(self):
        self._communs()
        disponible = self.PCS_J_kg - sum(self._par_kg) + self._air_par_kg
        if disponible <= 0:
            raise FurnaceBalanceError('les fumées emportent tout le PCS : baisser O2 ou leur température')
        self.F_combustible_calcule_kg_s = (self.Q_utile_W + self.Q_ouvertures_W + self.Q_parois_W) / disponible
        self.P_bruleurs_W = self.F_combustible_calcule_kg_s * self.PCS_J_kg
        self.rendement = self.Q_utile_W / self.P_bruleurs_W
        self.df = build_df(self, {
            'Combustible (kg/s)': self.F_combustible_calcule_kg_s, 'Puissance des brûleurs (W PCS)': self.P_bruleurs_W,
            'Utile (W)': self.Q_utile_W, 'Rendement (%)': 100 * self.rendement})
