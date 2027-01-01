from AHU.air_humide import air_humide
from AHU.air_humide import air_humide_NB
from AHU.AirPort.AirPort import AirPort
import pandas as pd


from scipy import *
from pylab import *
from scipy.optimize import bisect
from scipy.optimize import fsolve
from scipy.optimize import brentq


class Object:
    """Batterie froide « expert » : sortie imposée par une consigne de teneur en
    eau ``w_target`` (g/kg) et une HR visée ``Outlet_RH`` (90 % par défaut,
    saturation si l'air entrant dépasse 90 %), puissance par bilan d'enthalpie
    sur l'air sec (eau condensée non comptée).

    VALIDATION
    ----------
    ASHRAE Handbook HVAC Systems and Equipment (SI) 2008, ch. 22, Example 3
    p. 22.13 (``ashrae_hvac_systems_equipment_2008``) : air standard 3,2 m3/s
    (rho 1,20 : 3,84 kg/s), 27 °C sec / 19,5 °C humide (W1 11,2 g/kg,
    ha1 55,7 kJ/kg), sortie supposée saturée par l'ouvrage à 13,5 °C,
    W2 9,7 g/kg, ha2 38,0 kJ/kg ; qt = 67,6 kW (eau condensée hfw déduite).
    Rejoué avec w_target 9,7, Outlet_RH 100, débit d'air sec 3,84 kg/s :
    T sortie 13,58 °C (+0,08 K), h 38,17 kJ/kg (+0,45 %), Q_th 67,45 kW
    (−0,2 % ; la classe ne compte pas hfw = 0,085 kJ/kg, soit 0,33 kW, et
    les enthalpies de l'ouvrage sont lues sur le diagramme). Eff et FB
    (rapportés à w) ne sont pas confrontés. Test :
    test/AHU/test_cooling_coil_expert_ashrae_ex3.py ; scène PyqtSimulator
    « Batterie froide expert (ASHRAE HVAC 2008 ch. 22 ex. 3) ».
    """
    INTERFACE = {
        'titre': "Batterie froide (consigne d'humidité et de température)",
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'w_target', 'l': 'Teneur en eau de consigne en sortie', 'u': 'g/kg_as', 'defaut': 8},
            {'k': 'T_target', 'l': 'Température de consigne en sortie (refroidissement sensible)', 'u': '°C', 'defaut': 15},
            {'k': 'Outlet_RH', 'l': 'Humidité relative visée en sortie (déshumidification)', 'u': '%', 'defaut': 90},
            {'k': 'T_sat', 'l': 'Température de rosée de surface de la batterie', 'u': '°C', 'defaut': 7},
        ],
        'resultats': [
            {'k': 'Q_th', 'l': 'Puissance thermique échangée (négative = froid)', 'u': 'kW'},
            {'k': 'T_Outlet', 'l': 'Température de sortie (déshumidification)', 'u': '°C'},
            {'k': 'Eff', 'l': 'Efficacité de la batterie', 'u': '-'},
            {'k': 'FB', 'l': 'Facteur de bypass', 'u': '-'},
            {'k': 'Inlet_RH', 'l': "Humidité relative de l'air entrant", 'u': '%'},
            {'k': 'F_dry', 'l': "Débit d'air sec", 'u': 'kg/s'},
        ],
    }

    def __init__(self):
        self.Inlet=AirPort()
        self.Outlet=AirPort()

        #parameter :
        self.P_drop=0

        '''Point de consignes'''
        self.w_target=8
        self.T_target=15
        self.Outlet_RH=90
        
        
        
        '''Température point de rosée de l air au contact de la Coil froide '''
        self.T_sat=7  
        '''Températures inlet et outlet'''
        self.T_inlet=0
        self.T_Outlet=12
        self.Outlet_Pvsat=100# initialisation
        self.Inlet_RH=0
        
       
                
        """facteur de bypass"""
        self.FB=0.2
        self.w_sat=0
        self.h_sat=0
        # calcul Outlet Coil

        self.Q_th=12
        self.Eff=0.8 #efficacité de la Coil froide

        self.F=0
        self.F_m3h=0
        self.F_dry=0 #Débit d'air sec
        self.df = None
        
    @staticmethod
    def _sortie_a_w_et_RH(w_gkg, RH, P):
        """(Pv_sat, T) de l'air à teneur en eau ``w_gkg`` (g/kg) et HR ``RH`` (%).

        Formules d'``air_humide`` sans arrondi : Pv = P w / (w + 0,62198)
        (w en kg/kg), Pv_sat = Pv / (RH/100), puis T par inversion de
        ``Air_Pv_sat`` (monotone) sur [-100, 200] °C, son domaine de validité.
        """
        w = w_gkg / 1000.0
        Pv = P * w / (w + 0.62198)
        Pv_sat = Pv / (RH / 100.0)
        f = lambda T: air_humide.Air_Pv_sat(T) - Pv_sat
        if f(-100.0) > 0 or f(200.0) < 0:
            raise ValueError(
                f"CoolingCoil_Expert : Pv_sat = {Pv_sat:.1f} Pa hors du domaine "
                f"de Air_Pv_sat (-100 à 200 °C) pour w = {w_gkg} g/kg, HR = {RH} %."
            )
        T = brentq(f, -100.0, 200.0, xtol=1e-10)
        return Pv_sat, T

    def calculate(self):
        #print("self.Inlet.P=",self.Inlet.P,"air_humide.Air_Pv_sat(self.T_sat)=",air_humide.Air_Pv_sat(self.T_sat),"self.T_sat=",self.T_sat)
        self.w_sat=air_humide.Air_w(T_db=self.T_sat, RH=100, P=self.Inlet.P)
        self.h_sat=air_humide.Air_h(T_db=self.T_sat,w=self.w_sat)
        
        self.T_inlet=air_humide_NB.Air3_Tdb(self.Inlet.w/1000, self.Inlet.P, self.Inlet.h)
        self.F=self.Inlet.F
        #print("self.w_sat=",self.w_sat,"self.w_target=",self.w_target)
        
        
      #  Test du calcul de point de Outlet à 90% d'humidité 7.5 g/kg, 12°C
        self.Outlet.w=self.w_target
        # print("CC.Outlet.w consigne",self.Outlet.w)
        self.Inlet_RH=air_humide.Air_RH(Pv_sat=air_humide.Air_Pv_sat(self.T_inlet),w=self.Inlet.w,P=self.Inlet.P)
        
      
        if self.Inlet.w>=self.w_target and self.w_target>=self.w_sat:
            # Déshumidification : sortie à w_target et à l'HR visée (Outlet_RH
            # si l'air entrant est à 90 % au plus, saturation sinon).
            # Corrigé le 28/09/2026 : le point de sortie était cherché par
            # `fsolve` sur `Air_RH`, qui rend `round(RH, 2)` : fonction en
            # escalier, divergence jusqu'à T = −1319 °C et « math domain
            # error ». La température de sortie est désormais obtenue en
            # inversant directement Pv_sat(T) = Pv(w_target) / HR.
            RH_sortie = self.Outlet_RH if self.Inlet_RH <= 90 else 100
            self.Outlet_Pvsat, self.T_Outlet = self._sortie_a_w_et_RH(
                self.w_target, RH_sortie, self.Inlet.P)
            self.Outlet.h=air_humide.Air_h(T_db=self.T_Outlet, w=self.Outlet.w)
            # Efficacité et facteur de bypass rapportés à la teneur en eau
            # (même définition que le code d'origine laissé en commentaire) :
            # Eff = (w_in - w_out) / (w_in - w_sat). Elles restaient à
            # 0,8 / 0,2 (valeurs d'__init__) dans cette branche.
            if self.Inlet.w > self.w_sat:
                self.Eff=(self.Inlet.w-self.Outlet.w)/(self.Inlet.w-self.w_sat)
            else:
                self.Eff=0.0
            self.FB=1-self.Eff

        # '''Cas où l'w de l'air à traiter est inférieure l'w de consigne'''
        #         ''' Avec refroidissement sensible sans déshu '''
        elif self.Inlet.w<=self.w_target and self.T_inlet>=self.T_target:
            # Corrigé le 28/09/2026 : Eff valait (T_sat - T_target)/(T_in - T_sat),
            # négative (−0,478 pour 30 → 18 °C, T_sat = 7 °C) et FB > 1.
            # Définition du facteur de bypass : T_out = T_sat + FB (T_in - T_sat).
            if self.T_inlet > self.T_sat:
                self.Eff=(self.T_inlet-self.T_target)/(self.T_inlet-self.T_sat)
            else:
                self.Eff=0.0
            self.FB=1-self.Eff
            self.Outlet.h=air_humide_NB.Air4_Hs(self.T_target, self.Inlet.P, self.Inlet.w/1000)
            self.Outlet.w=self.Inlet.w

        elif self.Inlet.w>self.w_target and self.w_target<self.w_sat:
            # Corrigé le 28/09/2026 : ce cas tombait dans « aucune action »,
            # sans avertissement.
            raise ValueError(
                f"CoolingCoil_Expert : w_target = {self.w_target} g/kg est "
                f"inférieure à la teneur en eau à saturation à T_sat = "
                f"{self.T_sat} °C (w_sat = {self.w_sat} g/kg) : consigne de "
                f"déshumidification inatteignable. Abaissez T_sat ou relevez "
                f"w_target."
            )

         # ''' sans aucune action de la Coil froide (Pas de traitement à faire) '''
        else:
            self.Outlet.h=self.Inlet.h
            self.Outlet.w=self.Inlet.w
            self.Eff=0
            self.FB=1-self.Eff
            # print('CAS 5')



        # '''Test que la consigne de déshu est située entre w de l'air humide et HA_sat à la surface de la Coil froide'''
        # # if self.Déshutype="Droite_sat":
        # if self.Inlet.w>=self.w_target and self.w_target>=self.w_sat:
          
        #     self.Eff=(self.Inlet.w-self.Outlet.w)/(self.Inlet.w-self.w_sat)
        #     self.FB=1-self.Eff
        #     self.Outlet.h=self.Inlet.h-self.Eff*(self.Inlet.h-self.h_sat)
        #     self.T_Outlet=air_humide_NB.Air3_Tdb(self.w_target/1000, self.Inlet.P, self.Outlet.h)
            
        #     # print('CAS 1')
            
        #     #'''cas où après la transormation, la température de l'air traité est supérieure à la température de consigne'''
           
        #     # if self.T_Outlet>=self.T_target:
        #     #     self.Inlet.h=self.Outlet.h
        #     #     self.T_inlet=self.T_Outlet
        #     #     self.Eff=(self.T_target-self.T_sat)/(self.T_inlet-self.T_sat)
        #     #     self.FB=1-self.Eff
        #     #     self.Outlet.h=self.h_sat+self.Eff*(self.Inlet.h-self.h_sat)
        #     #     self.Outlet.w=self.w_sat+self.Eff*(self.w_target-self.w_sat)
              
        #         # print('CAS 2')
                
                
        #      #Air exterieur compris entre HA_sat et HA_Target et T_air extérieur > T_target   
       
        # elif self.Inlet.w>self.w_sat and self.Inlet.w<=self.w_target and self.T_inlet>=self.T_target:
        #     self.Eff=(self.T_target-self.T_sat)/(self.T_inlet-self.T_sat)
        #     self.FB=1-self.Eff
        #     self.Outlet.h=self.h_sat+self.Eff*(self.Inlet.h-self.h_sat)
        #     self.Outlet.w=self.w_sat+self.Eff*(self.w_target-self.w_sat)
        #     #self.Outlet.h=air_humide_NB.Air4_Hs(self.T_target, self.Inlet.P, self.Inlet.w/1000)
        #     #self.Outlet.w=self.Inlet.w
        #     # print('CAS 3')
            
        # # '''Cas où l'w de l'air à traiter est inférieure à l'HA_sat à la surface de la Coil'''
        # #         ''' Avec refroidissement sensible sans déshu '''
        # elif self.Inlet.w<=self.w_sat and self.T_inlet>=self.T_target:
        #     self.Eff=(self.T_sat-self.T_target)/(self.T_inlet-self.T_sat)
        #     self.FB=1-self.Eff
        #     self.Outlet.h=air_humide_NB.Air4_Hs(self.T_target, self.Inlet.P, self.Inlet.w/1000)
        #     self.Outlet.w=self.Inlet.w
        #     #print('CAS 4')
            
        #     ''' sans aucune action de la Coil froide (Pas de traitement à faire) '''
        # else:
        #     self.Outlet.h=self.Inlet.h
        #     self.Outlet.w=self.Inlet.w
        #     self.Eff=0
        #     self.FB=1-self.Eff
        #     # print('CAS 5') 
        
        
        
        
        
        self.Outlet.P=self.Inlet.P-self.P_drop
        # print("self.Outlet.P",self.Outlet.P)  
         
         
        #self.F_dry=(self.Inlet.F)/air_humide_NB.Air3_Vs(self.Inlet.w/1000,self.Inlet.P,self.Inlet.h) #[m3/s] / [m3/kg air sec]  = [kg air sec/s]
        self.F_dry=(self.Inlet.F)/(1+(self.Inlet.w/1000))
        #print("self.F_dry=",self.F_dry)
        self.Q_th=(self.Outlet.h-self.Inlet.h)*self.F_dry       
        #self.Outlet.F=self.F_dry*air_humide_NB.Air3_Vs(self.Outlet.w/1000,self.Outlet.P,self.Outlet.h) #[kg air sec/s] * [m3/kg air sec] =[m3/s]
        self.Outlet.F=self.F_dry*(1+(self.Outlet.w/1000))
        #print("self.Inlet.F=",self.Inlet.F)
        #print("self.Outlet.F=",self.Outlet.F)
        self.Outlet.F_dry=self.F_dry

        self.df = pd.DataFrame({'CoolingCoil_Expert': [
                round(self.Outlet.T, 1), round(self.Outlet.RH, 1),
                round(self.Outlet.F, 3), round(self.Outlet.F_dry, 3),
                round(self.Outlet.P, 1), round(self.Outlet.h, 1),
                round(self.Outlet.w, 3), round(self.Q_th, 1),
                round(self.Eff, 3), round(self.FB, 3)]},
                index=['Outlet.T (C)', 'Outlet.RH (%)', 'Outlet.F (kg/s)',
                'Outlet.F_dry (kg/s)', 'Outlet.P (Pa)', 'Outlet.h (kJ/kg)',
                'Outlet.w (g/kgdry)', 'Q_th (kW)', 'Eff', 'FB'])
