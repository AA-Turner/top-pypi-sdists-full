from AHU.air_humide import air_humide
import pandas as pd


from AHU.AirPort.AirPort import AirPort

class Object:
    """Batterie froide sensible (sèche) à température de sortie imposée.

    Bilan d'enthalpie sur l'air sec à humidité absolue constante :
    ``Q_th = F_dry × (h(To_target, w) − h_in)`` en kW (négatif en froid).
    La classe ne dimensionne pas la batterie (surface, rangs, perte de charge).

    VALIDATION
    ----------
    * ASHRAE Handbook -- HVAC Systems and Equipment 2008 SI
      (`ashrae_hvac_systems_equipment_2008`), ch. 22, **Example 1 p. 22.8**,
      éq. (2a)-(2b) : air standard 4,2 m³/s (ρ = 1,20 kg/m³) refroidi de
      29,5 à 24 °C sans déshumidification, q_td publié = 27 700 W.
      La classe rend 27,89 kW : **+0,6 %**, exactement le rapport des cp
      (1,006 pour l'air sec contre 1,0 arrondi dans l'exemple). Écart déclaré,
      non corrigé. Test : ``test/AHU/test_coolingcoil_sensible_ashrae_se2008_ch22_exemple1.py``
      (4 tests). Scène PyqtSimulator : « 4 - Composants et utilites / Batterie froide seche (ASHRAE 2008 ch. 22 ex. 1) » (exemple par défaut), vérifiée par
      ``test/PyqtSimulator/test_scenes_validation_publications.py``.
    """

    INTERFACE = {
        'titre': 'Batterie froide sensible (sans condensation)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'To_target', 'l': "Consigne de température de sortie d'air", 'u': '°C', 'defaut': 20},
        ],
        'choix': [],
        'resultats': [
            {'k': 'Q_th', 'l': 'Puissance thermique (négative en refroidissement)', 'u': 'kW'},
            {'k': 'T_in', 'l': "Température d'air à l'entrée", 'u': '°C'},
            {'k': 'ho', 'l': "Enthalpie de l'air en sortie", 'u': 'kJ/kg air sec'},
            {'k': 'RH_out', 'l': 'Humidité relative en sortie', 'u': '%'},
            {'k': 'F_dry', 'l': "Débit d'air sec", 'u': 'kg/s'},
        ],
    }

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
        self.df = None
        
      
        
    def calculate(self):
        
          #connecteur  
        self.Outlet.P=self.Inlet.P-self.P_drop
      
        self.wi=self.Inlet.w
        self.P=self.Inlet.P
        self.hi=self.Inlet.h
        self.F=self.Inlet.F
        
        self.T_in=air_humide.Air_T_db(h=self.hi,w=self.wi)
        

        self.ho=air_humide.Air_h(T_db=self.To_target,w=self.wi)
          #  print("ho=",self.ho)
        self.F_dry=(self.F)/(1+(self.wi/1000))
        self.Q_th=(self.ho-self.hi)*self.F_dry
          # print("self.Q_th=",self.Q_th)
        self.RH_out=air_humide.Air_RH(Pv_sat=air_humide.Air_Pv_sat(self.To_target),w=self.wi,P=self.Outlet.P) #parametrer la pression
          # print("self.RH_out=",self.RH_out)
        
       
            
            
            

        
        #connecteur   
      
          
        self.Outlet.w=self.Inlet.w
        
        self.Outlet.h=self.ho
        self.Outlet.F=self.Inlet.F #à corriger
        self.Outlet.F_dry=self.F_dry

        self.df = pd.DataFrame({'CoolingCoil_Sensible': [
                round(self.T_in, 1), round(self.To_target, 1),
                round(self.Outlet.F, 3), round(self.F_dry, 3),
                round(self.Outlet.P, 1), round(self.ho, 1),
                round(self.Outlet.w, 3), round(self.Q_th, 1),
                round(self.RH_out, 1)]},
                index=['T_in (C)', 'To_target (C)', 'Outlet.F (kg/s)',
                'F_dry (kg/s)', 'Outlet.P (Pa)', 'ho (kJ/kg)',
                'Outlet.w (g/kgdry)', 'Q_th (kW)', 'RH_out (%)'])

