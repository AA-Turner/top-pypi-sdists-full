# -*- coding: utf-8 -*-
"""Turbine a vapeur a charge partielle, modele « hardware » de la droite de Willans.

    Inlet (vapeur HP) --> |TURBINE| --> Outlet (vapeur a P_out)   + puissance W

Modele des reseaux d'utilites : la puissance d'une turbine reelle n'est pas
proportionnelle au debit ; la droite de Willans la represente par
W = n m - W_int, avec un ordonnee proportionnelle a la puissance maximale.

SOURCE : P. S. Varbanov, S. Doyle, R. Smith, *Modelling and Optimization of
Utility Systems*, Chem. Eng. Res. Des. 82 (A5) (2004) 561-578
(`varbanov_2004`), p. 563-566 :

    W_is,max = Dh_is m_max = A + B W_max                       (11), (12)
    W_max    = (Dh_is m_max - A) / B
    W_int    = L W_max                                           (10)
    n        = (L + 1) / B (Dh_is - A / m_max)                   (19)
    W        = n m - W_int                                       (1)

Dh_is : detente isentropique de l'etat d'entree a P_out (CoolProp, via
``ThermoPropsSI`` comme ``Turbine``). Coefficients A, B, L : DONNEES de la
turbine (regression constructeur ou exploitation, recommandee par l'article)
ou, pour un avant-projet, Table 5 p. 566 via :func:`coefficients_table5`.

Vapeur d'echappement (p. 565) : l'energie prelevee a la vapeur vaut
W / eta_machine ; h_out = h_in - W / (m eta_machine). ``eta_machine`` est une
DONNEE (Table 3 de l'article : 0,994 a 0,995 pour 30 a 500 MW), sans defaut.

REFUS (``SteamTurbineError``) : debit au-dela de m_max (la droite n'est
calibree que jusqu'a pleine charge), debit sous le minimum technique
(W <= 0), coefficients absents, P_out >= P_in.

VALIDATION (test/ThermodynamicCycles/Turbine/test_turbine_willans_varbanov.py, 2026-12-01)
-----------------------------------------------------------------------------------------
Varbanov, Doyle & Smith 2004, etude de cas (Table 9 p. 574 ; Fig. 24 et 25
p. 574-575), HP 42 bara / 400 C -> MP 9,6 bara :
* T3 (L 0,429 ; B 1,43 ; 63,6 t/h max) : 20,0 t/h -> 0,0925 MW (publie
  0,092) ; 63,6 t/h -> 4,5427 MW (publie 4,545) ;
* T4 (L 0,289 ; B 1,47 ; 67,4 t/h max) : 20,9 t/h -> 0,5184 MW (publie
  0,520) ; 67,4 t/h -> 4,6831 MW (publie 4,686) ;
* ecart <= 0,6 % a charge partielle, <= 0,07 % a pleine charge (Dh_is
  CoolProp IAPWS-95 contre les tables de vapeur des auteurs) ;
* coefficients de la Table 5 p. 566 reproduits.
"""
from __future__ import annotations

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.References import cite

CITATION = cite('varbanov_2004', page='563-566', note='eq. 1, 10-12, 19')

#: Table 5 p. 566 (avant-projet). A, a_total en MW ; a1, b_total en MW/C ;
#: a3, b_L en 1/C. Validite : Table 4 (contre-pression 1,165-34,707 MW ;
#: condensation 8,232-59,298 MW).
TABLE_5 = {
    'backpressure_small': dict(a0=0.0250, a1=0.00463, a2=1.39, a3=-0.000940,
                               aL=0.248, bL=-0.00126),     # W_max < 8 MW
    'backpressure_large': dict(a0=0.0900, a1=0.0130, a2=1.22, a3=-0.000570,
                               aL=0.190, bL=-0.000790),    # W_max > 8 MW
    'condensing': dict(a0=-2.080e-08, a1=0.000297, a2=1.602, a3=-0.00160,
                       aL=-0.0100, bL=0.000326),
}


class SteamTurbineError(ValueError):
    """Specification de turbine incoherente ou hors du domaine du modele."""


