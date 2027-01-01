"""DCV_4_3_B -- vanne directionnelle 4 voies / 3 positions, centre type B
(Modelica DirectionalControl.DCV_4_3_B).

4 ports : A, B, P, T - 3 positions (entier u dans {-1, 0, 1}) :
  - u = -1 : P->B et A->T  (mouvement inverse)
  - u =  0 : tous les ports bloques (centre ferme, type B)
  - u = +1 : P->A et B->T  (mouvement direct)

Convention Python :
    Inlet_P, Outlet_T : cote alimentation
    port_A, port_B    : cote actionneur
    u (int)           : -1 / 0 / +1

VALIDATION (test/ThermodynamicCycles/test_distributeurs_guillon_1991.py, 07/12/2026)
-----------------------------------------------------------------------------------
Aiguillage logique : F, P et h sont RECOPIES d'un port a l'autre (aucune
perte de charge, aucun debit calcule) -- comportement par defaut inchange.
**Option de catalogue** (``Q_nominal`` m3/s sous ``dp_nominal`` Pa, avec
``p_retour``, ``F_charge`` N et ``S_verin`` m2) : loi d'orifice
Q = Qn sqrt(dp/dpn), dp = p_alim - p_retour - F/S (``orifice.py``), d'apres
Guillon, TI B 6 071 (1991) (`guillon_1991_b6071`), § 1.1.1 p. 3 et exemple
§ 3.4 p. 20, relu sur l'image : servovalve de 300 cm3/s a 200 bar sans
charge, 150 / 10 bar, verin 10 cm2 contre 900 daN -> dp 50 bar, 150 cm3/s,
15 cm/s, retrouves exactement (le calcul est celui du texte).
Scene PyqtSimulator « Distributeur servovalve (Guillon 1991 TI B 6071) »
(famille « 4 - Composants et utilites »), noeud existant OP_NODE_DCV_4_3_B.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
import pandas as pd

from ThermodynamicCycles.DirectionalControl import orifice


class Object:
    INTERFACE = {'titre': 'Distributeur hydraulique 4/3 centre fermé', 'entrees': ['Inlet_P'], 'sorties': ['Outlet_T'], 'parametres': [{'k': 'u', 'l': 'Commande (-1 / 0 / +1)', 'u': '-', 'defaut': 0}, {'k': 'Q_nominal', 'l': 'Débit nominal sous dp_nominal', 'u': 'm³/s', 'defaut': 0.0003}, {'k': 'dp_nominal', 'l': 'Perte de charge nominale', 'u': 'Pa', 'defaut': 20000000.0}, {'k': 'p_retour', 'l': 'Pression de retour', 'u': 'Pa', 'defaut': 100000.0}, {'k': 'F_charge', 'l': 'Force antagoniste du vérin', 'u': 'N', 'defaut': 0.0}, {'k': 'S_verin', 'l': 'Section utile du vérin', 'u': 'm²', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'dp_disponible', 'l': 'Pression disponible au vérin', 'u': 'Pa'}, {'k': 'Q_disponible', 'l': 'Débit disponible', 'u': 'm³/s'}, {'k': 'v_verin', 'l': 'Vitesse du vérin', 'u': 'm/s'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet_P = FluidPort()
        self.Outlet_T = FluidPort()
        self.port_A = FluidPort()
        self.port_B = FluidPort()

        self.u = 0                     # -1 / 0 / +1
        self.df = []
        # Option de catalogue (loi d'orifice, Guillon 1991) : None = inactive.
        self.Q_nominal = None          # m3/s sous dp_nominal
        self.dp_nominal = None         # Pa
        self.p_retour = None           # Pa, meme reference que Inlet_P.P (requis par l'option)
        self.F_charge = 0.0            # N, force antagoniste du verin
        self.S_verin = None            # m2, section utile du verin
        self.dp_disponible = None
        self.Q_disponible = None
        self.v_verin = None

    def calculate(self):
        if self.u == 0:
            # Tous les debits bloques
            self.port_A.F = 0.0
            self.port_B.F = 0.0
            self.Outlet_T.F = 0.0
            label = "centre bloque"
        elif self.u > 0:
            # P -> A, B -> T
            self.port_A.fluid = self.Inlet_P.fluid
            self.port_A.P = self.Inlet_P.P
            self.port_A.h = self.Inlet_P.h
            self.port_A.F = self.Inlet_P.F if self.Inlet_P.F is not None else 0.0

            self.Outlet_T.fluid = self.port_B.fluid
            self.Outlet_T.P = self.port_B.P
            self.Outlet_T.h = self.port_B.h
            self.Outlet_T.F = self.port_B.F if self.port_B.F is not None else 0.0
            label = "P->A, B->T"
        else:  # u < 0
            # P -> B, A -> T
            self.port_B.fluid = self.Inlet_P.fluid
            self.port_B.P = self.Inlet_P.P
            self.port_B.h = self.Inlet_P.h
            self.port_B.F = self.Inlet_P.F if self.Inlet_P.F is not None else 0.0

            self.Outlet_T.fluid = self.port_A.fluid
            self.Outlet_T.P = self.port_A.P
            self.Outlet_T.h = self.port_A.h
            self.Outlet_T.F = self.port_A.F if self.port_A.F is not None else 0.0
            label = "P->B, A->T"

        orifice.appliquer(self)

        self.df = pd.DataFrame(
            {'DCV_4_3_B': [self.Timestamp, label, int(self.u),
                           (self.Inlet_P.F if self.Inlet_P.F is not None else 0.0)]},
            index=['Timestamp', 'route', 'u', 'F_supply_kgs'])
