"""Desurchauffeur : la vapeur surchauffee est refroidie jusqu'a la vapeur
saturee a pression constante ; Qdesurch = F (h_entree - h_vapeur saturee).

VALIDATION (test/ThermodynamicCycles/test_desuperheater_gicquel_2021.py, 07/12/2026)
-----------------------------------------------------------------------------------
Gicquel, *Energy Systems*, 2e ed. (2021), ch. 11 (`gicquel_2021`), etats
publies dans les vues synoptiques Thermoptim (R134a, 12 bar), relus sur
l'image :
* Fig. 11.1 p. 288 (cycle de reference) : entree 73,7 degC, sortie 3a
  46,33 degC / 422,21 kJ/kg, m dH = -31 kW pour 1 kg/s ;
* Fig. 11.5 p. 291 (injection totale) : entree 55,36 degC, 1,41 kg/s,
  m dH = -15 kW ;
* Tables 11.1 p. 289 et 11.2 p. 292 : irreversibilite de la desurchauffe
  3,46 et 1,32 kW (T0 = 293,15 K, chaleur rejetee a 20 degC).
Mesure : T de saturation 46,315 degC (-0,015 K), h vapeur saturee 422,04 kJ/kg
(-0,04 %) ; Qdesurch 30,72 kW pour 30,97 (-0,8 %) et 14,86 pour 15,16 (-2,0 %),
entree donnee par (P, T). **Ecart DECLARE** sur l'irreversibilite tiree des
etats de la classe : +5,6 % (3,654) et +6,9 % (1,412). Cause : les enthalpies
de vapeur surchauffee des tables de Thermoptim depassent de 0,2 a 0,4 kJ/kg
celles de CoolProp (Tillner-Roth & Baehr) a la meme (P, T) -- la classe n'est
pas en cause, elle reproduit l'etat sature au centieme de degre.
Scene PyqtSimulator « Desurchauffeur R134a (Gicquel 2021 fig. 11.1 et 11.5) »
(famille « 2 - Froid et cryogenie »), noeud existant OP_NODE_DESU.

MEME MODELE QUE L'ECHANGEUR MONOFLUIDE (VB167, 24/12/2026)
----------------------------------------------------------
Un desurchauffeur est un refroidisseur dont la consigne est la vapeur saturee :
meme bilan Q = F (h_sortie - h_entree), meme comportement. Le calcul est celui
de `HEX.SingleStreamBalanceSetpointHEX.Object` avec
`outlet_state = 'saturated_vapor'` et `P_drop = 0`. Nom, ports, resultats
(`Qdesurch` > 0 en refroidissement, `Tsv`, `Hsv`, `Ssv`) et `df` inchanges ;
valeurs identiques au bit pres (36 cas figes avant / apres).
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd 
from ThermodynamicCycles.results_frame import stamp, tableaux_demandes, with_timestamp

class Object:
    INTERFACE = {'titre': 'Désurchauffeur', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [], 'choix': [], 'resultats': [{'k': 'Qdesurch', 'l': 'Puissance de désurchauffe', 'u': 'W'}, {'k': 'Tsv', 'l': 'Température de vapeur saturée', 'u': 'K'}, {'k': 'Hsv', 'l': 'Enthalpie de vapeur saturée', 'u': 'J/kg'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet=FluidPort() 
        self.Outlet=FluidPort()
        self.Tsv=1
        self.Hsv = 1
        self.Ssv = 1
        self.Qdesurch=0
        #Output Data
        self.df=[]

    def calculate (self):
        from ThermodynamicCycles.HEX.SingleStreamBalanceSetpointHEX import Object as SingleStream
        modele = SingleStream()
        modele.Inlet = self.Inlet
        modele.P_drop = 0
        modele.outlet_state = 'saturated_vapor'
        modele.calculate()
        self._modele = modele

        self.Tsv = modele.To + 273.15
        self.Hsv = modele.Outlet.h
        self.Ssv = modele.Outlet.S
        self.Outlet.fluid=self.Inlet.fluid
        self.Outlet.h=self.Hsv
        self.Outlet.F=self.Inlet.F
        self.Outlet.P=self.Inlet.P
        self.Qdesurch=self.Inlet.F*(self.Inlet.h-self.Hsv)

        self.Outlet.calculate_properties()          # T, S, D et titre de la sortie (25/12/2026 : le port sortait sans propriétés)
        if not tableaux_demandes():          # point fixe d'un appelant : tableau non construit
            stamp(self)
            return
        self.df = pd.DataFrame({'Desuperheater': [self.Inlet.fluid,self.Outlet.F,self.Tsv-273.15, self.Hsv/1000,self.Ssv/1000, self.Qdesurch/1000,], },
                      index = ['fluid','Outlet.F', "Tsv(°C)", "Hsv(kJ/kg)",  "Ssv(kJ/kg-K)",     "Qdesurch(kW)",])
        with_timestamp(self)

       