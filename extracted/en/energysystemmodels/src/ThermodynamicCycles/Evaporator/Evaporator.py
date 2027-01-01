from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd 

import numpy as np
from ThermodynamicCycles.results_frame import completer_df, etat_port, stamp, tableaux_demandes, with_timestamp

class Object:
    """Évaporateur d'un cycle : la sortie est la vapeur saturée à la pression d'entrée, plus la surchauffe
    ``surchauff`` ; ``Q_evap`` est la chaleur reçue par le fluide. La pression vient de ``Ti_degC``, de
    ``LP_bar`` ou, à défaut, du port d'entrée. Sert aussi de générateur de vapeur d'un cycle moteur.

    VALIDATION (test/Reference/test_vb175_cycle_frigorifique_cengel.py, 25/12/2026)
    Y. A. Çengel et M. A. Boles, Thermodynamics: An Engineering Approach, 7e éd., McGraw-Hill, 2011,
    problème 11-26 (manuel des solutions, p. 11-19) : R-134a, 0,025 kg/s, 200 kPa / 1,4 MPa.
    * surchauffe de 10,1 K, liquide sous-refroidi de 4,4 K : h1 - h4 = 132,70 kJ/kg pour 132,66 publié,
      Q_evap = 3,318 kW pour 3,317 (0,02 %) ;
    * cycle idéal, surchauffe nulle : 2,930 kW pour 2,931 recalculé avec les enthalpies du manuel. Le manuel
      IMPRIME 3,931 kW : coquille, son COP (2,886) et sa chaleur cédée (3,947 kW) correspondent à 2,931.
    Tolérance du test : 2e-3 (tables A-11 à A-13 du livre contre CoolProp, différences d'enthalpie seules).
    En générateur de vapeur (test/Reference/test_vb175_rankine_hirn_meunier.py) : F. Meunier, Aide-mémoire
    Thermodynamique de l'ingénieur, 2e éd., Dunod, 2009, tableaux 5.1 p. 157 et 5.2 p. 169 : vapeur saturée
    à 300 °C, 2 749,64 kJ/kg pour 2 748,62 ; surchauffe de 200 K (500 °C), 3 392,41 pour 3 390,86 (0,05 %).
    Second fluide, R-22 (test/Reference/test_vb177_cycle_frigorifique_r22_cengel.py, 25/12/2026, VB177) :
    Çengel et Boles 2011, problème 11-25 (c), manuel des solutions p. 11-18, cycle idéal entre −15 et
    40 °C : effet frigorifique 149,52 kJ/kg pour 149,2 publié (0,2 %). L'en-tête du manuel nomme le
    R-134a ; ses enthalpies sont celles du R-22 (au R-134a : 133,2 kJ/kg). Tolérance 3e-3.
    Validations antérieures : test/Reference/test_moran_2003_cycles_assembles.py (Moran et al. 2003,
    ex. 8.1, 8.2, 8.5 à 8.7).
    LIMITE : la surchauffe est une DONNÉE ; ni surface d'échange ni fluide secondaire ne sont calculés ici.
    """
    INTERFACE = {'titre': 'Évaporateur (cycle frigorifique)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'Ti_degC', 'l': 'Température d’évaporation', 'u': '°C', 'defaut': None}, {'k': 'LP_bar', 'l': 'Basse pression', 'u': 'bar', 'defaut': None}, {'k': 'fluid', 'l': 'Fluide frigorigène', 'u': '', 'defaut': None}, {'k': 'surchauff', 'l': 'Surchauffe', 'u': 'K', 'defaut': 2}], 'choix': [], 'resultats': [{'k': 'Q_evap', 'l': 'Puissance frigorifique', 'u': 'W'}, {'k': 'Tsv', 'l': 'Température de vapeur saturée', 'u': 'K'}, {'k': 'To', 'l': 'Température de sortie', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet=FluidPort() 
        self.Ti_degC=None #Tevap
        self.LP_bar=None
        self.fluid = None
        self.Outlet=FluidPort()
        
        self.surchauff=2 #surchauffe
        self.Tl_sat=0
        self.Tsv=0
        self.Hsv=0
        self.Ssv=0
        self.To=0
        self.Ho=0
        self.So=0
        self.Q_evap=0
        
        self.Qevap_i=[] #descritisation de la puissance de l'évaporateur
        self.Tfluid_i=[]
        
        
        #calcul côté eau
        # self.Tw_inlet=30 #°C donnéesd'entrée
        # self.Tw_outlet=20 #°C recalculée
        # self.m_water_flow=1000000000000000000 #m3/h donnée d'entée
        # self.h_water_outlet=0
        # self.h_water_inlet=0
        # self.Twater_i=[]
        
        #calcul de pincement
        #◙self.pinch=[]

        #output data
        self.df=[]
        
    def calculate (self):
        if self.fluid is None:
          self.fluid=self.Inlet.fluid
        else:
          self.Inlet.fluid=self.fluid
       # print("evaporateur P1",self.Inlet.P)

        # Pevap calculation
        if self.Ti_degC is not None:
          self.Inlet.P=ThermoPropsSI('P','T',self.Ti_degC+273.15,'Q',0,self.fluid)
        if self.LP_bar is not None:
          self.Inlet.P=1e5*self.LP_bar
        
        # sortie = vapeur saturee + surchauffe : calcul commun a l'echangeur monofluide (VB167)
        from ThermodynamicCycles.HEX.SingleStreamBalanceSetpointHEX import saturated_outlet
        self.Tsv, self.Hsv, self.Ssv, self.To, self.Ho, self.So = saturated_outlet(
            self.Inlet.P, self.fluid, 'saturated_vapor', self.surchauff)
        self.Tl_sat=ThermoPropsSI('T','P',self.Inlet.P,'Q',0,self.fluid)
        
       # print("evaporateur T1",self.Ti-273.15)
        # (surchauffe nulle : vapeur SATUREE lue par le titre, corrige le 10/11/2026)
        self.Outlet.fluid=self.fluid 
        self.Outlet.h=self.Ho
        self.Outlet.F=self.Inlet.F
        self.Outlet.P=self.Inlet.P
        
      #  Q_evap avec surchauffe
        self.Q_evap=-self.Inlet.F*(self.Inlet.h-self.Outlet.h)
        
      #  print("self.Inlet.h=",self.Inlet.h)
        
        #print("self.Q_evap=",self.Q_evap)
        if self.Q_evap!=0:
            self.Qevap_i=np.arange(0,self.Q_evap,(self.Q_evap/20)) #descritisation de la puissance de l'évaporateur
        #print("self.Qevapi (kW)=",self.Qevap_i)
      
        
          #bilan sur l'eau
        
        # self.h_water_inlet=PropsSI('H','P',101325,'T',self.Tw_inlet+273.15,"water")
        # print("self.h_water_inlet=",self.h_water_inlet)
        # self.h_water_outlet=(-self.Q_evap/(self.m_water_flow/3.6))+self.h_water_inlet
        # print("self.h_water_outlet=",self.h_water_outlet)
        # self.Tw_outlet=PropsSI('T','P',101325,'H',self.h_water_outlet,"water")-273.15
        # print("self.Tw_outlet=",self.Tw_outlet)
        
        if len(self.Qevap_i)>=20 and self.Q_evap!=0: 
            #calcul descrtisation de la temp du fluide frigorigene
            # liste refaite a chaque calcul (VB49) : elle s'allongeait de 20 points
            self.Tfluid_i=[0]*len(self.Qevap_i)
            
            for i in range(0,len(self.Qevap_i),1):
                self.Tfluid_i[i]=ThermoPropsSI('T','H',self.Inlet.h+self.Qevap_i[i]/self.Inlet.F,'P',self.Inlet.P,self.fluid)
            #print("self.Tfluid_i=",self.Tfluid_i)
            
            #calcul descrtisation de la temp de l'eau   
            
        #     for i in range(len(self.Qevap_i)):
        #         self.Twater_i.append(0)
            
        #     for i in range(0,len(self.Qevap_i),1):
               
        #         self.Twater_i[i]=PropsSI('T','H',self.h_water_outlet+self.Qevap_i[i]/(self.m_water_flow/3.6),'P',101325,"water")
        #     print("self.Twater_i=",self.Twater_i)
            
        #     for i in range(len(self.Qevap_i)):
        #         self.pinch.append(0)
        #         self.pinch[i]=self.Twater_i[i]-self.Tfluid_i[i]
        # print("self.pinch=",self.pinch)

        # Results
        self.Outlet.calculate_properties()
        if not tableaux_demandes():          # point fixe d'un appelant : tableau non construit
            stamp(self)
            return
        self.df = pd.DataFrame({'Evaporator': [self.fluid,self.Outlet.F,self.Inlet.P/100000,self.Tsv-273.15,self.Hsv/1000, self.Ssv/1000, self.To-273.15,self.Ho/1000,self.So/1000,self.Q_evap/1000], },
                      index = ['fluid','Outlet.F','Pevap(bar)','Tsv(°C)', 'Hsv(kJ/kg)', 'Ssv(kJ/kg-K)','To(°C)', 'Ho(kJ/kg)', 'So(kJ/kg-K)','Q_evap(kW)',])
        with_timestamp(self)
        T_entree, x_entree = etat_port(self.Inlet)
        completer_df(self, {
            'T_entrée(°C)': T_entree,
            'h_entrée(kJ/kg)': self.Inlet.h / 1000,
            'Titre à l’entrée(-)': x_entree,
            'Surchauffe(K)': self.surchauff,
            'Effet frigorifique massique(kJ/kg)': (self.Ho - self.Inlet.h) / 1000,
        })
       
     

        