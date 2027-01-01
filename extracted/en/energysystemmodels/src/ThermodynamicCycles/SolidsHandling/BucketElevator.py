# -*- coding: utf-8 -*-
"""Élévateur à godets sur courroie : débit et puissance absorbée (COMPORTEMENT).

    Dt = 3,6 x charge par godet x godets au mètre x vitesse     (t/h, godets pleins)
    P1 = 2,73/1000 x D x (H + H0)                               (kW ; D débit réel, t/h)

H0 (m) représente le chargement et les frottements ; il dépend des godets et de la matière.
Le débit réel est le débit théorique multiplié par le remplissage (75 % conseillé).

SOURCE (``references()``) : Saudemont 2002, Techniques de l'Ingénieur AG 7 511, § 4.2 et tableau 2, p. 14 et 15.

VALIDATION (test/Reference/test_vb113_solids.py), note de calcul du tableau 2, calculé / publié :
    167,4 / 167 t/h ; 125,6 / 125 t/h ; 14,9 / 14,8 kW (14,84 avec 125 t/h). Le texte p. 14 annonce
    « 12,5 t/h » : coquille pour 125, seule valeur compatible avec le tableau.

LIMITES : rendement de la transmission en sus ; élévateur à chaîne non traité.
"""
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError, clear_results, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: H0 en mètres (tableau 2)
H0 = {('espaces_piochage', 'blocs_ou_non_coulant'): 15.0, ('espaces_piochage', 'fines_coulantes'): 10.0,
      ('jointifs_goulotte', 'blocs_ou_non_coulant'): 10.0, ('jointifs_goulotte', 'fines_coulantes'): 5.0}


class Object:
    INTERFACE = {
        'titre': 'Élévateur à godets', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'bucket_load', 'l': 'Charge par godet plein', 'u': 'kg', 'defaut': None},
            {'k': 'buckets_per_m', 'l': 'Nombre de godets au mètre', 'u': '1/m', 'defaut': None},
            {'k': 'speed', 'l': 'Vitesse de la courroie', 'u': 'm/s', 'defaut': None},
            {'k': 'H', 'l': 'Entraxe des tambours', 'u': 'm', 'defaut': None},
            {'k': 'fill', 'l': 'Remplissage des godets', 'u': '', 'defaut': 0.75}],
        'choix': [
            {'k': 'loading', 'l': 'Chargement', 'options': ['espaces_piochage', 'jointifs_goulotte'],
             'defaut': 'espaces_piochage'},
            {'k': 'material', 'l': 'Matière', 'options': ['blocs_ou_non_coulant', 'fines_coulantes'],
             'defaut': 'blocs_ou_non_coulant'}],
        'resultats': [
            {'k': 'm_dot_full', 'l': 'Débit, godets pleins', 'u': 'kg/s'},
            {'k': 'm_dot', 'l': 'Débit réel', 'u': 'kg/s'},
            {'k': 'W_dot', 'l': 'Puissance absorbée', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.bucket_load = self.buckets_per_m = self.speed = self.H = None
        self.fill = 0.75
        self.loading, self.material = 'espaces_piochage', 'blocs_ou_non_coulant'
        self.df = []

    def _run(self):
        positive(bucket_load=self.bucket_load, buckets_per_m=self.buckets_per_m, speed=self.speed, H=self.H,
                 fill=self.fill)
        if self.fill > 1:
            raise SolidsHandlingError('remplissage > 1')
        try:
            self.H0 = H0[(self.loading, self.material)]
        except KeyError:
            raise SolidsHandlingError('chargement ou matière inconnus : %r' % ((self.loading, self.material),)) from None
        self.m_dot_full = self.bucket_load * self.buckets_per_m * self.speed
        self.m_dot = self.fill * self.m_dot_full
        self.W_dot = 2.73 * 3.6 * self.m_dot * (self.H + self.H0)      # W ; 2,73/1000 kW par (t/h).m

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self._run()
        self.df = build_df(self, {'Débit godets pleins (t/h)': 3.6 * self.m_dot_full,
                                  'Débit réel (t/h)': 3.6 * self.m_dot, 'Puissance absorbée (kW)': self.W_dot / 1000})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('saudemont_2002', section='4.2', table='2', page='AG 7 511-14 et 15')]
