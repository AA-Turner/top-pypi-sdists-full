from AHU.air_humide import air_humide
from AHU.air_humide import air_humide_NB
#from modules.FreshAir import FreshAir
from AHU.AirPort.AirPort import AirPort
import builtins
import pandas as pd

from scipy import *
from pylab import *
from scipy.optimize import bisect   
from scipy.optimize import fsolve   
from CoolProp.CoolProp import PropsSI
  
class Object:
    """Humidificateur d'air : laveur ``adiabatique`` (enthalpie de l'air constante) ou injection de
    ``vapeur`` saturée à ``T_vap`` (bilan d'enthalpie avec hg de CoolProp) ; consigne ``wo_target`` (g/kg)
    ou ``td_out_target`` (point de rosée, °C).

    VALIDATION (test/Reference/test_vb176_traitement_air_trott.py, 25/12/2026, VB176)
    A. R. Trott et T. Welch, Refrigeration and Air-Conditioning, 3e éd., Butterworth-Heinemann, 2000,
    ch. 24 (``trott_welch_2000``), air à 21 °C et 50 % de saturation (degré de saturation, p. 229) :
    * Example 24.4 p. 244, saturation adiabatique : enthalpie 41,01 kJ/kg pour 41,08 (0,2 %), état ultime
      (dernière consigne acceptée avant le refus de sursaturation) à 14,64 °C pour 14,6 ;
    * Example 24.5 p. 246-247, 1 kg de vapeur à 100 °C pour 150 kg d'air sec : 21,87 °C pour 22,02
      « approximate ». L'écart de 0,15 K vient du livre : il prend 1,972 kJ/kg.K pour la vapeur entre 20 et
      100 °C, alors que hg(100 °C) − hg(t) ne vaut que 1,72 kJ/kg.K en moyenne ; son équation, avec cette
      valeur et le cp de l'air humide, rend 21,87 °C. Le livre imprime aussi 0,0148 kg/kg pour
      0,0079 + 0,0067 = 0,0146.
    Tolérances : 3e-3 sur l'enthalpie, 0,1 K sur l'état ultime, 0,2 K sur la sortie de l'injection.
    Validation antérieure de l'injection de vapeur : ASHRAE Handbook - Fundamentals 2021, ch. 1,
    Example 5 p. 1.15 (test/AHU/test_humidifier_ashrae_2021_exemple5.py,
    test/Reference/test_ashrae_2021_transformations_air_humide.py) : 21 °C et 15,0 g/s publiés.
    """
    INTERFACE = {'titre': 'Humidificateur', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'wo_target', 'l': 'Humidité absolue visée', 'u': 'g/kg', 'defaut': 9}, {'k': 'td_out_target', 'l': 'Point de rosée visé (au lieu de l’humidité)', 'u': '°C', 'defaut': None}, {'k': 'T_vap', 'l': 'Température de la vapeur injectée', 'u': '°C', 'defaut': 100}, {'k': 'P_drop', 'l': 'Perte de charge', 'u': 'Pa', 'defaut': 0}], 'choix': [{'k': 'HumidType', 'l': 'Type d’humidification', 'options': ['adiabatique', 'vapeur'], 'defaut': 'adiabatique'}], 'resultats': [{'k': 'F_water', 'l': 'Débit d’eau', 'u': 'kg/s'}, {'k': 'T_out', 'l': 'Température de sortie', 'u': '°C'}, {'k': 'RH_out', 'l': 'Humidité relative de sortie', 'u': '%'}]}

    def __init__(self):
        self.Inlet=AirPort() 
        self.Outlet=AirPort()
        
        self.P_drop=0 #perte de charge
        
    
        #parameter
        #type d'humidification
        self.HumidType="adiabatique"
        # SANS EFFET : jamais lu par calculate() ; la consigne est wo_target ou td_out_target
        self.RH_out_target=60
        
        self.wo_target=10
        
        # données air amont
        self.T_in=18
        self.RH=20
        self.hi=24.522
        self.wi=10
        self.F=20000
        # --- Enthalpie de la vapeur injectee ---------------------------------
        # ⚠️ DEFAUT MESURE ET CORRIGE LE 2026-12-05 (story BMAD 8-4).
        #
        # Avant : `h_vap = Cpv*T_vap + Llv` avec Llv = 2500,8 et Cpv = 1,8262.
        # Cette expression donne h_g(T) - h_l(0 °C) -- une enthalpie de vapeur
        # rapportee a l'eau a 0 °C -- et non la chaleur latente a T. Deux
        # defauts s'y ajoutaient : (a) l'echauffement 0->T_vap etait approxime
        # par UN SEUL Cp pris a 0-25 °C, alors que le Cp reel monte de 1,88 a
        # 2,12 kJ/kg-K entre 0 et 110 °C ; (b) le commentaire annoncait
        # « 2676 kJ/kg a 100 °C » tandis que le calcul rendait 2683,4.
        #
        # Mesure du 05/12 (CoolProp, IF97) :
        #   T     hg-hl(0) reel   ancienne formule      ecart
        #   100      2675,61       2683,42 (+1,8262)    +0,29 %
        #   110      2691,10       2701,68              +0,39 %
        # Corriger les constantes en gardant la forme lineaire EMPIRE les
        # choses (1,8843*T + 2500,94 donne 2689,4 a 100 °C, soit +0,52 %) :
        # un Cp unique ne peut pas representer 0->110 °C.
        #
        # On DELEGUE donc a CoolProp (invariant 6 : deleguer plutot que
        # reimplementer), ce qui est exact a toute temperature.
        #
        # `T_vap` reste un parametre : le cas publie ASHRAE (Fundamentals
        # 2021, ch.1 Example 5 p.1.15) demande 110 °C et donne
        # h_g = 2691,07 kJ/kg (Table 3 de la source).
        self.T_vap=100
        self._wo_du_point_de_rosee = None
        self.td_out_target = None   # °C : point de rosee impose (alternative a wo_target)
        # Constantes conservees pour compatibilite d'API (certains scripts les
        # lisent), mais elles ne servent PLUS au calcul : h_vap est delegue.
        self.Llv=2500.8       # kJ/kg, chaleur latente de l'eau a 0 °C
        self.Cpv=1.8262       # kJ/kg-K, Cp de la vapeur autour de 0-25 °C
        self.h_vap=self._enthalpie_vapeur()
        
        
        # calcul Outlet Coil
        self.Pv_sat_out=0
        self.RH_out=0
        
        self.T_out=0
        self.F_water=0
        self.ho=0
        self.Q_th=0
        
        self.P=0
        self.id=None #ID
        self.df = None  # DataFrame pour afficher les résultats
        
        
    # Tolérance (points d'HR) sur la sortie saturée : l'état saturé (100 %) est
    # atteignable par un humidificateur ; au-delà, l'état n'existe pas.
    RH_TOLERANCE = 1e-6

    def _enthalpie_vapeur(self):
        """Enthalpie de la vapeur saturee a `T_vap`, en kJ/kg (citee, exacte).

        Délègue à CoolProp (IF97), invariant 6 : « déléguer plutôt que
        réimplémenter ». La forme linéaire `Cpv*T + Llv` qui précédait
        approximalt l'échauffement 0→T_vap par UN SEUL Cp pris vers 0-25 °C,
        alors que le Cp réel de la vapeur monte de 1,88 à 2,12 kJ/kg-K entre
        0 et 110 °C : elle surestimait de +0,29 % à 100 °C et +0,39 % à 110 °C.

        Référence : ASHRAE Fundamentals 2021, ch. 1, **Table 3** (enthalpie de
        la vapeur saturée) — le cas publié Ex. 5 p. 1.15 y donne
        h_g(110 °C) = 2691,07 kJ/kg, retrouvé ici à 2691,06.

        Returns
        -------
        float
            h_g en kJ/kg. À 100 °C : 2675,6 ; à 110 °C : 2691,1.
        """
        return PropsSI('H', 'T', float(self.T_vap) + 273.15, 'Q', 1,
                       'Water') / 1000.0

    # Résidus admis : `Air_w` et `Air_h` arrondissent à 1e-3 (g/kg, kJ/kg), le
    # système résolu est donc une fonction en escalier et `fsolve` signale
    # souvent « not making good progress » alors que la solution est exacte à
    # l'arrondi près. On juge donc le RÉSIDU mesuré, pas le drapeau `ier`.
    RESIDU_MAX = (1.0, 2e-3, 2e-3, 2e-3)   # Pa, g/kg, kJ/kg, kJ/kg

    def _verifier_sortie(self, residus, msg):
        """Refuse un état de sortie non résolu ou sursaturé (corrigé le 28/09/2026).

        Avant cette garde, ``wo_target`` était imposé le long de la transformation
        sans vérifier qu'il restait sous la saturation : 18 °C / 20 % HR avec
        ``wo_target = 8`` g/kg publiait HR = 153 % à 4,46 °C.
        """
        # NB : `from pylab import *` remplace `any`/`abs` par ceux de numpy
        # (numpy.any d'un générateur vaut toujours True) : builtins explicites.
        ecarts = [float(builtins.abs(r)) for r in residus]
        if builtins.any(not (e <= tol) for e, tol in zip(ecarts, self.RESIDU_MAX)):
            raise RuntimeError(
                f"Humidifier : état de sortie non résolu (résidus {ecarts}, "
                f"fsolve : {msg}) pour wo_target = {self.wo_target} g/kg."
            )
        if self.RH_out > 100.0 + self.RH_TOLERANCE:
            raise ValueError(
                f"Humidifier ({self.HumidType}) : wo_target = {self.wo_target} g/kg "
                f"n'est pas atteignable depuis l'air d'entrée (w = {self.wi:.3f} g/kg, "
                f"h = {self.hi:.2f} kJ/kg) : la sortie serait à HR = {self.RH_out:.1f} % "
                f"(T = {self.T_out:.2f} °C), au-delà de la saturation. Réduisez "
                f"wo_target ou réchauffez l'air en amont."
            )

    def calculate(self):
        
        self.wi=self.Inlet.w
        self.P=self.Inlet.P
        self.hi=self.Inlet.h
        self.F=self.Inlet.F
        # `T_vap` peut avoir ete change apres la construction : on recalcule
        # l'enthalpie de vapeur ICI, sinon `h_vap` resterait celle de 100 °C
        # alors que l'utilisateur croit avoir demande 110 °C -- un repli
        # silencieux, que l'invariant 2 interdit.
        self.h_vap = self._enthalpie_vapeur()
        # Point de rosee impose : alternative a `wo_target` (story BMAD 8-2).
        if self.td_out_target is not None:
            if self.wo_target not in (10, self._wo_du_point_de_rosee):   # 10 = valeur par defaut du champ
                raise ValueError(
                    "Donner `wo_target` (g/kg) OU `td_out_target` (°C), pas les "
                    "deux : le point de rosee fixe deja l'humidite (saturation).")
            # ⚠️ `air_humide.Air_w` attend `RH` en POURCENT et rend des g/kg.
            # L'appeler avec RH=100 puis multiplier par 1000 donnait 9332
            # (erreur d'un facteur 1000, corrigee le 2026-12-05).
            self.wo_target = air_humide.Air_w(
                Pv_sat=air_humide.Air_Pv_sat(self.td_out_target),
                RH=100, P=self.Inlet.P)
            self._wo_du_point_de_rosee = self.wo_target   # recalculable : ce n'est pas une saisie
        
        if self.wo_target>self.wi:
            # print("self.wo_target>self.wi",self.wo_target,self.wi)
               
            if self.HumidType=="adiabatique" :
                # print("calcul Humidifier adiabatique réussi")
                #Bilan de masse
                self.ho=self.hi
                def syst(var): # définition du système
                    self.Pv_sat_out,self.T_out, self.RH_out, = var[0], var[1], var[2] # définition des variables
                    eq1 =self.Pv_sat_out-air_humide.Air_Pv_sat(self.T_out)
                    eq2 =self.wo_target-air_humide.Air_w(Pv_sat=self.Pv_sat_out,RH=self.RH_out,P=self.Inlet.P)
                    eq3 =self.hi-air_humide.Air_h(T_db=self.T_out, w=self.wo_target)
                    res = [eq1, eq2, eq3]
                    return res
                #self.ho=self.hi
                x0, y0, z0 = 0, 0, 0 # Initialisation de la recherche des solutions numériques
                sol_ini = [x0, y0, z0]
    
                x, _info, ier, msg = fsolve(syst, sol_ini, full_output=True)
                self._verifier_sortie(syst(x), msg)
                self.F_dry=(self.Inlet.F)/(1+(self.Inlet.w/1000))
                #self.F_dry=(self.Inlet.F)/air_humide_NB.Air3_Vs(self.Inlet.w/1000,self.Inlet.P,self.Inlet.h) #[m3/s] / [m3/kg air sec]  = [kg air sec/s]
                self.F_water=self.F_dry*(self.wo_target-self.wi)/1000 #débit d'eau en kgH2O/s
               # print("self.F",self.F,"\n","self.F_water",self.F_water,"\n","self.T_out",self.T_out,"\n","self.wo_target",self.wo_target,"\n","self.RH_out",self.RH_out,"\n")
            
            if self.HumidType=="vapeur" :
              #  print("hvap=",self.h_vap)
                def syst(var): # définition du système
                    self.Pv_sat_out,self.T_out, self.RH_out,self.ho = var[0], var[1], var[2], var[3] # définition des variables
                    eq1 =self.Pv_sat_out-air_humide.Air_Pv_sat(self.T_out)
                    eq2 =self.wo_target-air_humide.Air_w(Pv_sat=self.Pv_sat_out,RH=self.RH_out,P=self.Inlet.P)
                    eq3 =self.ho-air_humide.Air_h(T_db=self.T_out, w=self.wo_target)
                    eq4 =self.ho-self.hi-(self.wo_target-self.wi)/1000*self.h_vap
                    res = [eq1, eq2, eq3, eq4]
                    return res
                #self.ho=self.hi
                x0, y0, z0, t0 = 0, 0, 0, 0 # Initialisation de la recherche des solutions numériques
                sol_ini = [x0, y0, z0, t0]
    
                x, _info, ier, msg = fsolve(syst, sol_ini, full_output=True)
                self._verifier_sortie(syst(x), msg)
                self.F_dry=(self.Inlet.F)/(1+(self.Inlet.w/1000))
                #self.F_dry=(self.Inlet.F)/air_humide_NB.Air3_Vs(self.Inlet.w/1000,self.Inlet.P,self.Inlet.h) #[m3/s] / [m3/kg_air_sec]  = [kg_air_sec/s]
                self.F_water=self.F_dry*(self.wo_target-self.wi)/1000 #débit d'eau en kgH2O/s = [kg_air_sec/s] * kg_H20 /kg_air_sec
                # print("self.F_water=",self.F_water)
                
              #  print("self.F",self.F,"\n","self.F_water",self.F_water,"\n","self.T_out",self.T_out,"\n","self.wo_target",self.wo_target,"\n","self.RH_out",self.RH_out,"\n")
            
                 #connecteur   
             
             #modele perte de charge
             #self.P_drop=f(self.F)
              
            self.Outlet.w=self.wo_target
            self.Outlet.P=self.Inlet.P-self.P_drop
            self.Outlet.h=self.ho
            self.F_dry=(self.Inlet.F)/(1+(self.Inlet.w/1000))
            #self.F_dry=(self.Inlet.F)/air_humide_NB.Air3_Vs(self.Inlet.w/1000,self.Inlet.P,self.Inlet.h) #[m3/s] / [m3/kg_air_sec]  = [kg_air_sec/s]
            self.Outlet.F=self.F_dry*(1+(self.Outlet.w/1000))
            self.Outlet.F_dry=self.F_dry
            #self.Outlet.F=self.F_dry*air_humide_NB.Air3_Vs(self.Outlet.w/1000,self.Outlet.P,self.Outlet.h) #[kg air sec/s] * [m3/kg air sec] =[m3/s]
           # self.F_water=self.F_dry*(self.wo_target-self.wi)/1000
            self.Q_th=(self.Outlet.h-self.Inlet.h)*self.F_dry
        else:
            self.Outlet.w=self.Inlet.w
            self.Outlet.P=self.Inlet.P-self.P_drop
            self.Outlet.h=self.Inlet.h
            self.F_dry=(self.Inlet.F)/(1+(self.Inlet.w/1000))
            self.Outlet.F=self.F_dry*(1+(self.Outlet.w/1000))
            self.Outlet.F_dry=self.F_dry
            #self.F_dry=(self.Inlet.F)/air_humide_NB.Air3_Vs(self.Inlet.w/1000,self.Inlet.P,self.Inlet.h) #[m3/s] / [m3/kg_air_sec]  = [kg_air_sec/s]
            #self.Outlet.F=self.F_dry*air_humide_NB.Air3_Vs(self.Outlet.w/1000,self.Outlet.P,self.Outlet.h) #[kg air sec/s] * [m3/kg air sec] =[m3/s]
            self.F_water=0
            self.Q_th=0
            # print("pas d'humidification")
            
        self.Outlet.update_properties()
        if not self.wo_target > self.wi:      # rien à humidifier : la sortie est l'entrée, pas le calcul précédent
            self.T_out, self.RH_out, self.ho = self.Outlet.T, self.Outlet.RH, self.hi
        # Préparation des données pour créer un DataFrame et afficher les résultats
   
        self.df = pd.DataFrame({'Humidifier': [ self.id, round(self.Outlet.T, 1), round(self.Outlet.RH, 1), 
                round(self.Outlet.F, 3), round(self.Outlet.F_dry, 3), 
                round(self.Outlet.P, 1), round(self.Outlet.P / 100000, 1), 
                round(self.Outlet.h, 1), round(self.Outlet.w, 3), 
                round(self.Outlet.Pv_sat, 1),self.HumidType,round(self.F_water, 6),round(self.Q_th, 3)], },
                      index = ['ID', 'Outlet.T (C)', 'Outlet.RH (%)', 'Outlet.F (kg/s)', 
                'Outlet.F_dry (kg/s)', 'Outlet.P (Pa)', 'Outlet.P/10^5 (bar)', 
                'Outlet.h (kJ/kg)', 'Outlet.w (g/kgdry)', 'Outlet.Pv_sat (Pa)','HumidType','F_water (kg/s)','Q_th (kW)'])