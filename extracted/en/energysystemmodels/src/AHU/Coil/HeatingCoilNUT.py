from AHU.air_humide import air_humide
import pandas as pd
from AHU.AirPort.AirPort import AirPort
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort  # Correction de l'import
import CoolProp.CoolProp as CP
import math

class HeatingCoilNUT:
    """Batterie chaude eau / air par la méthode epsilon-NUT (UA imposé).

    OPTIONS
    -------
    * ``arrangement`` : un arrangement de
      ``ThermodynamicCycles.HEX.TwoStreamSteadyHEX.effectiveness`` (Shah &
      Sekulic 2003, Table 3.3 p. 128), ``'crossflow_both_unmixed'`` (série
      exacte) par défaut ; ``None`` = formule d'avant le 23/12/2026 ;
    * ``cp_water_model`` : ``'liquid'`` (défaut, ``CPMASS`` de CoolProp) ou
      ``'cp0_legacy'`` (cp du gaz parfait, calcul d'avant le 23/12/2026) ;
    * ``limiter_a_la_consigne`` : False (défaut) = ``To_target`` autorise le
      chauffage sans borner la sortie ; True = puissance réduite pour ne pas
      dépasser ``To_target`` (débit d'eau primaire constant).

    VALIDATION
    ----------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. (2015), Example 11-6
    p. 671 (``cengel_2015``) : radiateur à courants croisés, deux fluides non
    brassés, eau 0,6 kg/s 90 -> 65 °C, air 20 -> 40 °C, Q = 62,93 kW,
    Ui = 3 347 W/m2.K sur Ai = 0,408 m2 (F = 0,97 lu sur la Fig. 11-19c).
    Rejoué en cotation avec UA = Ui Ai, air sec de débit calorifique
    Q / 20 K, réglages par défaut : Q = 62,93 kW (écart < 0,01 %), air 40,0 °C,
    eau 65,0 °C. Test : test/AHU/test_heating_coil_nut_cengel_11_6.py ;
    scène PyqtSimulator « Batterie chaude NUT (Çengel 2015 ex. 11-6) ».

    CALCUL HISTORIQUE (défaut jusqu'à la version 202612230530, en option) :
    * cp de l'eau = cp du gaz parfait (``CP0MASS``, 1 882 au lieu de
      4 196 J/kg.K à 80 °C : voir test/AHU/test_HeatingCoil_NUT.py) ;
    * formule d'efficacité 1 - exp(-NUT (1 - exp(-Cr NUT)) / Cr) : un facteur
      NUT de trop dans l'exposant par rapport au cas « Cmin brassé » de la
      Table 3.3 (1 - exp(-(1 - exp(-Cr NUT)) / Cr)), et le commentaire disait
      « non brassés ». Sur l'exemple 11-6 avec le cp liquide : epsilon 0,212
      au lieu de 0,356, Q 37,4 kW au lieu de 62,9 (-41 %).
    """
    INTERFACE = {'titre': 'Batterie chaude à eau (méthode NUT)', 'entrees': ['Inlet', 'Water_Inlet'], 'sorties': ['Outlet', 'Water_Outlet'], 'parametres': [{'k': 'S', 'l': "Surface d'échange", 'u': 'm²', 'defaut': 10}, {'k': 'U', 'l': "Coefficient d'échange global", 'u': 'W/m².K', 'defaut': 50}, {'k': 'P_drop', 'l': 'Perte de charge air', 'u': 'Pa', 'defaut': 0}, {'k': 'To_target', 'l': "Consigne d'air : chauffe si elle dépasse l'entrée (ne borne la sortie qu'avec l'option)", 'u': '°C', 'defaut': 20}, {'k': 'arrangement', 'l': "Arrangement de l'échangeur (None = formule historique)", 'u': '', 'defaut': 'crossflow_both_unmixed'}], 'choix': [{'k': 'cp_water_model', 'l': "Modèle de Cp de l'eau", 'options': ['liquid', 'cp0_legacy'], 'defaut': 'liquid'}, {'k': 'limiter_a_la_consigne', 'l': 'Borner la sortie à la consigne', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'Q_th', 'l': 'Puissance échangée', 'u': 'kW'}, {'k': 'NUT', 'l': "Nombre d'unités de transfert", 'u': ''}, {'k': 'effectiveness', 'l': "Efficacité de l'échangeur", 'u': ''}, {'k': 'T_water_out', 'l': 'Température de sortie eau', 'u': '°C'}, {'k': 'ho', 'l': 'Enthalpie de sortie air', 'u': 'kJ/kg'}, {'k': 'RH_out', 'l': 'Humidité relative de sortie', 'u': '%'}]}

    def __init__(self):
        # Ports air
        self.Inlet = AirPort()
        self.Outlet = AirPort()
        
        # Ajout du port eau
        self.Water_Inlet = FluidPort(fluid='Water')
        self.Water_Outlet = FluidPort(fluid='Water')
        
        # Paramètres généraux
        self.id = 2
        self.P_drop = 0  # Perte de charge air [Pa]
        
        # Paramètres côté air
        self.T_in = 0    # Température entrée air [°C]
        self.hi = 0      # Enthalpie entrée air [kJ/kg]
        self.wi = 12     # Humidité spécifique entrée [g/kg]
        self.F = 0       # Débit massique air humide [kg/s]
        self.F_dry = 0   # Débit massique air sec [kg/s]
        
        # Paramètres côté eau
        self.T_water_in = 80    # Température entrée eau [°C]
        self.T_water_out = 60   # Température sortie eau [°C]
        self.P_water = 3e5      # Pression eau [Pa]
        self.m_water = 0        # Débit massique eau [kg/s]
        
        # Paramètres échangeur
        self.S = 10             # Surface d'échange [m²]
        self.U = 50            # Coefficient d'échange global [W/m².K]
        self.NUT = 0           # Number of Transfer Units [-]
        self.effectiveness = 0  # Efficacité de l'échangeur [-]
        # None / 'cp0_legacy' = calcul d'avant le 23/12/2026
        self.arrangement = 'crossflow_both_unmixed'
        self.cp_water_model = 'liquid'
        self.limiter_a_la_consigne = False
        
        # Résultats
        self.Q_th = 0          # Puissance échangée [kW]
        self.To_target = 20    # Température de consigne sortie air [°C]
        self.ho = 0            # Enthalpie sortie air [kJ/kg]
        self.RH_out = 0        # Humidité relative sortie [%]
        
        self.df = None         # DataFrame résultats

    def calculate(self):
        # Connecteur air
        self.Outlet.P = self.Inlet.P - self.P_drop
        
        # Récupération conditions entrée air
        self.wi = self.Inlet.w
        self.hi = self.Inlet.h
        self.F = self.Inlet.F
        self.T_in = air_humide.Air_T_db(w=self.wi, h=self.hi, P=self.Inlet.P)
        self.F_dry = self.F/(1+self.wi/1000)  # [kg air sec/s]
        
        # Utilisation des propriétés du port d'eau
        self.T_water_in = self.Water_Inlet.T - 273.15  # Conversion K -> °C
        self.P_water = self.Water_Inlet.P
        self.m_water = self.Water_Inlet.F
        if not self.m_water or self.m_water < 0 or not self.F or self.F < 0:
            raise ValueError(f"HeatingCoilNUT : débits d'air ({self.F} kg/s) et d'eau ({self.m_water} kg/s) "
                             f"strictement positifs attendus.")
        
        # Calcul propriétés eau
        if self.cp_water_model == 'cp0_legacy':
            cp_water = CP.PropsSI('CP0MASS', 'T', self.T_water_in + 273.15, 'P', self.P_water, 'Water')
        elif self.cp_water_model == 'liquid':
            cp_water = CP.PropsSI('CPMASS', 'T', self.T_water_in + 273.15, 'P', self.P_water, 'Water')
        else:
            raise ValueError("cp_water_model = %r inconnu ('cp0_legacy' ou 'liquid')"
                             % (self.cp_water_model,))
        rho_water = CP.PropsSI('D', 'T', self.T_water_in + 273.15, 'P', self.P_water, 'Water')
        
        # Calcul des débits calorifiques
        C_water = self.m_water * cp_water    # [W/K]
        C_air = self.F_dry * 1006           # [W/K] (cp air ≈ 1006 J/kg.K)
        
        C_min = min(C_water, C_air)
        C_max = max(C_water, C_air)
        
        # Calcul NUT et efficacité
        self.NUT = self.U * self.S / C_min
        Cr = C_min/C_max
        
        if self.arrangement is None:
            self.effectiveness = 1 - math.exp(-self.NUT * (1 - math.exp(-Cr * self.NUT))/Cr)
        else:
            from ThermodynamicCycles.HEX.TwoStreamSteadyHEX import effectiveness
            self.effectiveness = effectiveness(self.NUT, Cr, self.arrangement)
        
        # Puissance maximale possible
        Q_max = C_min * (self.T_water_in - self.T_in)
        
        # Puissance réelle échangée
        self.Q_th = self.effectiveness * Q_max / 1000  # [kW]
        
        if self.To_target > self.T_in:
            if self.limiter_a_la_consigne:
                self.Q_th = min(self.Q_th, self.F_dry * 1006 * (self.To_target - self.T_in) / 1000)
            # Calcul température sortie air
            delta_T = self.Q_th * 1000 / (self.F_dry * 1006)
            T_out = self.T_in + delta_T
            
            # Calcul propriétés air sortie
            self.ho = air_humide.Air_h(T_db=T_out, w=self.wi)
            self.RH_out = air_humide.Air_RH(
                Pv_sat=air_humide.Air_Pv_sat(T_out),
                w=self.wi,
                P=self.Outlet.P
            )
        else:
            self.ho = self.hi
            self.Q_th = 0
            self.RH_out = air_humide.Air_RH(
                Pv_sat=air_humide.Air_Pv_sat(self.T_in), w=self.wi, P=self.Outlet.P)
            
        # Connecteur sortie air
        self.Outlet.w = self.Inlet.w
        self.Outlet.h = self.ho
        self.Outlet.F = self.F_dry * (1 + self.Outlet.w/1000)
        self.Outlet.F_dry = self.F_dry
        
        # Mise à jour du port de sortie eau
        self.Water_Outlet.P = self.Water_Inlet.P  # Néglige les pertes de charge eau
        delta_h = self.Q_th * 1000 / self.m_water  # Variation d'enthalpie eau [J/kg]
        self.Water_Outlet.h = self.Water_Inlet.h - delta_h
        self.Water_Outlet.F = self.Water_Inlet.F

        # Mise à jour des propriétés du port eau
        self.Water_Outlet.calculate_properties()
        
        # Calcul T_water_out
        self.T_water_out = self.Water_Outlet.T - 273.15  # Conversion K -> °C
        
        # Mise à jour DataFrame résultats
        self.df = pd.DataFrame(
            data={
                'HeatingCoilNUT': [
                    self.id,
                    round(self.Outlet.T, 1),
                    round(self.Outlet.RH, 1),
                    round(self.Outlet.F, 3),
                    round(self.Outlet.F_dry, 3),
                    round(self.Outlet.P, 1),
                    round(self.Outlet.P / 100000, 1),
                    round(self.Outlet.h, 1),
                    round(self.Outlet.w, 3),
                    round(self.Outlet.Pv_sat, 1),
                    round(self.Q_th, 1),
                    round(self.NUT, 2),
                    round(self.effectiveness, 2),
                    round(self.T_water_out, 1)
                ]
            },
            index=[
                'ID', 'Outlet.T (C)', 'Outlet.RH (%)',
                'Outlet.F (kg/s)', 'Outlet.F_dry (kg/s)',
                'Outlet.P (Pa)', 'Outlet.P/10^5 (bar)',
                'Outlet.h (kJ/kg)', 'Outlet.w (g/kgdry)',
                'Outlet.Pv_sat (Pa)', 'Q_th (kW)',
                'NUT (-)', 'Effectiveness (-)',
                'T_water_out (C)'
            ]
        )