def coefficients_table5(kind, dT_sat):
    """(A [MW], B [-], L [-]) d'avant-projet, Table 5 p. 566 ; eq. 13, 14, 24.

    ``kind`` : 'backpressure_small' (W_max < 8 MW), 'backpressure_large'
    (W_max > 8 MW) ou 'condensing' ; ``dT_sat`` : ecart des temperatures de
    saturation entree / sortie (C)."""
    if kind not in TABLE_5:
        raise SteamTurbineError("type %r ; attendu %s" % (kind, ', '.join(TABLE_5)))
    c = TABLE_5[kind]
    return (c['a0'] + c['a1'] * dT_sat, c['a2'] + c['a3'] * dT_sat,
            c['aL'] + c['bL'] * dT_sat)


class Object:
    INTERFACE = {'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 12, 't_c': 400, 'p_bar': 40}], 
        'titre': 'Turbine à vapeur (droite de Willans)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'P_out', 'l': "Pression d'échappement", 'u': 'Pa', 'defaut': 960000.0},
            {'k': 'm_max', 'l': 'Débit maximal', 'u': 'kg/s', 'defaut': 17.667},
            {'k': 'A_MW', 'l': 'Coefficient A de Willans', 'u': 'MW', 'defaut': 0.0},
            {'k': 'B', 'l': 'Coefficient B de Willans', 'u': '-', 'defaut': 1.43},
            {'k': 'L', 'l': 'Coefficient L (pertes internes)', 'u': '-', 'defaut': 0.429},
            {'k': 'eta_machine', 'l': 'Rendement de la machine', 'u': '-', 'defaut': 0.994},
        ],
        'resultats': [
            {'k': 'W', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'W_max', 'l': 'Puissance maximale', 'u': 'W'},
            {'k': 'dh_is', 'l': 'Chute isentropique', 'u': 'J/kg'},
            {'k': 'load', 'l': 'Taux de charge', 'u': '-'},
            {'k': 'n', 'l': 'Pente de la droite de Willans', 'u': 'J/kg'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        # donnees de la turbine (sans defaut)
        self.P_out = None          # Pa
        self.m_max = None          # kg/s
        self.A_MW = 0.0            # article : A = 0 pour une turbine existante (p. 565)
        self.B = None
        self.L = None
        self.eta_machine = None
        # resultats
        self.dh_is = None          # J/kg
        self.W_max = self.W_int = self.n = None   # W, W, J/kg
        self.W = None              # W (puissance a l'arbre)
        self.load = None           # m / m_max
        self.df = None

    def calculate(self):
        for nom in ('P_out', 'm_max', 'B', 'L', 'eta_machine'):
            if getattr(self, nom) is None:
                raise SteamTurbineError("turbine de Willans : %s a specifier" % nom)
        fluid, P_in, h_in, m = self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.Inlet.F
        if None in (P_in, h_in, m):
            raise SteamTurbineError("turbine de Willans : etat et debit d'entree requis")
        if self.P_out >= P_in:
            raise SteamTurbineError("P_out doit etre inferieure a la pression d'entree")
        if m > self.m_max * (1.0 + 1e-9):
            raise SteamTurbineError(
                "debit %.4g kg/s > m_max %.4g : la droite de Willans n'est calibree "
                "que jusqu'a pleine charge" % (m, self.m_max))
        s_in = ThermoPropsSI('S', 'P', P_in, 'H', h_in, fluid)
        h_is = ThermoPropsSI('H', 'P', self.P_out, 'S', s_in, fluid)
        self.dh_is = h_in - h_is
        A = self.A_MW * 1e6
        self.W_max = (self.dh_is * self.m_max - A) / self.B
        self.W_int = self.L * self.W_max
        self.n = (self.L + 1.0) / self.B * (self.dh_is - A / self.m_max)
        W = self.n * m - self.W_int
        if W <= 0.0:
            raise SteamTurbineError(
                "debit %.4g kg/s sous le minimum technique (W = %.4g W <= 0)" % (m, W))
        self.W = W
        self.load = m / self.m_max

        h_out = h_in - W / (m * self.eta_machine)
        self.Outlet.fluid = fluid
        self.Outlet.F = m
        self.Outlet.P = self.P_out
        self.Outlet.h = h_out
        return self
