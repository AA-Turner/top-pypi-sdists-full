"""DCV_4_2 -- vanne directionnelle 4 voies / 2 positions
(Modelica DirectionalControl.DCV_4_2).

4 ports : A, B, P, T - 2 positions logiques (booleen u) :
  - u = False : P->A et B->T  (cylindre s'etend, fluide retour vers reservoir)
  - u = True  : P->B et A->T  (cylindre se retracte)

Modelisation : la vanne route deux paires de ports selon l'etat u.
Pas de melange ; chaque chemin est independant.

Convention Python :
    Inlet_P, Outlet_T : alimentation et retour (cote pompe)
    Outlet_A, Outlet_B : sorties cote actionneur
    Si u=False : Inlet_P -> Outlet_A,  Inlet_B -> Outlet_T (B est entree retour)
    Pour ne pas multiplier les ports, on a :
      Inlet_P, Outlet_A, Outlet_B, Outlet_T toutes orientees "sortie"
      mais le sens depend de u.

Pour simplifier l'API : 4 ports nommes selon l'orientation Modelica
    port_P (input), port_T (output, retour reservoir)
    port_A, port_B : "ports utilisateur" (entree ou sortie selon u)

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
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
import pandas as pd

from ThermodynamicCycles.DirectionalControl import orifice


class Object:
    INTERFACE = {
        'titre': 'Distributeur hydraulique 4/2',
        'entrees': ['Inlet_P'], 'sorties': ['Outlet_T'],
        'parametres': [
            {'k': 'u', 'l': 'Commande (False : P->A ; True : P->B)', 'u': '-', 'defaut': False},
            {'k': 'Q_nominal', 'l': 'Débit nominal (catalogue)', 'u': 'm3/s', 'defaut': 3e-4},
            {'k': 'dp_nominal', 'l': 'Perte de charge nominale', 'u': 'Pa', 'defaut': 2e7},
            {'k': 'p_retour', 'l': 'Pression de retour', 'u': 'Pa', 'defaut': 1e5},
            {'k': 'F_charge', 'l': 'Force antagoniste du vérin', 'u': 'N', 'defaut': 0.0},
            {'k': 'S_verin', 'l': 'Section utile du vérin', 'u': 'm2', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'dp_disponible', 'l': 'Perte de charge disponible', 'u': 'Pa'},
            {'k': 'Q_disponible', 'l': 'Débit disponible', 'u': 'm3/s'},
            {'k': 'v_verin', 'l': 'Vitesse du vérin', 'u': 'm/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        # Cote alimentation
        self.Inlet_P = FluidPort()       # Pression supply (en provenance pompe)
        self.Outlet_T = FluidPort()      # Retour vers reservoir

        # Cote actionneur (le sens depend de u)
        # Pour conformer au pattern, on les nomme tous Outlet_*
        # Quand u=False : A est sortie alimentee par P, B est "entree retour" vers T
        # Quand u=True  : B est sortie alimentee par P, A est "entree retour" vers T
        self.port_A = FluidPort()
        self.port_B = FluidPort()

        self.u = False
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
        if not self.u:
            # P -> A (alimentation), B -> T (retour)
            # port_A devient la sortie alimentee par Inlet_P
            self.port_A.fluid = self.Inlet_P.fluid
            self.port_A.P = self.Inlet_P.P
            self.port_A.h = self.Inlet_P.h
            self.port_A.F = self.Inlet_P.F if self.Inlet_P.F is not None else 0.0

            # Outlet_T est alimente par port_B (qui est entree dans ce mode)
            self.Outlet_T.fluid = self.port_B.fluid
            self.Outlet_T.P = self.port_B.P
            self.Outlet_T.h = self.port_B.h
            self.Outlet_T.F = self.port_B.F if self.port_B.F is not None else 0.0

            label = "P->A, B->T"
        else:
            # P -> B (alimentation), A -> T (retour)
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
            {'DCV_4_2': [self.Timestamp, label, bool(self.u),
                         (self.Inlet_P.F if self.Inlet_P.F is not None else 0.0)]},
            index=['Timestamp', 'route', 'u', 'F_supply_kgs'])
