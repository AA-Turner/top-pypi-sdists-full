from AHU.air_humide import air_humide
from AHU.air_humide import air_humide_NB
from AHU.AirPort.AirPort import AirPort
import warnings

import pandas as pd

BYPASS_MODELS = ('mixing_line', 'legacy')


class Object:
    """Batterie froide à température de surface ``T_sat`` (point de rosée de
    l'appareil, ADP) ; puissance par bilan d'enthalpie sur l'air sec (kW, eau
    condensée non comptée).

    * ``w_in >= w_target >= w_sat`` : déshumidification jusqu'à ``w_target`` sur
      la droite entrée - saturation (``T_target`` ignorée) ;
    * ``w_sat < w_in <= w_target`` : refroidissement jusqu'à ``T_target`` sur la
      même droite. La surface étant sous le point de rosée de l'air, l'air perd
      un peu d'eau ; il n'en gagne jamais ;
    * ``w_in <= w_sat`` : refroidissement sensible jusqu'à ``T_target``.

    ``Eff`` est le facteur de contact et ``FB = 1 - Eff`` le facteur de bypass
    (Trott & Welch 2000, § 24.7 p. 249 : AC/AB et CB/AB sur la droite de mélange).

    CORRECTION DU 23/12/2026 (VB30), option ``bypass_model`` :
    * ``'mixing_line'`` (défaut) : décrit ci-dessus ;
    * ``'legacy'`` : ancien calcul au bit près. Entre ``w_sat`` et ``w_target``
      il prenait ``w_target`` pour l'humidité d'entrée (l'air pouvait gagner de
      l'eau) et ``Eff`` y valait le facteur de bypass ; en sensible, ``Eff``
      était négative.

    VALIDATION
    ----------
    Test : test/Reference/test_vb30_33_corrections.py.
    * Trott & Welch, *Refrigeration and Air-Conditioning* 3e éd. (2000),
      Example 24.8 p. 249-250 : air à 24 °C, 45 % de saturation, ADP 7 °C,
      sortie à 10,7 °C -> facteur de contact 0,782 pour 0,78 ; enthalpie
      27,69 kJ/kg pour 27,81, 83,8 % de saturation pour 84 %.
    * ASHRAE HVAC Systems and Equipment 2008, ch. 22, Example 1 p. 22.8
      (``ashrae_hvac_systems_equipment_2008``) : 4,2 m3/s d'air standard de 29,5
      à 24 °C sans déshumidification -> 27,9 kW pour 27,7 (+0,6 %, cp arrondi à
      1,0 dans l'ouvrage).
    * Trott & Welch 2000 (``trott_welch_2000``), droite entrée - saturation pilotée par la température
      de sortie (test/Reference/test_vb178_melange_batterie_trott.py, 25/12/2026, VB178) :
      Example 24.6 p. 247, air à 23 °C et 50 % de saturation, eau glacée à 5 °C, efficacité 70 % ->
      10,4 °C, 6,44 g/kg pour 6,45, 82,1 % de saturation pour 82, 26,73 kJ/kg pour 26,7 ;
      Example 24.7 p. 247-249 -> 18,98 kJ/kg cédés pour 19,09 (−0,6 %), eau +1,13 K pour 1,1 ;
      Example 24.10 p. 251-252, air à 23 °C et 40 % de saturation, ADP −1 °C, sortie à 5 °C -> facteur de
      contact 0,750 pour 75 %, rapport sensible / total 0,725 pour 0,72.
    * Trott & Welch 2000, recherche de l'ADP et déshumidification suivie d'un réchauffage
      (test/Reference/test_vb179_batterie_adp_rechauffage_trott.py, 25/12/2026, VB179) :
      Example 24.9 p. 250, de 27 °C et 52 % de saturation à 15 °C et 80 % : ADP calculé 7,7 °C pour 9 °C
      LUS sur le diagramme ; avec 9 °C la classe rend 81,4 % de saturation pour 80 (8,69 g/kg pour 8,52,
      + 2 % : lecture graphique peu sensible, écart déclaré) ;
      Example 24.11 p. 252-253, de 24 °C et 45 % à 19 °C et 50 % (6,90 g/kg pour 0,0069 kg/kg) : aucune
      température de surface n'y mène en une étape ; la batterie de l'Example 24.8 sort à 6,71 g/kg
      (−2,7 %), soit 48,7 % de saturation pour 50 après réchauffage à 19 °C.

    LIMITES
    -------
    * ``T_target < T_sat`` est impossible pour l'air : refusé sur la droite de
      mélange, signalé par un avertissement en sensible (sortie inchangée).
    * ``w_target < w_sat`` avec ``w_in > w_sat`` : aucune action, sans message
      (``CoolingCoil_Expert`` le refuse).
    """
    INTERFACE = {'titre': 'Batterie froide', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'T_target', 'l': 'Température de sortie visée', 'u': '°C', 'defaut': 0}, {'k': 'w_target', 'l': 'Humidité absolue visée', 'u': 'g/kg', 'defaut': 8}, {'k': 'T_sat', 'l': 'Température de surface (point de rosée de l’appareil)', 'u': '°C', 'defaut': 7}, {'k': 'FB', 'l': 'Facteur de by-pass', 'u': '', 'defaut': 0.2}, {'k': 'Eff', 'l': 'Efficacité', 'u': '', 'defaut': 0.8}, {'k': 'P_drop', 'l': 'Perte de charge', 'u': 'Pa', 'defaut': 0}], 'choix': [{'k': 'bypass_model', 'l': 'Refroidissement sous la consigne d’humidité', 'options': ['mixing_line', 'legacy'], 'defaut': 'mixing_line'}], 'resultats': [{'k': 'Q_th', 'l': 'Puissance froide', 'u': 'kW'}, {'k': 'T_Outlet', 'l': 'Température de sortie', 'u': '°C'}, {'k': 'F_m3h', 'l': 'Débit volumique', 'u': 'm3/h'}]}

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
        self.bypass_model='mixing_line'   # 'legacy' : calcul d'avant le 23/12/2026
        self.w_sat=0
        self.h_sat=0
        # calcul Outlet Coil

        self.Q_th=12
        self.Eff=0.8 #efficacité de la Coil froide

        self.F=0
        self.F_m3h=0
        self.F_dry=0 #Débit d'air sec
        self.df = None
        
    def calculate(self):
        if self.bypass_model not in BYPASS_MODELS:
            raise ValueError("CoolingCoil : bypass_model = %r inconnu (%s)"
                             % (self.bypass_model, ", ".join(BYPASS_MODELS)))
        #print("self.Inlet.P=",self.Inlet.P,"air_humide.Air_Pv_sat(self.T_sat)=",air_humide.Air_Pv_sat(self.T_sat),"self.T_sat=",self.T_sat)
        self.w_sat=air_humide.Air_w(T_db=self.T_sat, RH=100, P=self.Inlet.P)
        self.h_sat=air_humide.Air_h(T_db=self.T_sat,w=self.w_sat)
        self.Outlet.w=self.w_target
        self.T_inlet=air_humide_NB.Air3_Tdb(self.Inlet.w/1000, self.Inlet.P, self.Inlet.h)
        self.F=self.Inlet.F
        #print("self.w_sat=",self.w_sat,"self.w_target=",self.w_target)
        
        '''Test que la consigne de déshu est située entre w de l'air humide et HA_sat à la surface de la Coil froide'''
        # if self.Déshutype="Droite_sat":
        if self.Inlet.w>=self.w_target and self.w_target>=self.w_sat:
          
            self.Eff=(self.Inlet.w-self.Outlet.w)/(self.Inlet.w-self.w_sat)
            self.FB=1-self.Eff
            self.Outlet.h=self.Inlet.h-self.Eff*(self.Inlet.h-self.h_sat)
            self.T_Outlet=air_humide_NB.Air3_Tdb(self.w_target/1000, self.Inlet.P, self.Outlet.h)
            # print('CAS 1')
            
            #'''cas où après la transormation, la température de l'air traité est supérieure à la température de consigne'''
           
            # if self.T_Outlet>=self.T_target:
            #     self.Inlet.h=self.Outlet.h
            #     self.T_inlet=self.T_Outlet
            #     self.Eff=(self.T_target-self.T_sat)/(self.T_inlet-self.T_sat)
            #     self.FB=1-self.Eff
            #     self.Outlet.h=self.h_sat+self.Eff*(self.Inlet.h-self.h_sat)
            #     self.Outlet.w=self.w_sat+self.Eff*(self.w_target-self.w_sat)
              
                # print('CAS 2')
                
                
             #Air exterieur compris entre HA_sat et HA_Target et T_air extérieur > T_target   
       
        elif self.Inlet.w>self.w_sat and self.Inlet.w<=self.w_target and self.T_inlet>=self.T_target:
            if self.bypass_model=='legacy':
                self.Eff=(self.T_target-self.T_sat)/(self.T_inlet-self.T_sat)
                self.FB=1-self.Eff
                self.Outlet.h=self.h_sat+self.Eff*(self.Inlet.h-self.h_sat)
                self.Outlet.w=self.w_sat+self.Eff*(self.w_target-self.w_sat)
            else:
                if self.T_target<self.T_sat:
                    raise ValueError(
                        f"CoolingCoil : T_target = {self.T_target} °C est sous la "
                        f"température de surface T_sat = {self.T_sat} °C : l'air ne "
                        f"peut pas l'atteindre. Relevez T_target ou abaissez T_sat "
                        f"(w_target = {self.w_target} g/kg ne commande rien ici : "
                        f"l'air entrant est à {self.Inlet.w:.3f} g/kg).")
                # Droite entrée - saturation : w_in, et non w_target ; Eff est
                # le facteur de contact (Trott & Welch 2000, p. 249).
                self.Eff=(self.T_inlet-self.T_target)/(self.T_inlet-self.T_sat)
                self.FB=1-self.Eff
                self.Outlet.h=self.h_sat+self.FB*(self.Inlet.h-self.h_sat)
                self.Outlet.w=self.w_sat+self.FB*(self.Inlet.w-self.w_sat)
                self.T_Outlet=air_humide_NB.Air3_Tdb(self.Outlet.w/1000, self.Inlet.P, self.Outlet.h)
            #self.Outlet.h=air_humide_NB.Air4_Hs(self.T_target, self.Inlet.P, self.Inlet.w/1000)
            #self.Outlet.w=self.Inlet.w
            # print('CAS 3')
            
        # '''Cas où l'w de l'air à traiter est inférieure à l'HA_sat à la surface de la Coil'''
        #         ''' Avec refroidissement sensible sans déshu '''
        elif self.Inlet.w<=self.w_sat and self.T_inlet>=self.T_target:
            if self.bypass_model=='legacy':
                self.Eff=(self.T_sat-self.T_target)/(self.T_inlet-self.T_sat)
            else:
                # facteur de contact, comme CoolingCoil_Expert et CoolingCoil_Tc
                self.Eff=((self.T_inlet-self.T_target)/(self.T_inlet-self.T_sat)
                          if self.T_inlet>self.T_sat else 0.0)
                if self.T_target<self.T_sat:
                    warnings.warn(
                        f"CoolingCoil : T_target = {self.T_target} °C est sous la "
                        f"température de surface T_sat = {self.T_sat} °C ; la sortie "
                        f"est imposée à T_target, ce qu'aucune batterie à cette "
                        f"surface ne peut faire.", RuntimeWarning, stacklevel=2)
            self.FB=1-self.Eff
            self.Outlet.h=air_humide_NB.Air4_Hs(self.T_target, self.Inlet.P, self.Inlet.w/1000)
            self.Outlet.w=self.Inlet.w
            self.T_Outlet=self.T_target
            #print('CAS 4')
            
            ''' sans aucune action de la Coil froide (Pas de traitement à faire) '''
        else:
            self.Outlet.h=self.Inlet.h
            self.Outlet.w=self.Inlet.w
            self.Eff=0
            self.FB=1-self.Eff
            self.T_Outlet=self.T_inlet
            # print('CAS 5') 
        
        
        
        
        self.Outlet.P=self.Inlet.P-self.P_drop
        #self.F_dry=(self.Inlet.F)/air_humide_NB.Air3_Vs(self.Inlet.w/1000,self.Inlet.P,self.Inlet.h) #[m3/s] / [m3/kg air sec]  = [kg air sec/s]
        self.F_dry=(self.Inlet.F)/(1+(self.Inlet.w/1000))
        #print("self.F_dry=",self.F_dry)
        self.Q_th=(self.Outlet.h-self.Inlet.h)*self.F_dry       
        #self.Outlet.F=self.F_dry*air_humide_NB.Air3_Vs(self.Outlet.w/1000,self.Outlet.P,self.Outlet.h) #[kg air sec/s] * [m3/kg air sec] =[m3/s]
        self.Outlet.F=self.F_dry*(1+(self.Outlet.w/1000))
        #print("self.Inlet.F=",self.Inlet.F)
        #print("self.Outlet.F=",self.Outlet.F)
        self.Outlet.F_dry=self.F_dry

        self.df = pd.DataFrame({'CoolingCoil': [
                round(self.Outlet.T, 1), round(self.Outlet.RH, 1),
                round(self.Outlet.F, 3), round(self.Outlet.F_dry, 3),
                round(self.Outlet.P, 1), round(self.Outlet.h, 1),
                round(self.Outlet.w, 3), round(self.Q_th, 1),
                round(self.Eff, 3), round(self.FB, 3)]},
                index=['Outlet.T (C)', 'Outlet.RH (%)', 'Outlet.F (kg/s)',
                'Outlet.F_dry (kg/s)', 'Outlet.P (Pa)', 'Outlet.h (kJ/kg)',
                'Outlet.w (g/kgdry)', 'Q_th (kW)', 'Eff', 'FB'])
