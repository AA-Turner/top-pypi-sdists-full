# Modèle de l'échangeur
from AHU.AirPort.AirPort import AirPort
from AHU.air_humide import air_humide
import pandas as pd

class Object:
    """Récupérateur à plaques air/air, sensible : efficacité en température
    rapportée au plus petit débit d'air sec, plafonnée en hiver par la
    consigne ``T_target`` ; bilan d'enthalpie côté air extrait.

    VALIDATION
    ----------
    ASHRAE HVAC Systems and Equipment (SI) 2008, ch. 25
    (``ashrae_hvac_systems_equipment_2008``) :

    * Example 4 p. 25.18 (hiver, sensible seul) : air neuf -18 °C / 60 %,
      air extrait 23 °C / 10 %, 6 kg/s chacun, efficacité 60 % -> air neuf
      6,60 °C pour 6,7, air rejeté -1,54 °C pour -1,7, q 148,6 kW pour 148 ;
    * Example 5 p. 25.18-25.19 (hiver, condensation côté air extrait) : air
      neuf -10 °C / 50 %, 6,03 kg/s ; air extrait 23 °C / 28 %, 6,0 kg/s ;
      efficacité 70 % -> q 139,6 kW pour 139, condensation détectée (sortie
      saturée), t4 1,61 °C pour 1,4, h4 12,25 kJ/kg pour 12,83, w4 4,24 g/kg
      pour 4,4 (h3 35,5 calculé contre 36 lu sur le diagramme) ;
    * Example 9 p. 25.22 (été), par AirRecoveryAHU : air réchauffé 25,23 °C
      pour 25,1.

    Écarts : le livre prend cp = 1 kJ/(kg·K) et lit le diagramme, la classe
    intègre l'enthalpie de l'air humide (écarts de 0,1 à 0,2 K). Écart
    DOCUMENTÉ, NON CORRIGÉ : la branche « été » garde w constant côté air
    neuf, si bien qu'un air prérefroidi sous son point de rosée sort
    sursaturé (Example 9 : HR 121,7 %). Test :
    test/AHU/test_heat_plate_exchanger_ashrae_2008_ch25.py ; scène
    PyqtSimulator « Récupérateur à plaques (ASHRAE HVAC 2008 ch. 25 ex. 4) ».

    VALIDATION de la branche « été » (test/Reference/test_vb178_ventilation_jayamaha.py, 25/12/2026,
    VB178) : L. Jayamaha, Energy-Efficient Building Systems, McGraw-Hill, 2007, Example 6.7 p. 180
    (``jayamaha_2007``), 1,2 m3/s d'air neuf à 30 °C, air repris à 23 °C, efficacité sensible 75 % :
    24,75 °C retrouvés exactement ; 7,75 kW pour 7,8 imprimés (produit du livre : 7,76) avec 1,2 kg/m3
    et 10 g/kg ; 7,61 kW en air sec (−2 %, le coefficient 1,232 kJ/m3.K du livre est celui d'un air
    humide). Tolérance : 1 %.

    CORRECTION DU 23/12/2026 (VB31) : ``calculate()`` ne modifie plus l'entrée
    ``T_efficiency`` ; l'efficacité réellement appliquée est publiée dans
    ``T_efficiency_applied`` (0 sans échange) et dans ``df``.
    """
    INTERFACE = {'titre': 'Récupérateur à plaques', 'entrees': ['Inlet1', 'Inlet2'], 'sorties': ['Outlet1', 'Outlet2'], 'parametres': [{'k': 'T_efficiency', 'l': 'Efficacité en température', 'u': '%', 'defaut': 80}, {'k': 'T_efficiency_target', 'l': 'Efficacité visée (au lieu de la valeur fixe)', 'u': '%', 'defaut': None}, {'k': 'T_target', 'l': 'Température de soufflage visée', 'u': '°C', 'defaut': 16}], 'choix': [], 'resultats': [{'k': 'T_efficiency_applied', 'l': 'Efficacité appliquée (réduite si T_target limite l’échange)', 'u': '%'}, {'k': 'heat_transfer', 'l': 'Puissance récupérée', 'u': 'kW'}, {'k': 'h_efficiency', 'l': 'Efficacité enthalpique', 'u': ''}, {'k': 'T1o', 'l': 'Température de l’air neuf en sortie', 'u': '°C'}]}

    def __init__(self):
        # Initialisation des ports d'entrée et de sortie
        self.id=2 #identifiant de l'objet
        self.Inlet1 = AirPort()  # Air frais entrant
        self.Outlet1 = AirPort()  # Air frais sortant
        self.Inlet2 = AirPort()  # Air extrait entrant
        self.Outlet2 = AirPort()  # Air extrait sortant

        # Paramètres de l'échangeur
        self.h_efficiency = None  # Efficacité enthalpique (calculée)
        self.T_efficiency = 80    # Efficacité en température (%)
        self.T_efficiency_applied=None  # Efficacité appliquée par le dernier calcul (%)
        self.T_efficiency_target=None
        self.T_target=16

        self.heat_transfer = None  # Transfert de chaleur (kW) : h en kJ/kg × F_dry en kg/s
        self.T1o = None  # Température de sortie de l'air frais (°C)
        self.df=None
        self.F_dry_min=None

    def calculate(self):
        # Détermination du débit massique minimum
        self.F_dry_min = min(self.Inlet1.F_dry, self.Inlet2.F_dry)
        self.T_efficiency_applied = self.T_efficiency
        
        # Cas hivernal : l'air extrait est plus chaud que l'air extérieur
        if (self.Inlet2.T >= self.Inlet1.T and self.Inlet1.T<=self.T_target):
            if self.Inlet2.T == self.Inlet1.T:            # mêmes températures : rien à échanger (division par zéro avant)
                self.T_efficiency_target=0.0
            else:
                self.T_efficiency_target=100*self.Inlet1.F_dry*(self.T_target-self.Inlet1.T)/(self.F_dry_min*(self.Inlet2.T - self.Inlet1.T))
            
            if self.T_efficiency>self.T_efficiency_target:
                self.T_efficiency_applied=max(self.T_efficiency_target,0)
            


            # Calcul de la température de sortie de l'air frais
            self.T1o = self.Inlet1.T + (self.F_dry_min*(self.T_efficiency_applied / 100) * (self.Inlet2.T - self.Inlet1.T))/self.Inlet1.F_dry
          

            # Calcul de l'enthalpie de sortie de l'air frais
            self.Outlet1.h = air_humide.Air_h(T_db=self.T1o, w=self.Inlet1.w)
            self.Outlet1.w = self.Inlet1.w  # L'humidité absolue reste constante

            # Calcul du transfert de chaleur
            self.heat_transfer = (self.Outlet1.h - self.Inlet1.h) * self.Inlet1.F_dry

            # Calcul de l'efficacité enthalpique
            self.h_efficiency = 100 * self.Inlet1.F_dry * (self.Outlet1.h - self.Inlet1.h) / (self.F_dry_min * (self.Inlet2.h - self.Inlet1.h))

            # Calcul des propriétés de sortie de l'air extrait
            self.Outlet2.h = -(self.heat_transfer / self.Inlet2.F_dry) + self.Inlet2.h
            
            # Calcul de la température de rosée avant condensation
            self.Tdp_dry = air_humide.Air_T_dp(w=self.Inlet2.w)
       
            
            # Calcul de la température de rosée selon l'enthalpie de sortie d'air vicié
            self.Tdp_wet = air_humide.Air_T_dp(h=self.Outlet2.h)
 
            
            # Vérification de la condensation
            if self.Tdp_wet <= self.Tdp_dry:
                self.Outlet2.w = air_humide.Air_w(h=self.Outlet2.h, RH=100)
            else:
                self.Outlet2.w = self.Inlet2.w

        elif (self.Inlet2.T >= self.Inlet1.T and self.Inlet1.T>self.T_target):
            self.T_efficiency_applied = 0.0
            self.Outlet1.h = self.Inlet1.h # ne rien échanger
            self.Outlet1.w = self.Inlet1.w  
            # rien n'est échangé : ne pas garder la puissance ni l'air rejeté du calcul précédent (23/12/2026)
            self.T1o, self.heat_transfer, self.h_efficiency = self.Inlet1.T, 0.0, 0.0
            self.Outlet2.h, self.Outlet2.w = self.Inlet2.h, self.Inlet2.w

        # Cas estival : l'air extérieur est plus chaud que l'air extrait
        elif (self.Inlet2.T < self.Inlet1.T):
            self.T1o = self.Inlet1.T - (self.F_dry_min*(self.T_efficiency / 100) * (self.Inlet1.T-self.Inlet2.T))/self.Inlet1.F_dry
            # Calcul de l'enthalpie de sortie de l'air frais
            self.Outlet1.h = air_humide.Air_h(T_db=self.T1o, w=self.Inlet1.w)
            self.Outlet1.w = self.Inlet1.w  # L'humidité absolue reste constante

            # Calcul du transfert de chaleur
            self.heat_transfer = (self.Outlet1.h - self.Inlet1.h) * self.Inlet1.F_dry

            # Calcul de l'efficacité enthalpique
            self.h_efficiency = 100 * self.Inlet1.F_dry * (self.Outlet1.h - self.Inlet1.h) / (self.F_dry_min * (self.Inlet2.h - self.Inlet1.h))

            # Calcul des propriétés de sortie de l'air extrait
            self.Outlet2.h = -(self.heat_transfer / self.Inlet2.F_dry) + self.Inlet2.h
            self.Outlet2.w=self.Inlet2.w

        else:
            # Calcul de l'enthalpie de sortie de l'air frais
            pass
   
        # Conservation du débit massique et de l'humidité absolue
        self.Outlet1.F_dry = self.Inlet1.F_dry
        self.Outlet1.w = self.Inlet1.w
        self.Outlet2.F_dry = self.Inlet2.F_dry

        self.Outlet1.update_properties()
        self.Outlet2.update_properties()

        data = {
            'ID': [self.id],  # Identifiant de l'objet

            'Heat recovery (kW)': [self.heat_transfer],
            'sefficacité échangeur T_efficiency (%)': [self.T_efficiency_applied],
            'rendement thermique (rapport des enthalpies) h_efficiency (%)': [self.h_efficiency],

            'self.Inlet1.T (C)': [self.Inlet1.T],  # Température de l'air
            'self.Outlet1.T (C)': [self.Outlet1.T],  # Température de l'air
            'self.Inlet2.T (C)': [self.Inlet2.T],  # Température de l'air
            'self.Outlet2.T (C)': [self.Outlet2.T],  # Température de l'air

            'self.Inlet1.RH (%)': [self.Inlet1.RH],  # Humidité relative
            'self.Outlet1.RH (%)': [self.Outlet1.RH],  # Humidité relative
            'self.Inlet2.RH (%)': [self.Inlet2.RH],  # Humidité relative
            'self.Outlet2.RH (%)': [self.Outlet2.RH],  # Humidité relative


            'self.Inlet1.F (kg/s)': [self.Inlet1.F],  # Débit d'air en kg/s
            'self.Inlet1.F_dry (kg/s)': [self.Inlet1.F_dry],  # Débit d'air sec en kg/s
            'self.Outlet1.F (kg/s)': [self.Outlet1.F],  # Débit d'air en kg/s
            'self.Outlet1.F_dry (kg/s)': [self.Outlet1.F_dry],  # Débit d'air sec en kg/s
            'self.Inlet2.F (kg/s)': [self.Inlet2.F],  # Débit d'air en kg/s
            'self.Inlet2.F_dry (kg/s)': [self.Inlet2.F_dry],  # Débit d'air sec en kg/s
            'self.Outlet2.F (kg/s)': [self.Outlet2.F],  # Débit d'air en kg/s
            'self.Outlet2.F_dry (kg/s)': [self.Outlet2.F_dry],  # Débit d'air sec en kg/s

            'self.Inlet1.P (Pa)': [self.Inlet1.P],  # Pression de l'air
            'self.Outlet1.P (Pa)': [self.Outlet1.P],  # Pression de l'air
            'self.Inlet2.P (Pa)': [self.Inlet2.P],  # Pression de l'air
            'self.Outlet2.P (Pa)': [self.Outlet2.P],  # Pression de l'air

            'self.Inlet1.h (kJ/kg)': [self.Inlet1.h],  # Enthalpie spécifique
            'self.Outlet1.h (kJ/kg)': [self.Outlet1.h],  # Enthalpie spécifique
            'self.Inlet2.h (kJ/kg)': [self.Inlet2.h],  # Enthalpie spécifique
            'self.Outlet2.h (kJ/kg)': [self.Outlet2.h],  # Enthalpie spécifique

            'self.Inlet1.w (gH2O/kgdry)': [self.Inlet1.w],  # Humidité absolue
            'self.Outlet1.w (gH2O/kgdry)': [self.Outlet1.w],  # Humidité absolue
            'self.Inlet2.w (gH2O/kgdry)': [self.Inlet2.w],  # Humidité absolue
           'self.Outlet2.w (gH2O/kgdry)': [self.Outlet2.w],  # Humidité absolue


            'self.Inlet1.Pv_sat (Pa)': [self.Inlet1.Pv_sat],  # Pression de vapeur saturante
            'self.Outlet1.Pv_sat (Pa)': [self.Outlet1.Pv_sat],  # Pression de vapeur saturante
            'self.Inlet2.Pv_sat (Pa)': [self.Inlet2.Pv_sat],  # Pression de vapeur saturante
            'self.Outlet2.Pv_sat (Pa)': [self.Outlet2.Pv_sat],  # Pression de vapeur saturante
        }

        # Convertir les données en DataFrame et transposer pour avoir les paramètres en lignes
        self.df = pd.DataFrame(data).T
       