from AHU.air_humide import air_humide
from AHU.AirPort.AirPort import AirPort
import pandas as pd


class Object:
    """Mélange adiabatique de deux flux d'air humide (bilans d'air sec, d'eau
    et d'enthalpie ; pression de sortie = la plus faible des entrées).

    VALIDATION
    ----------
    ASHRAE Handbook Fundamentals (SI) 2021, ch. 1, éq. (44) et Example 4
    p. 1.14 (``ashrae_fundamentals_2021``) : 2 m3/s d'air neuf à 4 °C / 2 °C
    humide mélangés à 6,25 m3/s d'air recyclé à 25 °C / 50 % HR :

    * débits d'air sec 2,527 / 7,269 kg/s pour 2,535 / 7,284 (-0,3 %, volumes
      d'air humide de FreshAir contre volume massique de l'air sec), rapport
      0,742 retrouvé ;
    * règle des bras de levier de l'éq. (44) vérifiée sur h et W à 1e-12 ;
    * mélange 19,63 °C pour 19,5 (+0,13 K) et bulbe humide 14,56 °C pour
      14,6, valeurs publiées lues « à la règle » sur le diagramme n° 1.

    Test : test/AHU/test_airmix_ashrae_2021_ex4.py ; scène PyqtSimulator
    existante « Air humide - melange adiabatique (ASHRAE 2021 ex. 4) » (le
    nœud 230 applique les mêmes formules en ligne, sans passer par la classe).

    VALIDATION (test/Reference/test_vb178_melange_batterie_trott.py, 25/12/2026, VB178)
    A. R. Trott et T. Welch, Refrigeration and Air-Conditioning, 3e éd., Butterworth-Heinemann, 2000,
    Example 24.3 p. 242-243 (``trott_welch_2000``) : 20 kg/s d'air repris à 21 °C et 50 % de saturation
    (degré de saturation) mélangés à 3 kg/s d'air neuf à 28 °C sec et 20 °C humide : 21,92 °C pour 21,9
    (22 lus sur le diagramme), 8,29 g/kg pour 8,3, 49,96 % de saturation pour 49. Tolérances : 0,05 K,
    0,05 g/kg, 1,5 point.
    ERREUR DU LIVRE p. 243 : l'enthalpie de l'air repris est écrite 41,8 kJ/kg au lieu de 41,08 (valeur de
    l'Example 24.4 p. 244 pour le même état ; 41,01 calculé) ; le mélange est imprimé à 43,7 kJ/kg, la
    classe rend 43,11 et la valeur corrigée du livre est 43,1.
    """
    INTERFACE = {'titre': 'Caisson de mélange', 'entrees': ['Inlet1', 'Inlet2'], 'sorties': ['Outlet'], 'parametres': [], 'choix': [], 'resultats': [{'k': 'F_dry', 'l': 'Débit d’air sec mélangé', 'u': 'kg/s'}, {'k': 'F_dry1', 'l': 'Débit d’air sec voie 1', 'u': 'kg/s'}, {'k': 'F_dry2', 'l': 'Débit d’air sec voie 2', 'u': 'kg/s'}]}

    def __init__(self):
        
        self.Inlet1=AirPort() 
        self.Inlet2=AirPort() 
        self.Outlet=AirPort()
        self.id=1
        
        self.F_dry=None
        self.F_dry1=None
        self.F_dry2=None
        self.df = None  # DataFrame pour afficher les résultats
        
        
    def calculate(self):
        
        if (self.Inlet1.F is not None and self.Inlet1.w is not None):
            self.F_dry1=self.Inlet1.F/(1+self.Inlet1.w/1000)
        
        if (self.Inlet2.F is not None and self.Inlet2.w is not None):
            self.F_dry2=self.Inlet2.F/(1+self.Inlet2.w/1000)

        #connecteur   
      
    
        #Calcul le poid d'eau du mélange si les deux flux sont connus
        if (self.F_dry1 is not None and self.F_dry2 is not None):
            self.Outlet.w=(self.Inlet1.w*self.F_dry1+self.Inlet2.w*self.F_dry2)/(self.F_dry1+self.F_dry2)
            self.Outlet.h=(self.Inlet1.h*self.F_dry1+self.Inlet2.h*self.F_dry2)/(self.F_dry1+self.F_dry2)
            self.Outlet.F=self.Inlet1.F+self.Inlet2.F 

        if (self.F_dry1 is None and self.F_dry2 is not None):
            self.Outlet.w=(self.Inlet2.w*self.F_dry2)/(self.F_dry2)
            self.Outlet.h=(self.Inlet2.h*self.F_dry2)/(self.F_dry2)
            self.Outlet.F=self.Inlet2.F 
        
        if (self.F_dry1 is not None and self.F_dry2 is None):
            self.Outlet.w=(self.Inlet1.w*self.F_dry1)/(self.F_dry1)
            self.Outlet.h=(self.Inlet1.h*self.F_dry1)/(self.F_dry1)
            self.Outlet.F=self.Inlet1.F

        
        
        self.Outlet.P=min(self.Inlet1.P,self.Inlet2.P)
        
        
        #self.T_outlet=air_humide_NB.Air3_Tdb(self.Outlet.w/1000,self.Outlet.P,self.Outlet.h)
        
        self.F_dry=(self.Outlet.F)/(1+self.Outlet.w/1000)
        self.Outlet.F_dry=self.F_dry
    
        data = {
            'ID': [self.id],  # Identifiant de l'objet
            'self.Outlet.T (C)': [self.Outlet.T],  # Température de l'air
            'self.Outlet.RH (%)': [self.Outlet.RH],  # Humidité relative
            'self.Outlet.F (kg/s)': [self.Outlet.F],  # Débit d'air en kg/s
            'self.Outlet.F_dry (kg/s)': [self.Outlet.F_dry],  # Débit d'air sec en kg/s
            'self.Outlet.P (Pa)': [self.Outlet.P],  # Pression de l'air
            'self.Outlet.h (kJ/kg)': [self.Outlet.h],  # Enthalpie spécifique
            'self.Outlet.w (g/kgdry)': [self.Outlet.w],  # Humidité absolue
            'self.Outlet.Pv_sat (Pa)': [self.Outlet.Pv_sat],  # Pression de vapeur saturante
        }

        # Convertir les données en DataFrame et transposer pour avoir les paramètres en lignes
        self.df = pd.DataFrame(data).T



