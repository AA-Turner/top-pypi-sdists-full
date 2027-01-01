# Modèle de l'échangeur
from AHU.AirPort.AirPort import AirPort
from AHU.air_humide import air_humide
import warnings

import pandas as pd

class Object:
    """Roue de récupération enthalpique : UNE efficacité ``T_efficiency``
    appliquée à la fois à la température et à l'enthalpie (efficacités
    sensible et totale égales), rapportée au plus petit débit d'air sec,
    plafonnée en hiver par la consigne ``T_target``.

    VALIDATION
    ----------
    ASHRAE HVAC Systems and Equipment (SI) 2008, ch. 25, Example 1
    p. 25.3-25.4 (``ashrae_hvac_systems_equipment_2008``) : air neuf 35 °C /
    20 %, air extrait 24 °C / 50 %, 5,0 kg/s chacun, efficacités sensible et
    latente 50 % (ASHRAE Standard 84) :

    * t2 = 29,50 °C et t4 = 29,48 °C pour 29,5 publiés (éq. 3a/3b) ;
    * chaleur sensible gagnée par l'air extrait 28,04 kW pour 27,5 (+2 %,
      cp = 1 kJ/(kg·K) du livre) ;
    * h4 50,48 kJ/kg pour 50,9 lu sur le diagramme (-0,8 %).

    Écart de l'OUVRAGE, documenté : le livre lit w3 = 0,0088 kg/kg pour
    24 °C / 50 % HR, alors que cet état vaut 9,30 g/kg (CoolProp : 9,34) ;
    son w2 = w4 = 0,00795 et son qL = -10,88 kW en découlent. Avec w3 calculé,
    la classe donne w2 8,14 / w4 8,15 g/kg et un latent de -14,7 kW (le même
    calcul « à la main » de l'éq. 8a donne -14,1 kW). Le livre écrit d'ailleurs
    0,0082 kg/kg à la sortie extraite, page suivante.

    Limite déclarée : une seule efficacité ; les cas à efficacités sensible et
    totale différentes (Example 6 : 0,7 et 0,567) ne sont pas représentables.
    Test : test/AHU/test_thermal_wheel_ashrae_2008_ex1.py ; scène
    PyqtSimulator existante « Roue de recuperation (ASHRAE 2008 ch. 25 ex. 1) ».

    CORRECTION DU 23/12/2026 (VB31) : ``calculate()`` ne modifie plus l'entrée
    ``T_efficiency`` ; l'efficacité réellement appliquée est publiée dans
    ``T_efficiency_applied`` (0 sans échange) et dans ``df``.

    LIMITE SIGNALÉE : ni condensation ni givre dans la roue. Par grand froid et
    air neuf humide, le bilan rend un air rejeté à plus de 100 % d'humidité ;
    un ``RuntimeWarning`` le dit et le texte est gardé dans ``avertissements``.
    """
    INTERFACE = {'titre': 'Roue de récupération', 'entrees': ['Inlet1', 'Inlet2'], 'sorties': ['Outlet1', 'Outlet2'], 'parametres': [{'k': 'T_efficiency', 'l': 'Efficacité en température', 'u': '%', 'defaut': 80}, {'k': 'T_efficiency_target', 'l': 'Efficacité visée (au lieu de la valeur fixe)', 'u': '%', 'defaut': None}, {'k': 'T_target', 'l': 'Température de soufflage visée', 'u': '°C', 'defaut': 16}], 'choix': [], 'resultats': [{'k': 'T_efficiency_applied', 'l': 'Efficacité appliquée (réduite si T_target limite l’échange)', 'u': '%'}, {'k': 'heat_transfer1', 'l': 'Puissance côté air neuf', 'u': 'kW'}, {'k': 'heat_transfer2', 'l': 'Puissance côté air extrait', 'u': 'kW'}, {'k': 'h_efficiency', 'l': 'Efficacité enthalpique', 'u': ''}, {'k': 'T1o', 'l': 'Température de l’air neuf en sortie', 'u': '°C'}, {'k': 'T2o', 'l': 'Température de l’air rejeté', 'u': '°C'}, {'k': 'delta_mw1', 'l': 'Eau gagnée par l’air neuf', 'u': 'g/s'}]}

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
        self.avertissements = []
        self.T_efficiency_target=None
        self.T_target=16

        self.heat_transfer1 = None  # Transfert de chaleur du flux 1 (kW)
        self.heat_transfer2 = None  # Transfert de chaleur du flux 2 (kW)
        self.sensible_heat_transfer1=None
        self.sensible_heat_transfer2=None
        self.T1o = None  # Température de sortie de l'air frais (°C)
        self.T2o = None  # Température de sortie de l'air frais (°C)
        self.df=None
        self.F_dry_min=None

        self.delta_mw1=None #quantité d'eau gagné ou perdu par le flux 1 en g/s
        self.delta_mw2=None #quantité d'eau gagné ou perdu par le flux 2 en g/s



    def _aucun_echange(self):
        """Echangeur transparent : l'air ressort dans l'etat ou il est entre.

        Pose les DEUX cotes (l'ancien code ne posait que `Outlet1`, laissant
        `Outlet2.h`, `Outlet2.w`, `T2o` et l'efficacite a `None`). Reinitialise
        les transferts a zero pour qu'aucune valeur de l'appel precedent ne
        subsiste sur l'objet.

        Aucune ecriture sur stdout, aucun `return` partiel : `calculate()`
        termine ensuite son tronc commun (conservation des debits, mise a jour
        des ports, DataFrame).
        """
        self.T_efficiency_applied = 0.0
        self.Outlet1.h = self.Inlet1.h
        self.Outlet1.w = self.Inlet1.w
        self.Outlet1.F_dry = self.Inlet1.F_dry
        self.Outlet2.h = self.Inlet2.h
        self.Outlet2.w = self.Inlet2.w
        self.Outlet2.F_dry = self.Inlet2.F_dry
        self.T1o = self.Inlet1.T
        self.T2o = self.Inlet2.T
        self.heat_transfer1 = 0.0
        self.heat_transfer2 = 0.0
        self.sensible_heat_transfer1 = 0.0
        self.sensible_heat_transfer2 = 0.0
        self.delta_mw1 = 0.0
        self.delta_mw2 = 0.0
        self.h_efficiency = 0.0
        self.Outlet1.update_properties()
        self.Outlet2.update_properties()
        self._construire_dataframe()

    def calculate(self):
        # Détermination du débit massique minimum
        self.F_dry_min = min(self.Inlet1.F_dry, self.Inlet2.F_dry)
        self.T_efficiency_applied = self.T_efficiency
        self.avertissements = []
      
        
        # Cas hivernal : l'air extrait est plus chaud que l'air extérieur
        if (self.Inlet2.T >= self.Inlet1.T and self.Inlet1.T<=self.T_target):

            # Temperatures egales : aucun echange possible, mais l'ancien code
            # divisait par (T2 - T1) = 0 -> ZeroDivisionError (corrige le
            # 2026-12-05). C'est un cas physiquement NORMAL (air extrait a la
            # meme temperature que l'air neuf), il doit rendre « rien echanger ».
            if self.Inlet2.T == self.Inlet1.T:
                self._aucun_echange()
                return
            self.T_efficiency_target=100*self.Inlet1.F_dry*(self.T_target-self.Inlet1.T)/(self.F_dry_min*(self.Inlet2.T - self.Inlet1.T))
            if self.T_efficiency>self.T_efficiency_target:
                self.T_efficiency_applied=max(self.T_efficiency_target,0)

            # Calcul de la température de sortie de l'air frais
            self.T1o = self.Inlet1.T + (self.F_dry_min*(self.T_efficiency_applied / 100) * (self.Inlet2.T - self.Inlet1.T))/self.Inlet1.F_dry
            # Calcul de l'enthalpie de sortie de l'air 
            

            self.Outlet1.h = self.Inlet1.h + (self.F_dry_min*(self.T_efficiency_applied / 100) * (self.Inlet2.h - self.Inlet1.h))/self.Inlet1.F_dry

            #déduction de l'humidité absolue à la sortie de l'air frai préchauffé
            self.Outlet1.w = air_humide.Air_w(h=self.Outlet1.h,T_db=self.T1o)

            # Calcul du transfert de chaleur de l'air frais
            self.heat_transfer1 = (self.Outlet1.h - self.Inlet1.h) * self.Inlet1.F_dry
            self.sensible_heat_transfer1=(air_humide.Air_h(w=self.Inlet1.w,T_db=self.T1o)-self.Inlet1.h)*self.Inlet1.F_dry


          
            self.heat_transfer2=-self.heat_transfer1
            # Calcul des propriétés de sortie de l'air extrait
            self.Outlet2.h = (self.heat_transfer2 / self.Inlet2.F_dry) + self.Inlet2.h
            
            self.delta_mw1=self.Inlet1.F_dry*(self.Outlet1.w-self.Inlet1.w) #quantité d'eau gagné ou perdu par le flux 1 en g/s
            self.delta_mw2=-self.delta_mw1
            self.Outlet2.w=self.delta_mw2/self.Inlet2.F_dry+self.Inlet2.w #quantité d'eau gagné ou perdu par le flux 2 en g/s
            self.T2o=air_humide.Air_T_db(w=self.Outlet2.w,h=self.Outlet2.h)

            self.sensible_heat_transfer2=(air_humide.Air_h(w=self.Inlet2.w,T_db=self.T2o)-self.Inlet2.h)*self.Inlet2.F_dry
           
            # Calcul de l'efficacité enthalpique
            self.h_efficiency = 100 * self.Inlet1.F_dry * (self.Outlet1.h - self.Inlet1.h) / (self.F_dry_min * (self.Inlet2.h - self.Inlet1.h))

        elif (self.Inlet2.T >= self.Inlet1.T and self.Inlet1.T>self.T_target):
            self._aucun_echange()
            return
        # Cas estival : l'air extérieur est plus chaud que l'air extrait
        elif (self.Inlet2.T < self.Inlet1.T):
            # (ligne `print("été")` retiree le 2026-12-05 : un calcul ne doit
            # rien ecrire sur stdout -- elle polluait toute sortie console et
            # s'affichait en mojibake `├®t├®` des que stdout etait en cp1252.)
            self.T1o = self.Inlet1.T - (self.F_dry_min*(self.T_efficiency / 100) * (self.Inlet1.T-self.Inlet2.T))/self.Inlet1.F_dry
            self.Outlet1.h = self.Inlet1.h - (self.F_dry_min*(self.T_efficiency / 100) * (self.Inlet1.h-self.Inlet2.h))/self.Inlet1.F_dry
            #déduction de l'humidité absolue à la sortie de l'air frai préchauffé
            self.Outlet1.w = air_humide.Air_w(h=self.Outlet1.h,T_db=self.T1o)

            # Calcul du transfert de chaleur de l'air frais
            self.heat_transfer1 = (self.Outlet1.h - self.Inlet1.h) * self.Inlet1.F_dry
            self.sensible_heat_transfer1=(air_humide.Air_h(w=self.Inlet1.w,T_db=self.T1o)-self.Inlet1.h)*self.Inlet1.F_dry


          
            self.heat_transfer2=-self.heat_transfer1
            # Calcul des propriétés de sortie de l'air extrait
            self.Outlet2.h = (self.heat_transfer2 / self.Inlet2.F_dry) + self.Inlet2.h
            
            self.delta_mw1=self.Inlet1.F_dry*(self.Outlet1.w-self.Inlet1.w) #quantité d'eau gagné ou perdu par le flux 1 en g/s
            self.delta_mw2=-self.delta_mw1
            self.Outlet2.w=self.delta_mw2/self.Inlet2.F_dry+self.Inlet2.w #quantité d'eau gagné ou perdu par le flux 2 en g/s
            self.T2o=air_humide.Air_T_db(w=self.Outlet2.w,h=self.Outlet2.h)

            self.sensible_heat_transfer2=(air_humide.Air_h(w=self.Inlet2.w,T_db=self.T2o)-self.Inlet2.h)*self.Inlet2.F_dry
           
            # Calcul de l'efficacité enthalpique
            self.h_efficiency = 100 * self.Inlet1.F_dry * (self.Outlet1.h - self.Inlet1.h) / (self.F_dry_min * (self.Inlet2.h - self.Inlet1.h))


        else:
            # Cas non couvert (ex. temperatures egales dans une branche non
            # prevue) : on echanger RIEN plutot que de laisser toutes les
            # sorties a None -- l'ancien `pass` produisait des DataFrame pleins
            # de None sans le moindre signal (corrige le 2026-12-05).
            self._aucun_echange()
            return
   
        # Conservation du débit massique et de l'humidité absolue
        self.Outlet1.F_dry = self.Inlet1.F_dry
        self.Outlet2.F_dry = self.Inlet2.F_dry
        
        self.Outlet1.update_properties()
        self.Outlet2.update_properties()
        self._signaler_sursaturation()
        self._construire_dataframe()

    def _signaler_sursaturation(self):
        """Avertit si une sortie dépasse la saturation (état impossible : la roue
        condenserait ou givrerait, ce que le modèle ne calcule pas)."""
        for nom, port in (("air rejeté", self.Outlet2), ("air neuf traité", self.Outlet1)):
            if port.RH is not None and port.RH > 100.0 + 0.05:   # RH arrondie par air_humide
                texte = ("Roue de récupération : %s à %.0f %% d'humidité relative "
                         "(%.1f °C) : condensation ou givre dans la roue, non calculés ; "
                         "l'humidité et la puissance latente sont surestimées."
                         % (nom, port.RH, port.T))
                self.avertissements.append(texte)
                warnings.warn(texte, RuntimeWarning, stacklevel=3)

    def _construire_dataframe(self):
        """Tableau de resultats, partage par `calculate()` et `_aucun_echange()`.

        Extrait le 2026-12-05 : ce bloc etait en fin de `calculate()` seule, si
        bien que le cas « aucun echange » rendait des sorties correctes mais un
        `self.df` reste a `None`.
        """
        data = {
            'ID': [self.id],  # Identifiant de l'objet

            'Heat recovery (kW)': [self.heat_transfer1],
             'sensible_heat_transfer1 (kW)': [self.sensible_heat_transfer1],
             'sensible_heat_transfer2 (kW)': [self.sensible_heat_transfer2],      
             'self.delta_mw1 (gH20/s)':self.delta_mw1,
             'self.delta_mw2 (gH2O/s)':self.delta_mw2,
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
       

