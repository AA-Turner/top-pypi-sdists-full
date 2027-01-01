# Importation des modules nécessaires
from AHU.air_humide import air_humide
from AHU.air_humide import air_humide_NB
from AHU.AirPort.AirPort import AirPort
import pandas as pd

class Object:
    """
    Classe représentant une unité de traitement d'air avec des propriétés thermodynamiques
    et des calculs associés à l'air humide. Elle calcule les propriétés de l'air en fonction
    de la température, de l'humidité relative, du débit d'air et de la pression.

    VALIDATION
    ----------
    ASHRAE Handbook Fundamentals (SI) 2021, ch. 1 Psychrometrics, p. 1.12
    (``ashrae_fundamentals_2021``), valeurs lues sur le diagramme n° 1 :

    * Example 2 : air saturé à 2 °C, 10 m3/s -> publiés W 4,38 g/kg,
      h 13,0 kJ/kg, v 0,785 m3/kg, débit d'air sec 12,74 kg/s ; classe
      W 4,364 (-0,4 %), h 12,94 (-0,4 %), débit d'air sec 12,713 (-0,2 %) ;
    * Example 3 : 30 °C, 50 % HR, 5 m3/s -> publiés W 13,3, h 64,3,
      v 0,877 ; classe W 13,311 (+0,1 %), h 64,21 (-0,1 %), v 0,879 (+0,2 %).

    Écarts de l'ordre de la lecture du diagramme. Test :
    test/AHU/test_freshair_ashrae_2021_ex2_ex3.py ; scène PyqtSimulator
    « Air neuf (ASHRAE Fundamentals 2021 ch. 1 ex. 2 et 3) ».

    Moran et al. 2003, § 10.5.2, Example 10.2 (``moran_2003``, p. 330-332 du PDF) : 150 m3/min à
    10 °C et 80 % sous **1 bar**, chauffés à 30 °C -> publiés 182,9 kg/min d'air
    sec, 0,00616 kg/kg, 3717 kJ/min, 23,1 % de sortie. Test :
    test/AHU/test_freshair_pression_et_recalcul.py ; scène « Air chauffe dans
    une gaine (Moran 2003 ex. 10.2) ».

    PRESSION ET RECALCUL
    --------------------
    La pression se donne par ``P`` ou par ``Inlet.P`` ; deux valeurs saisies et
    différentes sont refusées. Le port d'entrée reçoit une copie du résultat
    (F, w, h, P) : au calcul suivant, seule une valeur que l'utilisateur ou
    ``Air_connect`` y a changée est lue comme une donnée. Jusqu'à la version
    202612230430, ``P`` n'était jamais lu et le débit massique du premier calcul
    était repris à tous les suivants.
    """
    
    INTERFACE = {'titre': 'Air neuf (source d’air humide)', 'entrees': [], 'sorties': ['Outlet'], 'parametres': [{'k': 'T', 'l': 'Température', 'u': '°C', 'defaut': 15}, {'k': 'RH', 'l': 'Humidité relative', 'u': '%', 'defaut': 100}, {'k': 'F', 'l': 'Débit massique', 'u': 'kg/s', 'defaut': None}, {'k': 'F_m3h', 'l': 'Débit volumique (au lieu du débit massique)', 'u': 'm3/h', 'defaut': 3000}, {'k': 'P', 'l': 'Pression', 'u': 'Pa', 'defaut': 101325}], 'choix': [], 'resultats': [{'k': 'w', 'l': 'Humidité absolue', 'u': 'g/kg'}, {'k': 'h', 'l': 'Enthalpie spécifique', 'u': 'J/kg'}, {'k': 'T_hum', 'l': 'Température humide', 'u': '°C'}, {'k': 'F_dry', 'l': 'Débit d’air sec', 'u': 'kg/s'}]}

    RH_TOLERANCE = 0.05   # points d'HR : arrondis d'un air saturé relu sur un port

    def __init__(self):
        """
        Initialisation de l'objet. Définit les propriétés de l'air et initialise les objets
        AirPort pour l'entrée et la sortie de l'air.
        """
        self.Inlet = AirPort()  # Port d'entrée de l'air
        self.Outlet = AirPort()  # Port de sortie de l'air
        self.id = 1  # Identifiant de l'objet
        self.T = None  # Température de l'air (Celsius)
        self.RH = None  # Humidité relative de l'air (%)
        self.F = None  # Débit massique d'air (kg/s)
        self.Pv_sat = 0  # Pression de vapeur saturante (Pa)
        self.w = 0  # Humidité absolue de l'air (kg/kg)
        self.T_hum = 0  # Température humide (C)
        self.h = 0  # Enthalpie spécifique (J/kg)
        self.P = 101325  # Pression de l'air (Pa) - valeur standard à la mer
        self.F_m3h = None  # Débit volumique en m3/h (air humide)
        self.F_dry = None  # Débit d'air sec (kg/s)
        self.df = None  # DataFrame pour afficher les résultats
        # Ce que calculate() a lui-même écrit sur Inlet : une valeur retrouvée telle quelle n'est pas une donnée.
        self._ecrit = {'P': self.Inlet.P, 'F': None, 'F_dry': None}
        self._P_appliquee = self.P

    def _donne_sur_le_port(self, nom):
        """Vrai si ``Inlet.<nom>`` a été renseigné de l'extérieur depuis le dernier calcul."""
        valeur = getattr(self.Inlet, nom)
        return valeur is not None and valeur != self._ecrit[nom]

    def _resoudre_pression(self):
        """Pression de calcul : celle du port si elle y a été donnée, sinon ``P`` ; refuse deux saisies contraires."""
        port = self._donne_sur_le_port('P')
        saisie = self.P is not None and self.P != self._P_appliquee
        if port and saisie and self.P != self.Inlet.P:
            raise ValueError(
                f"FreshAir : deux pressions différentes données, P = {self.P} Pa et Inlet.P = {self.Inlet.P} Pa. "
                f"N'en donner qu'une.")
        if port or self.P is None:
            self.P = self.Inlet.P
        self.Inlet.P = self.P
        self._ecrit['P'] = self._P_appliquee = self.P

    def calculate(self):
        """
        Effectue les calculs thermodynamiques sur l'air humide. Calcule l'humidité absolue,
        l'enthalpie, le débit d'air sec et met à jour les propriétés d'entrée et de sortie.
        """
        
        self._resoudre_pression()
        if self.RH is not None and not 0.0 <= self.RH <= 100.0 + self.RH_TOLERANCE:
            raise ValueError(f"FreshAir : humidité relative RH = {self.RH} % hors de 0-100 %.")
        
        # Cas où T et RH sont définis
        if self.T is not None and self.RH is not None:
            #print(f"Calcul avec T={self.T}°C, RH={self.RH}%")  # Affichage des valeurs d'entrée
            # Calcul de la pression de vapeur saturante à partir de la température
            self.Pv_sat = air_humide.Air_Pv_sat(self.T)
            # Calcul de l'humidité absolue en fonction de la pression de vapeur saturante, de l'humidité relative et de la pression
            self.w = air_humide.Air_w(Pv_sat=self.Pv_sat, RH=self.RH, P=self.P)
            # Calcul de l'enthalpie spécifique de l'air humide à partir de la température et de l'humidité absolue
            self.h = air_humide.Air_h(T_db=self.T, w=self.w)
            # Mise à jour de l'humidité absolue et de l'enthalpie à l'entrée
            self.Inlet.w = self.w
            self.Inlet.h = self.h

            # Si un débit volumique est fourni, on le convertit en débit massique (kg/s)
            if self.F_m3h is not None:
                self.F = self.F_m3h * air_humide.Air_rho_hum(self.T, self.RH, self.P) / 3600  # Conversion m3/h à kg/s
        
        # Cas où seulement le débit d'air est disponible
        if self._donne_sur_le_port('F'):
            self.F = self.Inlet.F
        
        if self.F is None:
            raise ValueError("FreshAir : aucun débit donné (F en kg/s, ou F_m3h en m3/h avec T et RH).")

        # Si le débit massique est disponible, on l'affecte à l'entrée
        if self.F is not None:
            self.Inlet.F = self.F
        if not self._donne_sur_le_port('F_dry'):
            self.Inlet.F_dry = None
        
        # Mise à jour de l'enthalpie et de l'humidité absolue à partir des valeurs de l'entrée
        if self.Inlet.h is not None:
            self.h = self.Inlet.h
        if self.Inlet.w is not None:
            self.w = self.Inlet.w
        
        # Calcul du débit d'air sec en fonction de l'air humide et de l'humidité absolue
        self.F_dry = self.F / (1 + (self.w / 1000))
        if self.Inlet.F_dry is None:
            self.Inlet.F_dry=self.F_dry
        self.Outlet.F_dry=self.F_dry
        self._ecrit['F'], self._ecrit['F_dry'] = self.Inlet.F, self.Inlet.F_dry
        # Mise à jour des propriétés de l'air à la sortie en fonction de l'entrée
        self.Outlet.w = self.Inlet.w
        self.Outlet.P = self.Inlet.P
        self.Outlet.h = self.Inlet.h
        self.Outlet.F = self.Inlet.F

        # **Forcer la mise à jour des propriétés des ports (Inlet et Outlet)**
        self.Inlet.update_properties()  # Mise à jour forcée de l'entrée
        self.Outlet.update_properties()  # Mise à jour forcée de la sortie

        # Préparation des données pour créer un DataFrame et afficher les résultats
        self.df = pd.DataFrame({'FreshAir': [
                self.id, round(self.Outlet.T, 1), round(self.Outlet.RH, 1), 
                round(self.Outlet.F, 3), round(self.Outlet.F_dry, 3), 
                round(self.Outlet.P, 1), round(self.Outlet.P / 100000, 1), 
                round(self.Outlet.h, 1), round(self.Outlet.w, 3), 
                round(self.Outlet.Pv_sat, 1)], },
                      index = ['ID', 'Outlet.T (C)', 'Outlet.RH (%)', 'Outlet.F (kg/s)', 
                'Outlet.F_dry (kg/s)', 'Outlet.P (Pa)', 'Outlet.P/10^5 (bar)', 
                'Outlet.h (kJ/kg)', 'Outlet.w (g/kgdry)', 'Outlet.Pv_sat (Pa)'])


