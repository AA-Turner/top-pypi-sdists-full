# -*- coding: utf-8 -*-
"""Énergie de broyage : lois de Bond, de Kick et de Rittinger (COMPORTEMENT).

    Bond       E = 10 Wi (1/sqrt(d2) - 1/sqrt(d1))   kWh/tonne courte, d en µm
    Kick       E = K ln(d1/d2)
    Rittinger  E = K (1/d2 - 1/d1)

d1, d2 : mailles laissant passer 80 % de l'alimentation et du produit. ``Wi`` (indice de travail)
en kWh par tonne COURTE (907,185 kg), comme la table 12.4. Le résultat est aussi donné par tonne
métrique. K se cale sur un essai avec ``constant_from_test`` : une constante ne vaut que pour le
même matériau et la même plage de tailles.

SOURCES (``references()``) : Couper et al. 2010, § 12.3, éq. 12.6 et table 12.4, p. 365 ;
Richardson, Harker et Backhurst 2002 (Coulson et Richardson vol. 2), éq. 2.3 à 2.6, p. 100 à 102.

VALIDATION (test/Reference/test_vb113_solids.py), calculé / publié
    Couper, Example 12.1, p. 365, clinker 1500 -> 75 µm, Wi = 13,49 : 12,09 / 12,1 kWh/tonne courte.
    Coulson et Richardson, Example 2.1, p. 101 et 102, essai 50 -> 10 mm à 13 kJ/kg, puis 75 -> 25 mm :
        Rittinger 4,33 / 4,33 kJ/kg ; Kick 8,87 / 8,88 kJ/kg (constante arrondie à 8,08 dans le livre).
    Towler et Sinnott 2022, Example 18.5, p. 811, calcaire 15 -> 0,85 mm, Ei = 11,6 :
        3,03 kWh/tonne courte et 3,34 kWh/t. Le livre imprime 30,3e3 et 33,3 MWh/t : mêmes chiffres,
        10 000 fois trop. Son éq. 18.33 porte un facteur 100 avec d en mètres ; la définition de Bond
        (Wi = énergie jusqu'à 100 µm) impose 0,01. Son recoupement par une machine de 155 kW à
        15 t/h est faux aussi : 155/15 = 10,3 kWh/t, et non 37,2 MWh/t.

LIMITES : aucun facteur correctif (broyage à sec, circuit ouvert, surbroyage) ; rendement du
moteur et de la transmission à compter en aval.
"""
import math

from ThermodynamicCycles.SolidsHandling._units import SHORT_TON, SolidsHandlingError, clear_results, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: Indices de travail, kWh/tonne courte (Couper 2010, table 12.4, p. 365, d'après Bond 1961) : extrait.
WORK_INDEX = {
    'andesite': 22.13, 'barite': 6.24, 'basalte': 20.41, 'bauxite': 9.45, 'clinker': 13.49,
    'cru de ciment': 10.57, 'argile': 7.10, 'charbon': 11.37, 'coke': 20.70, 'dolomie': 11.31,
    'feldspath': 11.67, 'granite': 14.39, 'gravier': 25.17, 'gypse': 8.16, 'minerai de fer': 15.44,
    'calcaire': 11.61, 'quartzite': 12.18, 'quartz': 12.77, 'gres': 11.53, 'schiste': 16.40,
    'silice': 13.53, 'laitier': 15.76, 'ardoise': 13.83,
}
LAWS = ('bond', 'kick', 'rittinger')


def _sizes(d1, d2):
    positive(d1=d1, d2=d2)
    if not d1 > d2:
        raise SolidsHandlingError("le produit (%g) doit être plus fin que l'alimentation (%g)" % (d2, d1))


def bond_energy(work_index, d1_um, d2_um):
    """kWh par tonne courte, éq. 12.6."""
    positive(work_index=work_index)
    _sizes(d1_um, d2_um)
    return 10.0 * work_index * (1 / math.sqrt(d2_um) - 1 / math.sqrt(d1_um))


def _shape(law, d1, d2):
    _sizes(d1, d2)
    if law == 'kick':
        return math.log(d1 / d2)
    if law == 'rittinger':
        return 1 / d2 - 1 / d1
    raise SolidsHandlingError("loi %r : 'kick' ou 'rittinger' attendue" % (law,))


def constant_from_test(law, energy, d1, d2):
    """Constante K tirée d'un essai (unité de ``energy``, fois celle de d pour Rittinger)."""
    positive(energy=energy)
    return energy / _shape(law, d1, d2)


def energy_from_constant(law, K, d1, d2):
    positive(K=K)
    return K * _shape(law, d1, d2)


class Object:
    INTERFACE = {
        'titre': 'Broyeur (énergie de fragmentation)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot', 'l': 'Débit de solide', 'u': 'kg/s', 'defaut': None},
            {'k': 'd1_um', 'l': 'Maille à 80 % passant, alimentation', 'u': 'µm', 'defaut': None},
            {'k': 'd2_um', 'l': 'Maille à 80 % passant, produit', 'u': 'µm', 'defaut': None},
            {'k': 'work_index', 'l': 'Indice de travail de Bond', 'u': 'kWh/tonne courte', 'defaut': None},
            {'k': 'E_test', 'l': "Énergie de l'essai (Kick, Rittinger)", 'u': 'kWh/t', 'defaut': None},
            {'k': 'd1_test_um', 'l': "Alimentation de l'essai", 'u': 'µm', 'defaut': None},
            {'k': 'd2_test_um', 'l': "Produit de l'essai", 'u': 'µm', 'defaut': None}],
        'choix': [{'k': 'law', 'l': 'Loi', 'options': ['bond', 'kick', 'rittinger'], 'defaut': 'bond'}],
        'resultats': [
            {'k': 'E_kWh_t', 'l': 'Énergie par tonne métrique', 'u': 'kWh/t'},
            {'k': 'W_dot', 'l': 'Puissance', 'u': 'W'},
            {'k': 'ratio', 'l': 'Rapport de réduction', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.law = 'bond'
        self.m_dot = self.d1_um = self.d2_um = self.work_index = None
        self.E_test = self.d1_test_um = self.d2_test_um = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(m_dot=self.m_dot)
        if self.law not in LAWS:
            raise SolidsHandlingError('loi %r inconnue : %s' % (self.law, ', '.join(LAWS)))
        if self.law == 'bond':
            self.E_kWh_t = bond_energy(self.work_index, self.d1_um, self.d2_um) * 1000.0 / SHORT_TON
        else:
            K = constant_from_test(self.law, self.E_test, self.d1_test_um, self.d2_test_um)
            self.E_kWh_t = energy_from_constant(self.law, K, self.d1_um, self.d2_um)
        self.ratio = self.d1_um / self.d2_um
        self.W_dot = self.E_kWh_t * 3600.0 * self.m_dot        # 1 kWh/t = 3600 J/kg
        self.df = build_df(self, {'Loi': self.law, 'Énergie (kWh/t)': self.E_kWh_t,
                                  'Puissance (kW)': self.W_dot / 1000, 'Rapport de réduction': self.ratio})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('couper_2010', section='12.3', table='12.4', page='365', note='éq. 12.6, Example 12.1'),
            cite('coulson_richardson_vol2_2002', chapter=2, page='100 à 102', note='éq. 2.3 à 2.6, Example 2.1'),
            cite('towler_sinnott_2022', section='18.9', page='811', note='Example 18.5, erreur d\'unité relevée')]
