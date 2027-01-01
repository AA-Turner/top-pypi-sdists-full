"""GasTurbine -- cycle de Brayton complet (Modelica GasTurbine.GasTurbine).

Compose de :
    Compresseur volumetrique  (port_a -> compresseur)
    Combustor                  (compresseur -> combustor)
    Turbine                    (combustor -> port_b)

Le compresseur et la turbine partagent la meme frequence de rotation (arbre
mecanique). Cette implementation expose la frequence rotor comme parametre
et calcule la puissance nette P_ext = P_turbine + P_compresseur (P_compresseur
est negatif car consomme).

Convention Python :
    Inlet  -> port_a (admission air ambiant)
    Outlet -> port_b (echappement gaz brules)

CORRECTIONS DU 28/09/2026
-------------------------
* Defaut `V_s_comp` : 1e-4 m3 donnait 0,0061 kg/s d'air pour 0,07 kg/s de
  combustible (11 fois plus de combustible que d'air) et `calculate()` levait
  une `ValueError` brute de CoolProp dans la chambre. Le defaut est porte a
  0,06 m3 (3,68 kg/s d'air a 50 Hz, 1 050 degC en chambre, cas publie dans le
  guide EnergySystemModels-fr) : c'est un parametre de dimensionnement de
  l'exemple, pas une donnee physique. Une chambre trop riche leve desormais
  `Combustor.CombustionRichnessError`.
* Turbine : `epsilon_s_tur` et `Outlet.P` etaient poses sur des attributs que
  `Turbine.Object` ne lit pas (`eta_is`, `HP_bar`, `LP_bar`) : la turbine
  tournait toujours avec SES defauts (IsenEff = 0,7 et LP = 1 bar), quel que
  soit le reglage, et un `except Exception` basculait en silence sur un calcul
  direct. Les parametres sont maintenant transmis (`IsenEff`, `LP`) et le repli
  silencieux est supprime. `Outlet.P` absent : 1e5 Pa, valeur effectivement
  appliquee jusqu'ici (les resultats par defaut sont inchanges).

VALIDATION (test/ThermodynamicCycles/test_gasturbine_moran_2003.py, 08/12/2026)
-----------------------------------------------------------------------------
Moran, Shapiro, Munson & DeWitt, *Introduction to Thermal Systems
Engineering* (2003) (`moran_2003`), Ex. 9.3 p. 238-240 (ideal) et Ex. 9.4
p. 242-243 (compresseur et turbine a 80 %) : Brayton air-standard, 100 kPa,
300 K, rapport 10, 1400 K en entree turbine, 5 m3/s aspires (5,807 kg/s).
Rejoue avec le COMPOSE (les briques l'etaient deja dans
test/Reference/test_moran_2003_cycles_assembles.py) : V_s = 0,1 m3 a 50 Hz,
apport de chaleur air-standard represente par un debit de combustible
negligeable (1e-9 kg/s) et un PCI qui donne m (h3 - h2).
Mesure ideal : rendement 0,45666 pour 0,457, bwr 0,3959 pour 0,396, W_net
2482,7 kW pour 2481 (+0,07 %), T2 574,45 K pour 574,1, T4 787,71 K pour
787,7. A 80 % : rendement 0,24930 pour 0,249, bwr 0,6186 pour 0,618, W_net
1254,0 kW pour 1254. Scene « Turbine a gaz air-standard (Moran 2003 ex. 9.3
et 9.4) » (famille « 1 - Cycles thermodynamiques »), noeud existant.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Compressor.VolumetricCompressor import Object as VolCompressor
from ThermodynamicCycles.GasTurbine.Combustor import Object as Combustor
import pandas as pd

# Pour la turbine, on reutilise existant Turbine.py
from ThermodynamicCycles.Turbine.Turbine import Object as Turbine


class Object:
    INTERFACE = {
        'titre': 'Turbine à gaz (cycle de Brayton)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'f_rotor', 'l': 'Fréquence de rotation', 'u': 'Hz', 'defaut': 50.0},
            {'k': 'P_combustor', 'l': 'Pression de la chambre de combustion', 'u': 'Pa', 'defaut': 800000.0},
            {'k': 'epsilon_s_comp', 'l': 'Rendement isentropique du compresseur', 'u': '-', 'defaut': 0.7},
            {'k': 'V_s_comp', 'l': 'Cylindrée du compresseur', 'u': 'm3', 'defaut': 0.06},
            {'k': 'LHV', 'l': 'Pouvoir calorifique inférieur du combustible', 'u': 'J/kg', 'defaut': 43000000.0},
            {'k': 'eta_combustion', 'l': 'Rendement de combustion', 'u': '-', 'defaut': 1.0},
            {'k': 'm_fuel', 'l': 'Débit de combustible', 'u': 'kg/s', 'defaut': 0.07},
            {'k': 'epsilon_s_tur', 'l': 'Rendement isentropique de la turbine', 'u': '-', 'defaut': 0.7},
        ],
        'resultats': [
            {'k': 'P_ext', 'l': 'Puissance nette', 'u': 'W'},
            {'k': 'P_compressor', 'l': 'Puissance absorbée par le compresseur', 'u': 'W'},
            {'k': 'P_turbine', 'l': 'Puissance produite par la turbine', 'u': 'W'},
            {'k': 'eta_thermal', 'l': 'Rendement thermique', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.f_rotor = 50.0           # Hz
        self.P_combustor = 8e5        # pression chambre combustion (Pa)

        # Compresseur
        self.epsilon_v_comp = 1.0
        self.epsilon_s_comp = 0.7
        self.V_s_comp = 0.06          # m3 (etait 1e-4 : 6 g/s d'air, voir docstring)

        # Combustor
        self.LHV = 43e6
        self.eta_combustion = 1.0
        self.m_fuel = 0.07            # kg/s

        # Turbine
        self.epsilon_s_tur = 0.7
        self.V_s_tur = 1e-4

        # Sous-composants
        self.compressor = VolCompressor()
        self.combustor = Combustor()
        self.turbine = Turbine()

        # Sorties
        self.P_ext = None
        self.P_compressor = None
        self.P_turbine = None
        self.eta_thermal = None
        self.df = []

    def calculate(self):
        # 1. Compresseur : Inlet -> Pcomb
        self.compressor.Inlet.fluid = self.Inlet.fluid
        self.compressor.Inlet.P = self.Inlet.P
        self.compressor.Inlet.h = self.Inlet.h
        self.compressor.Outlet.P = self.P_combustor
        self.compressor.epsilon_v = self.epsilon_v_comp
        self.compressor.epsilon_s = self.epsilon_s_comp
        self.compressor.V_s = self.V_s_comp
        self.compressor.f_rotor = self.f_rotor
        self.compressor.calculate()

        # 2. Combustor
        self.combustor.Inlet.fluid = self.compressor.Outlet.fluid
        self.combustor.Inlet.P = self.compressor.Outlet.P
        self.combustor.Inlet.h = self.compressor.Outlet.h
        self.combustor.Inlet.F = self.compressor.Outlet.F
        self.combustor.LHV = self.LHV
        self.combustor.eta_combustion = self.eta_combustion
        self.combustor.m_fuel = self.m_fuel
        self.combustor.calculate()

        # 3. Turbine : detente jusqu'a P_outlet (impose par Outlet.P)
        self.turbine.Inlet.fluid = self.combustor.Outlet.fluid
        self.turbine.Inlet.P = self.combustor.Outlet.P
        self.turbine.Inlet.h = self.combustor.Outlet.h
        self.turbine.Inlet.F = self.combustor.Outlet.F

        # Turbine.Object lit `LP` (Pa) et `IsenEff` : on les renseigne.
        self.turbine.LP = (self.Outlet.P if self.Outlet.P is not None
                           else 1e5)
        self.turbine.IsenEff = self.epsilon_s_tur
        self.turbine.calculate()

        self.Outlet.fluid = self.turbine.Outlet.fluid
        self.Outlet.P = self.turbine.Outlet.P
        self.Outlet.h = self.turbine.Outlet.h
        self.Outlet.F = self.turbine.Outlet.F

        # Bilans
        self.P_compressor = self.compressor.P_ext  # > 0 = consomme
        self.P_turbine = self.turbine.Q_turb       # > 0 = produite

        self.P_ext = self.P_turbine - self.P_compressor
        if self.combustor.P_fuel > 0:
            self.eta_thermal = self.P_ext / self.combustor.P_fuel
        else:
            self.eta_thermal = 0.0

        self.df = pd.DataFrame(
            {'GasTurbine': [self.Timestamp, self.Inlet.fluid,
                            self.compressor.m_flow, self.m_fuel,
                            self.combustor.To_degC,
                            self.P_compressor / 1000.0,
                            self.combustor.P_fuel / 1000.0,
                            self.P_turbine / 1000.0,
                            self.P_ext / 1000.0,
                            self.eta_thermal]},
            index=['Timestamp', 'fluid', 'm_air_kgs', 'm_fuel_kgs',
                   'T_combustor_degC', 'P_compr_kW', 'P_fuel_kW',
                   'P_turbine_kW', 'P_net_kW', 'eta_thermal'])
