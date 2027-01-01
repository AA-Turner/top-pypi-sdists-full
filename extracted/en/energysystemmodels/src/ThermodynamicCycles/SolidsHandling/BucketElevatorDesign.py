# -*- coding: utf-8 -*-
"""Courroie d'un élévateur à godets : tensions et effort de service (DESIGN).

    F(n) = P/v, P la plus faible de P1 et 0,9 Pm ;  F(d) = 1,5 x 0,9 Pm/v (démarrage)
    t0 = 6 N/mm x largeur ;  brin de retour = 9,8 H (masse des godets au mètre + masse de bande)
    te = max(k F(d) ; t0 + retour) ;  Tmax = max(te + F(n) ; (te + F(d))/1,5) ;  Ts = Tmax/largeur utile

k : coefficient de tension du tableau 2 (tambour, revêtement, état, tendeur à vis ou contrepoids).

SOURCE (``references()``) : Saudemont 2002, Techniques de l'Ingénieur AG 7 511, tableau 2, p. 15.

VALIDATION (test/Reference/test_vb113_solids.py), note de calcul du tableau 2, calculé / publié
    (remplissage donnant 125 t/h) : F(n) 9577 / 9548 N (le livre arrondit P1 à 14,8 kW) ; F(d) 16 113 /
    16 112 ; retour 9496 / 9496 ; k F(d) 18 369 / 18 367 ; Ts 48,9 / 48,8 N/mm.
    COQUILLES DE LA SOURCE : te « 78 367 », Tmax « 87 915 » et « 62 986 » sont imprimés avec 60 000 et
    40 000 N de trop. 18 367 + 9548 = 27 915 N, et 27 915/572 redonne bien les 48,8 N/mm publiés.

LIMITES : contrepoids donné en masse (relation 2 du tableau) non repris ; le choix de la courroie
se fait au catalogue, sur Ts.
"""
from ThermodynamicCycles.SolidsHandling import BucketElevator
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError, clear_results, not_negative, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

DRUMS = ('nu_lisse', 'nu_non_lisse', 'garni_lisse', 'garni_rainure')
#: Tableau 2 : état -> (vis, contrepoids) pour chaque tambour de DRUMS ; None = case barrée
TENSION = {
    'sec_propre': ((0.6, 0.5), (0.6, 0.5), (0.5, 0.4), (0.5, 0.4)),
    'sec_poussiereux': ((0.95, 0.84), (0.95, 0.84), (0.75, 0.64), (0.6, 0.5)),
    'humide_propre': ((1.8, 1.66), (1.25, 1.14), (1.25, 1.14), (0.75, 0.64)),
    'humide_sale': ((None, None), (2.8, 2.7), (2.8, 2.7), (1.25, 1.14)),
}


def tension_factor(state, drum, takeup):
    try:
        k = TENSION[state][DRUMS.index(drum)][('vis', 'contrepoids').index(takeup)]
    except (KeyError, ValueError):
        raise SolidsHandlingError('état, tambour ou tendeur inconnu : %r' % ((state, drum, takeup),)) from None
    if k is None:
        raise SolidsHandlingError('tambour nu lisse en milieu humide et sale : exclu par la source')
    return k


