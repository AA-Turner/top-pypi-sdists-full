from AHU.air_humide import air_humide
from AHU.air_humide import air_humide_NB
from AHU.AirPort.AirPort import AirPort
import pandas as pd


class Object:
    """Batterie froide à température de sortie imposée, sans déshumidification.

    La sortie est à ``T_target`` et à teneur en eau inchangée ; ``Q_th`` est le
    bilan d'enthalpie sur l'air sec (kW, négatif en froid). ``T_sat`` est la
    température d'apparatus dew point (ADP) ; ``Eff`` est le facteur de contact
    et ``FB`` le facteur de bypass. ``w_target`` n'est pas utilisé par le calcul.

    VALIDATION
    ----------
    * Trott & Welch, *Refrigeration and Air-Conditioning* (2000), ch. 24
      p. 249-250, **Example 24.8** : ADP 7 °C, facteur de contact 0,78, air à
      24 °C → 10,7 °C publié. La classe, sortie imposée à 10,7 °C, rend
      Eff = 0,7824 (0,78 publié, arrondi de 10,7) et FB = 0,2176. La partie
      humide de l'exemple (85 % de saturation en sortie) n'est pas couverte :
      la classe ne déshumidifie pas.
    * ASHRAE HVAC Systems and Equipment 2008, ch. 22, **Example 2 p. 22.8**
      (batterie sèche) : q_td = 46 600 W pour 1,0 m² à 4 m/s, air de 35 °C ;
      sortie à t_a2 = 35 − 46 600/(1000 × 1,20 × 1,0 × 4 × 1,0) (éq. 2a).
      La classe rend +0,6 % (cp 1,006 contre 1,0 arrondi), écart déclaré.
    Test : ``test/AHU/test_coolingcoil_tc_trott_ashrae.py``. Scène PyqtSimulator :
    « 4 - Composants et utilites / Batterie froide a sortie imposee (Trott 2000 ex. 24.8, ASHRAE 2008 ch. 22 ex. 2) » (exemple par défaut), vérifiée par
    ``test/PyqtSimulator/test_scenes_validation_publications.py`` (le nœud
    affiche le facteur de contact et le facteur de bypass calculés).
    """

    INTERFACE = {'titre': 'Batterie froide à température de sortie imposée', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'T_target', 'l': 'Température de sortie visée', 'u': '°C', 'defaut': 0}, {'k': 'T_sat', 'l': 'Température de surface (point de rosée appareil)', 'u': '°C', 'defaut': 7}, {'k': 'w_target', 'l': 'Humidité absolue visée', 'u': 'g/kg air sec', 'defaut': 8}, {'k': 'P_drop', 'l': 'Perte de charge', 'u': 'Pa', 'defaut': 0}], 'choix': [], 'resultats': [{'k': 'Q_th', 'l': 'Puissance frigorifique (négative)', 'u': 'kW'}, {'k': 'Eff', 'l': 'Facteur de contact', 'u': '-'}, {'k': 'FB', 'l': 'Facteur de bypass', 'u': '-'}, {'k': 'F_dry', 'l': "Débit d'air sec", 'u': 'kg/s'}]}

    def __init__(self):
        self.Inlet=AirPort()
        self.Outlet=AirPort()

        #parameter :
        self.P_drop=0

        '''Point de consignes'''
        self.w_target=8
        self.T_target=0
        
        '''Température point de rosée de l air au contact de la Coil froide '''
        self.T_sat=7  
        '''Températures inlet et outlet'''
        self.T_inlet=0
        self.T_Outlet=0
        
        '''Déshumidification Type'''
        self.Déshutype="Droite_sat"
                
        """facteur de bypass"""
        self.FB=0.2
        self.w_sat=0
        self.h_sat=0
        # calcul Outlet Coil
       
        self.Q_th=12      
        self.Eff=0.8 #efficacité de la Coil froide

        self.F=0
        self.F_dry=0 #Débit d'air sec
        self.df = None
        
    def calculate(self):
        #print("self.Inlet.P=",self.Inlet.P,"air_humide.Air_Pv_sat(self.T_sat)=",air_humide.Air_Pv_sat(self.T_sat),"self.T_sat=",self.T_sat)
        self.w_sat=air_humide.Air_w(T_db=self.T_sat, RH=100, P=self.Inlet.P)
        self.h_sat=air_humide.Air_h(T_db=self.T_sat,w=self.w_sat)
        self.Outlet.w=self.w_target
        self.T_inlet=air_humide_NB.Air3_Tdb(self.Inlet.w/1000, self.Inlet.P, self.Inlet.h)
        self.F=self.Inlet.F
        #print("self.w_sat=",self.w_sat,"self.w_target=",self.w_target)
        
        '''Refroidissement jusqu'à la témpérature de consigne'''
        
        
        # if self.T_inlet>=self.T_target and self.Inlet.w>=self.w_sat:
        #     self.Eff=(self.T_target-self.T_sat)/(self.T_inlet-self.T_sat)
        #     self.FB=1-self.Eff
        #     self.Outlet.h=self.h_sat+self.Eff*(self.Inlet.h-self.h_sat)
        #     self.Outlet.w=self.w_sat+self.Eff*(self.Inlet.w-self.w_sat)
            
        #if self.T_inlet>=self.T_target and self.Inlet.w<=self.w_sat :
        if self.T_inlet>=self.T_target :
            # Corrigé le 06/12/2026 : Eff valait (T_target - T_sat)/(T_in - T_sat),
            # c'est-à-dire le facteur de bypass, et FB le facteur de contact
            # (inversés). Définition publiée (Trott & Welch 2000, ch. 24
            # p. 249, Ex. 24.8) : facteur de contact = AC/AB
            # = (T_in - T_out)/(T_in - T_ADP), facteur de bypass = 1 - contact.
            # Même convention que CoolingCoil_Expert (28/09/2026). Q_th et
            # l'état de sortie sont inchangés.
            if self.T_inlet > self.T_sat:
                self.Eff=(self.T_inlet-self.T_target)/(self.T_inlet-self.T_sat)
            else:
                self.Eff=0.0
            self.FB=1-self.Eff
            self.Outlet.h=air_humide_NB.Air4_Hs(self.T_target, self.Inlet.P, self.Inlet.w/1000)
            self.Outlet.w=self.Inlet.w
                        
            ''' sans aucune action de la Coil froide (Pas de traitement à faire) '''
        else:
            self.Outlet.h=self.Inlet.h
            self.Outlet.w=self.Inlet.w
            self.Eff=0
            self.FB=1-self.Eff
    
    
        self.Outlet.P=self.Inlet.P-self.P_drop
        self.F_dry=(self.Inlet.F)/(1+(self.Inlet.w/1000))
        #print("self.F_dry=",self.F_dry)
        self.Q_th=(self.Outlet.h-self.Inlet.h)*self.F_dry       
        #self.Outlet.F=self.F_dry*air_humide_NB.Air3_Vs(self.Outlet.w/1000,self.Outlet.P,self.Outlet.h) #[kg air sec/s] * [m3/kg air sec] =[m3/s]
        self.Outlet.F=self.F_dry*(1+(self.Outlet.w/1000))
        #print("self.Inlet.F=",self.Inlet.F)
        #print("self.Outlet.F=",self.Outlet.F)
        self.Outlet.F_dry=self.F_dry

        self.df = pd.DataFrame({'CoolingCoil_Tc': [
                round(self.Outlet.T, 1), round(self.Outlet.RH, 1),
                round(self.Outlet.F, 3), round(self.Outlet.F_dry, 3),
                round(self.Outlet.P, 1), round(self.Outlet.h, 1),
                round(self.Outlet.w, 3), round(self.Q_th, 1),
                round(self.Eff, 3), round(self.FB, 3)]},
                index=['Outlet.T (C)', 'Outlet.RH (%)', 'Outlet.F (kg/s)',
                'Outlet.F_dry (kg/s)', 'Outlet.P (Pa)', 'Outlet.h (kJ/kg)',
                'Outlet.w (g/kgdry)', 'Q_th (kW)', 'Eff', 'FB'])
