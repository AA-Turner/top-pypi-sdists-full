from AHU.air_humide import air_humide
import pandas as pd
from AHU.AirPort.AirPort import AirPort

class Object:
    """Batterie chaude à consigne : chauffage SENSIBLE de l'air jusqu'à ``To_target`` (°C), à humidité
    absolue constante ; ``Q_th`` (kW) = débit d'air sec × hausse d'enthalpie. Aucune action si l'air entre
    déjà plus chaud que la consigne.

    VALIDATION (test/Reference/test_vb176_traitement_air_trott.py, 25/12/2026, VB176)
    A. R. Trott et T. Welch, Refrigeration and Air-Conditioning, 3e éd., Butterworth-Heinemann, 2000,
    ch. 24 (``trott_welch_2000``) :
    * Example 24.1 p. 240, 68 kg/s chauffés de 16 à 34 °C : 1 248,4 kW pour 1 248 publiés, l'humidité (non
      donnée) étant prise à 7,5 g/kg pour rendre le cp de 1,02 kJ/kg.K du livre ; 1 231,3 kW en air sec ;
    * Example 24.2 p. 240-241, 68 kg/s de 19 à 26,2 °C : 499,3 kW pour 500, hausse d'enthalpie
      7,343 kJ/kg d'air sec pour 7,35 lus sur le diagramme.
    Tolérances : 1e-3 et 2e-3.
    Validation antérieure : ASHRAE Handbook - Fundamentals 2021, ch. 1, Example 2 p. 1.13
    (test/Reference/test_ashrae_2021_transformations_air_humide.py) : 489,9 kW pour 490.
    Réchauffage après déshumidification (test/Reference/test_vb179_batterie_adp_rechauffage_trott.py,
    25/12/2026, VB179) : Trott et Welch 2000, Example 24.11 p. 252-253, air sortant de la batterie froide à
    10,7 °C réchauffé à 19 °C à humidité constante (6,71 g/kg) : 48,7 % de saturation pour 50 publiés,
    8,4 kJ/kg d'air sec, soit 47 % du froid fourni (valeurs non imprimées par le livre).
    """
    INTERFACE = {'titre': 'Batterie chaude', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'To_target', 'l': 'Température de soufflage visée', 'u': '°C', 'defaut': 20}, {'k': 'P_drop', 'l': 'Perte de charge', 'u': 'Pa', 'defaut': 0}], 'choix': [], 'resultats': [{'k': 'Q_th', 'l': 'Puissance thermique', 'u': 'kW'}, {'k': 'RH_out', 'l': 'Humidité relative de sortie', 'u': '%'}, {'k': 'T_in', 'l': 'Température d’entrée', 'u': '°C'}]}

    def __init__(self):
        self.Inlet=AirPort() 
        self.Outlet=AirPort()
        self.P=0
        self.P_drop=0
        self.id=2
        # données air neuf
        self.T_in=0
        self.hi=0
        self.wi=12
        self.F=0
        self.F_dry=0
        
        #consigne
        self.To_target=20
        # calcul Outlet Coil
        self.ho=0
        self.Q_th=12
        self.RH_out=0
        self.df = None  # DataFrame pour afficher les résultats
       
        
    def calculate(self):
        
          #connecteur  
        self.Outlet.P=self.Inlet.P-self.P_drop
      
        self.wi=self.Inlet.w
        self.P=self.Inlet.P
        self.hi=self.Inlet.h
        self.F=self.Inlet.F
        # print("cond self.F",self.F)
        self.T_in=air_humide.Air_T_db(w=self.wi,h=self.hi,P=self.Inlet.P)
        self.F_dry=(self.F)/(1+self.wi/1000) #[kg air sec/s]
        ''' Témpérature fluide entré Coil < Température consigne -> Rechauffement sensible'''
        if self.To_target>self.T_in:
            
            self.ho=air_humide.Air_h(T_db=self.To_target,w=self.wi)
         
          #  print("ho=",self.ho)
            self.F_dry=(self.F)/(1+self.wi/1000) # [kg air sec/s]
           # print("self.F_dry=",self.F_dry,"self.Inlet.P=",self.Inlet.P,"self.F=",self.F)
            self.Q_th=(self.ho-self.hi)*self.F_dry
           # print("self.Q_th=",self.Q_th)
            self.RH_out=air_humide.Air_RH(Pv_sat=air_humide.Air_Pv_sat(self.To_target),w=self.wi,P=self.Outlet.P) #parametrer la pression
           # print("self.RH_out=",self.RH_out)
        
            ''' Température fluide entrée Coil > température de consigne -> Aucune action'''    
        else:
            self.ho=self.hi
            self.Q_th=0
            self.RH_out=air_humide.Air_RH(Pv_sat=air_humide.Air_Pv_sat(self.T_in),w=self.wi,P=self.Outlet.P)
 
              
       
        #connecteur   
      
          
        self.Outlet.w=self.Inlet.w
        
        self.Outlet.h=self.ho
        
        self.Outlet.F=self.F_dry*(1+self.Outlet.w/1000)  #[kg air sec/s] * [m3/kg air sec] =[m3/s]
        self.Outlet.F_dry=self.F_dry
#
        # print(self.Outlet.w/1000, self.Outlet.P, self.Outlet.h)       

       

        # Convertir les données en DataFrame sans transposer
        self.df = pd.DataFrame({'HeatingCoil': [ 
                self.id, round(self.Outlet.T, 1), round(self.Outlet.RH, 1), 
                round(self.Outlet.F, 3), round(self.Outlet.F_dry, 3), 
                round(self.Outlet.P, 1), round(self.Outlet.P / 100000, 1), 
                round(self.Outlet.h, 1), round(self.Outlet.w, 3), 
                round(self.Outlet.Pv_sat, 1),round(self.Q_th, 1)], },
                      index = ['ID', 'Outlet.T (C)', 'Outlet.RH (%)', 'Outlet.F (kg/s)', 
                'Outlet.F_dry (kg/s)', 'Outlet.P (Pa)', 'Outlet.P/10^5 (bar)', 
                'Outlet.h (kJ/kg)', 'Outlet.w (g/kgdry)', 'Outlet.Pv_sat (Pa)','Q_th (kW)'])