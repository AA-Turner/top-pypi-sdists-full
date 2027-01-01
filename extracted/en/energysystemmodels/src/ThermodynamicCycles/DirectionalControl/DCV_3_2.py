"""DCV_3_2 -- vanne directionnelle 3 voies / 2 positions
(Modelica DirectionalControl.DCV_3_2).

3 ports : A, P, T - 2 positions logiques (booleen u) :
  - u = False (repos) : P -> A (T isole)
  - u = True  (active) : T -> A (P isole)

Modelisation : on transmet integralement le fluide d'un cote a l'autre selon u.
Le port A peut etre entree (recoit) ou sortie (envoie) selon le scenario, mais
par defaut on suppose que A est cote utilisation (port commun) et P, T sont
les ports d'alimentation alternatives.

Convention Python :
    Inlet_P, Inlet_T : entrees (deux sources alternatives)
    Outlet_A         : sortie commune
    u (bool)         : True -> source = T, False -> source = P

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
L'exemple de Guillon est un 4 voies : pour ce 3 voies, la loi est la meme
(une arete), validation PARTIELLE.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
import pandas as pd

from ThermodynamicCycles.DirectionalControl import orifice


class Object:
    INTERFACE = {
        'titre': 'Distributeur hydraulique 3 voies / 2 positions',
        'entrees': ['Inlet_P', 'Inlet_T'], 'sorties': ['Outlet_A'],
        'parametres': [
            {'k': 'Q_nominal', 'l': 'Débit nominal sous dp_nominal (option catalogue)', 'u': 'm3/s', 'defaut': None},
            {'k': 'dp_nominal', 'l': 'Perte de charge nominale', 'u': 'Pa', 'defaut': None},
            {'k': 'p_retour', 'l': 'Pression du retour', 'u': 'Pa', 'defaut': None},
            {'k': 'F_charge', 'l': 'Force antagoniste du vérin', 'u': 'N', 'defaut': 0.0},
            {'k': 'S_verin', 'l': 'Section utile du vérin', 'u': 'm2', 'defaut': None},
        ],
        'choix': [
            {'k': 'u', 'l': 'Position du tiroir (False : P vers A, True : T vers A)', 'options': [False, True], 'defaut': False},
        ],
        'resultats': [
            {'k': 'dp_disponible', 'l': 'Pression différentielle disponible', 'u': 'Pa'},
            {'k': 'Q_disponible', 'l': 'Débit disponible', 'u': 'm3/s'},
            {'k': 'v_verin', 'l': 'Vitesse du vérin', 'u': 'm/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet_P = FluidPort()
        self.Inlet_T = FluidPort()
        self.Outlet_A = FluidPort()

        self.u = False                # False : P -> A,  True : T -> A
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
        if self.u:
            src = self.Inlet_T
            label = "T->A"
        else:
            src = self.Inlet_P
            label = "P->A"

        self.Outlet_A.fluid = src.fluid
        self.Outlet_A.P = src.P
        self.Outlet_A.h = src.h
        self.Outlet_A.F = src.F if src.F is not None else 0.0

        # Le port non actif n'a pas de debit
        # (on ne touche pas a Inlet_X.F : c'est une lecture seule depuis l'amont)

        orifice.appliquer(self)

        self.df = pd.DataFrame(
            {'DCV_3_2': [self.Timestamp, label, bool(self.u),
                         self.Outlet_A.F if self.Outlet_A.F is not None else 0.0,
                         (self.Outlet_A.P / 1e5) if self.Outlet_A.P else None]},
            index=['Timestamp', 'route', 'u', 'F_kgs', 'P_bar'])