class Object(BucketElevator.Object):
    INTERFACE = {
        'titre': "Dimensionnement de la courroie d'un élévateur à godets", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'bucket_load', 'l': 'Charge par godet plein', 'u': 'kg', 'defaut': None},
            {'k': 'buckets_per_m', 'l': 'Nombre de godets au mètre', 'u': '1/m', 'defaut': None},
            {'k': 'speed', 'l': 'Vitesse de la courroie', 'u': 'm/s', 'defaut': None},
            {'k': 'H', 'l': 'Entraxe des tambours', 'u': 'm', 'defaut': None},
            {'k': 'fill', 'l': 'Remplissage des godets', 'u': '', 'defaut': 0.75},
            {'k': 'W_installed', 'l': 'Puissance installée', 'u': 'W', 'defaut': None},
            {'k': 'bucket_mass', 'l': "Masse d'un godet vide", 'u': 'kg', 'defaut': None},
            {'k': 'belt_mass_per_m', 'l': 'Masse linéique de la courroie', 'u': 'kg/m', 'defaut': None},
            {'k': 'belt_width_mm', 'l': 'Largeur de la courroie', 'u': 'mm', 'defaut': None},
            {'k': 'bolt_diameter_mm', 'l': 'Diamètre des boulons de godet', 'u': 'mm', 'defaut': 0.0},
            {'k': 'bolts_per_row', 'l': 'Boulons par ligne', 'u': '', 'defaut': 0}],
        'choix': [
            {'k': 'loading', 'l': 'Chargement', 'options': ['espaces_piochage', 'jointifs_goulotte'],
             'defaut': 'espaces_piochage'},
            {'k': 'material', 'l': 'Matière', 'options': ['blocs_ou_non_coulant', 'fines_coulantes'],
             'defaut': 'blocs_ou_non_coulant'},
            {'k': 'state', 'l': 'État des surfaces', 'options': [
                'sec_propre', 'sec_poussiereux', 'humide_propre', 'humide_sale'], 'defaut': 'sec_poussiereux'},
            {'k': 'drum', 'l': 'Tambour', 'options': ['nu_lisse', 'nu_non_lisse', 'garni_lisse', 'garni_rainure'],
             'defaut': 'garni_rainure'},
            {'k': 'takeup', 'l': 'Tendeur', 'options': ['vis', 'contrepoids'], 'defaut': 'contrepoids'}],
        'resultats': [
            {'k': 'W_dot', 'l': 'Puissance absorbée', 'u': 'W'},
            {'k': 'F_normal', 'l': 'Effort tangentiel en marche', 'u': 'N'},
            {'k': 'F_start', 'l': 'Effort tangentiel au démarrage', 'u': 'N'},
            {'k': 't_e', 'l': 'Tension du brin mou', 'u': 'N'},
            {'k': 'T_max', 'l': 'Tension maximale', 'u': 'N'},
            {'k': 'T_service', 'l': 'Tension de service', 'u': 'N/mm'}]}

    def __init__(self):
        super().__init__()
        self.W_installed = self.bucket_mass = self.belt_mass_per_m = self.belt_width_mm = None
        self.bolt_diameter_mm, self.bolts_per_row = 0.0, 0
        self.state, self.drum, self.takeup = 'sec_poussiereux', 'garni_rainure', 'contrepoids'

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self._run()
        positive(W_installed=self.W_installed, bucket_mass=self.bucket_mass, belt_mass_per_m=self.belt_mass_per_m,
                 belt_width_mm=self.belt_width_mm)
        not_negative(bolt_diameter_mm=self.bolt_diameter_mm, bolts_per_row=self.bolts_per_row)
        if self.W_installed < self.W_dot:
            raise SolidsHandlingError('puissance installée %.1f kW inférieure aux %.1f kW absorbés'
                                      % (self.W_installed / 1000, self.W_dot / 1000))
        useful = self.belt_width_mm - self.bolt_diameter_mm * self.bolts_per_row
        positive(largeur_utile=useful)
        self.k = tension_factor(self.state, self.drum, self.takeup)
        W2 = 0.9 * self.W_installed
        self.F_normal = min(self.W_dot, W2) / self.speed
        self.F_start = 1.5 * W2 / self.speed
        self.t_0 = 6.0 * self.belt_width_mm
        self.return_weight = 9.8 * self.H * (self.bucket_mass * self.buckets_per_m + self.belt_mass_per_m)
        self.t_e = max(self.k * self.F_start, self.t_0 + self.return_weight)
        self.T_max = max(self.t_e + self.F_normal, (self.t_e + self.F_start) / 1.5)
        self.T_service = self.T_max / useful
        self.df = build_df(self, {
            'Débit réel (t/h)': 3.6 * self.m_dot, 'Puissance absorbée (kW)': self.W_dot / 1000,
            'Effort en marche (N)': self.F_normal, 'Effort au démarrage (N)': self.F_start,
            'Tension du brin mou (N)': self.t_e, 'Tension maximale (N)': self.T_max,
            'Tension de service (N/mm)': self.T_service})


references = BucketElevator.references
