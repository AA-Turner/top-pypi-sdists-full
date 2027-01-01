"""MixedStorage -- ballon de stockage parfaitement melange (une temperature).

Bilan : rho V Cp dT/dt = m Cp (Ti - T) + U S (Tamb - T) + Q_in_W, integre
EXACTEMENT sur le pas t (solution exponentielle, coefficients constants sur le
pas). Etat conserve : Tinit_degC <- T_degC apres chaque calculate().

OPTION Q_in_W (08/12/2026, defaut 0.0 : calcul inchange bit pour bit) :
puissance nette apportee directement au ballon (apports solaires - soutirage),
terme Qu - Ql de Kalogirou eq. (5.31).

VALIDATION (test/ThermodynamicCycles/test_mixed_storage_kalogirou_ex5_2.py, 08/12/2026)
-------------------------------------------------------------------------------------
Kalogirou, *Solar Energy Engineering*, 2e ed. (2014) (`kalogirou_2014`),
Example 5.2 p. 286-287, Table 5.3, relu sur la page : 500 kg d'eau,
(UA)s = 12 W/K, local a 20 degC, 45 degC initial, Qu = 0,0,0,10,21,30,40,55,
65,55 MJ/h, Ql = 12 (3 h), 15 (3 h), 25 MJ/h (4 h) -> 38,7 ... 86,4 degC.
Rejoue avec V = 0,5 m3, rho 1000, Cp 4180 impose a chaque pas, U S = 12,
Q_in_W = (Qu - Ql)/3600 : 38,81 (38,7) ... 85,96 degC (86,4), -0,44 K en
10 h. Ecart de SCHEMA : l'ouvrage integre par Euler explicite horaire
(pertes a la temperature de debut d'heure, eq. 5.34) et arrondit Ts a 0,1 K
a chaque pas -- rejoue ce schema, le test retrouve les 10 valeurs publiees ;
la classe integre la solution exacte. Avec le Cp de CoolProp : 85,91 degC.

DEFAUT DOCUMENTE, NON CORRIGE : ``self.T = T_degC + 273.17`` (au lieu de
273.15) ; T ne sert qu'au Cp recalcule et a l'enthalpie de sortie (+0,02 K,
soit ~84 J/kg sur l'eau). Corriger changerait les sorties existantes :
arbitrage de Zoheir.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd 
import math

class Object :
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Ballon de stockage mélangé (une couche)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'V', 'l': 'Volume', 'u': 'm3', 'defaut': 1},
            {'k': 'Tinit_degC', 'l': 'Température initiale', 'u': '°C', 'defaut': 12},
            {'k': 't', 'l': 'Pas de temps', 'u': 's', 'defaut': 3600},
            {'k': 'U', 'l': 'Coefficient de déperdition', 'u': 'W/m2/K', 'defaut': 0},
            {'k': 'S', 'l': 'Surface de déperdition', 'u': 'm2', 'defaut': 3},
            {'k': 'Tamb_degC', 'l': 'Température ambiante', 'u': '°C', 'defaut': 12},
            {'k': 'Q_in_W', 'l': 'Puissance nette apportée (apports - soutirages)', 'u': 'W', 'defaut': 0.0},
        ],
        'choix': [],
        'resultats': [
            {'k': 'T_degC', 'l': 'Température du ballon en fin de pas', 'u': '°C'},
            {'k': 'Qstr_J', 'l': 'Énergie stockée', 'u': 'J'},
            {'k': 'cumul_Qstr_kWh', 'l': 'Énergie stockée cumulée', 'u': 'kWh'},
        ],
    }
    def __init__(self):

        self.Timestamp=None

        self.Inlet=FluidPort() 
        self.Outlet=FluidPort()
        self.df=[]
        self.Qstr_J=None #Energie stockée
        self.cumul_Qstr_kWh=0

        self.V=1
        self.Tinit_degC=12
        self.rho=1000
        self.m=1000/3600
        self.t=3600
        self.Ti_degC=60
        self.T=None
        self.T_degC=None
        self.Cp=4181
        self.U=0 #coeffcient d'échange global
        self.S=3 # surface d'échange vers l'ambiance
        self.Tamb_degC=12 #Température ambiance
        self.Q_in_W=0.0 # puissance nette apportée au ballon (W) : apports - soutirages (option, défaut 0)
        self.const=None #constante de calcul (pour simplfier l'écriture)
        self.const_t=None # constante de calcul exp
    def calculate(self):
        self.m=self.Inlet.F
        self.Ti_degC=-273.15+ThermoPropsSI('T','P',self.Inlet.P,'H',self.Inlet.h,self.Inlet.fluid)
        

        self.const=(self.m*self.Cp*self.Ti_degC+self.U*self.S*self.Tamb_degC+self.Q_in_W)/(self.m*self.Cp+self.U*self.S)
        #print("Ti_degC",self.const)
        self.const_t=(self.m*self.Cp+self.U*self.S)/(self.rho*self.V*self.Cp)

        self.T_degC=self.const+(self.Tinit_degC-self.const)*math.exp(-(self.const_t*self.t))
        self.T=self.T_degC+273.17

        #recalcul du CP
        self.Cp=ThermoPropsSI('CPMASS','P',self.Inlet.P,'T',self.T,self.Inlet.fluid)
        #print("Cp=",self.Cp)
        #calcul de l'énergie stockée
        self.Qstr_J=self.rho*self.V*self.Cp*(self.T_degC-self.Tinit_degC)
        self.Qstr_kWh=self.Qstr_J/(3600000)
        self.cumul_Qstr_kWh=self.Qstr_J/(3600000)+self.cumul_Qstr_kWh
        
        self.Qstr_kW=self.Qstr_kWh/(self.t/3600)
        #connecteur de Outlet
        self.Outlet.fluid=self.Inlet.fluid
        self.Outlet.h=ThermoPropsSI('H','P',self.Inlet.P,'T',self.T,self.Inlet.fluid)
        self.Outlet.P=self.Inlet.P
        self.Outlet.F=self.Inlet.F

        

        self.df = pd.DataFrame({'MixedStorage': [self.Timestamp,self.Inlet.fluid,self.Ti_degC,self.Inlet.F,self.T_degC,self.Inlet.h,self.Outlet.h,self.Qstr_kWh,self.Qstr_kW,self.cumul_Qstr_kWh,], },
                      index = ['Timestamp','str_fluid','str_Ti_degC','str_Inlet.F','str_T_degC','str_Inlet.h','str_Outlet.h','Qstr_kWh','Qstr_kW',"cumul_Qstr_kWh",  ])

        #reinitialisation de la Température pour une n éme ittération 
        self.Tinit_degC=self.T_degC
       