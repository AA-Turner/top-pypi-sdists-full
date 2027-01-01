# -*- coding: utf-8 -*-
"""Extrudeuse monovis : énergie spécifique et échauffement de la matière (COMPORTEMENT, bilan global).

    dT = EMS/cl + S h (TF - Tm)/(cl Qm) - dH/cl - (TF - T0) cs/cl       T sortie = TF + dT
    W = EMS Qm

EMS : énergie mécanique spécifique apportée par la vis. TF : température de fusion prise égale à
celle du fourreau, comme la source. dT est l'échauffement du polymère fondu au-dessus de TF. Le
terme de paroi se donne soit par S, h et la température moyenne Tm, soit directement (``Q_barrel``,
W, > 0 si le fourreau chauffe).

SOURCE (``references()``) : Vergnes et Puissant 2002, Techniques de l'Ingénieur AM 3 650, § 2.3.2, p. 11.

VALIDATION (test/Reference/test_vb113_solids.py)
    Exemple p. 11 (cl = cs = 2 kJ/(kg.K), TF = 150 °C, dH = 80 kJ/kg, 100 kg/h, EMS = 600 kJ/kg) :
        termes 300 / 300, 40 / 40, 130 / 130 K ; dT 21,0 / 21 K, T0 = 20 °C déduite du terme de 130 K.
    NON VALIDÉ : le terme de paroi. L'exemple publie -109 K et h = 300 W/(m2.K) sans donner ni S ni Tm ;
        il est donc IMPOSÉ dans le test (-6,06 kW).

LIMITES : vis adiabatique ; températures moyennes ; EMS est une donnée (mesurée ou de
constructeur), pas un résultat : ni débit de vis, ni pression de filière.
"""
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError, clear_results, not_negative, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class Object:
    INTERFACE = {
        'titre': 'Extrudeuse (bilan énergétique)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot', 'l': 'Débit de matière', 'u': 'kg/s', 'defaut': None},
            {'k': 'EMS', 'l': 'Énergie mécanique spécifique', 'u': 'J/kg', 'defaut': None},
            {'k': 'T0', 'l': "Température d'entrée", 'u': '°C', 'defaut': 20.0},
            {'k': 'T_barrel', 'l': 'Température du fourreau', 'u': '°C', 'defaut': None},
            {'k': 'cp_solid', 'l': 'Capacité thermique du solide', 'u': 'J/(kg.K)', 'defaut': None},
            {'k': 'cp_liquid', 'l': 'Capacité thermique du fondu', 'u': 'J/(kg.K)', 'defaut': None},
            {'k': 'dH_melt', 'l': 'Enthalpie de fusion', 'u': 'J/kg', 'defaut': None},
            {'k': 'Q_barrel', 'l': 'Chaleur reçue du fourreau (négatif = refroidi)', 'u': 'W', 'defaut': None},
            {'k': 'S', 'l': "Surface d'échange du fourreau", 'u': 'm2', 'defaut': None},
            {'k': 'h', 'l': "Coefficient d'échange matière/fourreau", 'u': 'W/(m2.K)', 'defaut': None},
            {'k': 'T_mean', 'l': 'Température moyenne de la matière', 'u': '°C', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'W_dot', 'l': 'Puissance mécanique dissipée', 'u': 'W'},
            {'k': 'Q_wall', 'l': 'Chaleur reçue du fourreau, retenue', 'u': 'W'},
            {'k': 'dT', 'l': 'Échauffement du fondu au-dessus du fourreau', 'u': 'K'},
            {'k': 'T_out', 'l': 'Température de sortie', 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None
        self.m_dot = self.EMS = self.T_barrel = None
        self.T0 = 20.0
        self.cp_solid = self.cp_liquid = self.dH_melt = None
        self.Q_barrel = self.S = self.h = self.T_mean = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(m_dot=self.m_dot, cp_solid=self.cp_solid, cp_liquid=self.cp_liquid)
        not_negative(EMS=self.EMS, dH_melt=self.dH_melt)
        if self.T_barrel is None or self.T0 is None or not self.T_barrel > self.T0:
            raise SolidsHandlingError('T_barrel > T0 exigé')
        wall = (self.S, self.h, self.T_mean)
        if self.Q_barrel is not None:
            if any(v is not None for v in wall):
                raise SolidsHandlingError('donner Q_barrel OU (S, h, T_mean), pas les deux')
            self.Q_wall = self.Q_barrel
        elif None in wall:
            raise SolidsHandlingError("échange au fourreau inconnu : donner Q_barrel (0 si adiabatique) ou S, h, T_mean")
        else:
            positive(S=self.S, h=self.h)
            self.Q_wall = self.S * self.h * (self.T_barrel - self.T_mean)
        cl = self.cp_liquid
        self.terms = {'mecanique': self.EMS / cl, 'paroi': self.Q_wall / (cl * self.m_dot),
                      'fusion': -self.dH_melt / cl,
                      'solide': -(self.T_barrel - self.T0) * self.cp_solid / cl}
        self.dT = sum(self.terms.values())
        self.T_out = self.T_barrel + self.dT
        self.W_dot = self.EMS * self.m_dot
        if self.dT < 0:
            raise SolidsHandlingError("bilan négatif (%.0f K par rapport au fourreau) : l'énergie apportée ne suffit pas "
                                      "à fondre et chauffer la matière" % self.dT)
        self.df = build_df(self, {'Puissance mécanique (kW)': self.W_dot / 1000,
                                  'Chaleur du fourreau (kW)': self.Q_wall / 1000,
                                  'Échauffement du fondu (K)': self.dT, 'Température de sortie (°C)': self.T_out})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('vergnes_puissant_2002', section='2.3.2', page='AM 3 650-11')]
