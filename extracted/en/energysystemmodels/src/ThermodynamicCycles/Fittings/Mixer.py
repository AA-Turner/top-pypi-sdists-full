"""Mixer -- melangeur 2 entrees / 1 sortie (Modelica Fittings.Mixer).

Enveloppe de ``ThermodynamicCycles.Mixer.Mixer`` (le seul bilan de melange de la
librairie), appele avec ``pressure_rule = 'inlet_a'`` : ports nommes a la mode
Modelica, melange sans debit accepte, temperatures des entrees dans `df`.

Equations :
    port_a.p = port_b.p = port_c.p                              (no dP)
    port_a.m_flow + port_b.m_flow + port_c.m_flow = 0           (mass balance)
    -> F_c = F_a + F_b
    h_c = (F_a*h_a + F_b*h_b) / F_c                             (energy balance)

Pression de sortie : celle d'Inlet_a (hypothese Modelica : trois ports a la
meme pression, aucune perte). ECART DECLARE : si les entrees different, la
sortie ne prend PAS la plus faible -- ``ThermodynamicCycles.Mixer.Mixer``
(N entrees, bilan par constituant) le fait par defaut ; le noeud IHM garde la
pression de l'entree a pour ne pas changer les scenes enregistrees.

Convention Python :
    Inlet_a, Inlet_b -> port_a, port_b (deux entrees)
    Outlet           -> port_c (sortie)

VALIDATION (test/ThermodynamicCycles/test_fittings_mixer_moran_2003.py, 07/12/2026)
---------------------------------------------------------------------------------
Moran, Shapiro, Munson & DeWitt, *Introduction to Thermal Systems
Engineering* (2003) (`moran_2003`), Example 8.4 p. 204-206, rechauffeur
OUVERT d'un Rankine regeneratif, relu sur la page : soutirage y = 0,1966 a
h2 = 2832,8 kJ/kg et eau d'alimentation 1 - y a h5 = 174,6 kJ/kg, 0,7 MPa,
liquide sature en sortie h6 = 697,22 kJ/kg (y = (h6 - h5)/(h2 - h5)).
Mesure : h sortie 697,20 kJ/kg (-2,6e-5, arrondi de y a 4 chiffres) ;
debit 1,0000 kg/s. Ecart de pression des entrees : voir plus haut (declare).
Scene PyqtSimulator « Rechauffeur ouvert (Moran 2003 ex. 8.4) »
(famille « 1 - Cycles thermodynamiques »), noeud Melangeur existant.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Mixer import Mixer as MixerN
import pandas as pd


class Object:
    INTERFACE = {
        'titre': 'Mélangeur 2 entrées / 1 sortie',
        'entrees': ['Inlet_a', 'Inlet_b'], 'sorties': ['Outlet'],
        'parametres': [],
        'resultats': [
            {'k': 'T_degC', 'l': 'Température de sortie', 'u': '°C'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet_a = FluidPort()
        self.Inlet_b = FluidPort()
        self.Outlet = FluidPort()
        self._mixer = MixerN.Object()
        self._mixer.pressure_rule = 'inlet_a'

        # Sorties
        self.T_degC = None
        self.df = []

    def calculate(self):
        F_a = self.Inlet_a.F if self.Inlet_a.F is not None else 0.0
        F_b = self.Inlet_b.F if self.Inlet_b.F is not None else 0.0
        F_c = F_a + F_b

        if F_c <= 0:
            # Melange degenere : pas de flux
            self.Outlet.fluid = self.Inlet_a.fluid or self.Inlet_b.fluid
            self.Outlet.P = self.Inlet_a.P or self.Inlet_b.P
            self.Outlet.h = self.Inlet_a.h or self.Inlet_b.h
            self.Outlet.F = 0.0
        else:
            # Invariant n. 2 (02/12/2026) : un courant qui DEBITE sans enthalpie
            # etait melange avec h = 0 J/kg, en silence (eau a 60 degC + eau
            # sans h -> 29,9 degC publies). Refus nomme ; un port a debit nul
            # ou absent (entree non reliee) reste ignore comme avant.
            for nom, port, F in (('Inlet_a', self.Inlet_a, F_a), ('Inlet_b', self.Inlet_b, F_b)):
                if F and port.h is None:
                    raise ValueError("Mixer : %s debite %.6g kg/s sans enthalpie "
                                     "(h = None) -- melange non calculable" % (nom, F))
            self._mixer.Inlets = [self.Inlet_a, self.Inlet_b]
            fluid, _, P_c, h_c = self._mixer.balance()
            # Ordre d'ecriture conserve : les ecritures de P puis de F
            # declenchent les callbacks du port relie en aval.
            self.Outlet.fluid = fluid
            self.Outlet.P = P_c
            self.Outlet.h = h_c
            self.Outlet.F = F_c

        # T pour reporting
        if self.Outlet.h is not None and self.Outlet.P is not None and F_c > 0:
            self.T_degC = ThermoPropsSI('T', 'P', self.Outlet.P, 'H', self.Outlet.h,
                                        self.Outlet.fluid) - 273.15
        else:
            self.T_degC = None

        Ta = (ThermoPropsSI('T', 'P', self.Inlet_a.P, 'H', self.Inlet_a.h,
                    self.Inlet_a.fluid) - 273.15
              if self.Inlet_a.h is not None else None)
        Tb = (ThermoPropsSI('T', 'P', self.Inlet_b.P, 'H', self.Inlet_b.h,
                    self.Inlet_b.fluid) - 273.15
              if self.Inlet_b.h is not None else None)

        self.df = pd.DataFrame(
            {'Mixer': [self.Timestamp, self.Outlet.fluid, F_a, F_b, F_c,
                       Ta, Tb, self.T_degC]},
            index=['Timestamp', 'fluid', 'F_a_kgs', 'F_b_kgs', 'F_c_kgs',
                   'Ta_degC', 'Tb_degC', 'Tc_degC'])
