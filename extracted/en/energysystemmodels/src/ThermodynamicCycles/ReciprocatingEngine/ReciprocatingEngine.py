"""ReciprocatingEngine -- moteur alternatif a combustion interne (cycle ferme air-standard).

Deux cycles theoriques, en SYSTEME FERME (transformations sur le volume, pas sur
le debit comme les machines a flux Compressor/Turbine) :
    - OTTO / Beau de Rochas (allumage commande) : apport de chaleur a VOLUME
      constant. Rendement ideal : eta = 1 - 1/r^(gamma-1).
    - DIESEL (allumage par compression) : apport de chaleur a PRESSION constante.

Enchainement (air-standard) :
    1->2 compression isentropique (taux volumetrique r = v1/v2)
    2->3 apport de chaleur (V=cste pour Otto, P=cste pour Diesel) jusqu'a T3
    3->4 detente isentropique (retour a v1)
    4->1 rejet de chaleur a volume constant
    Q_in, Q_out et W via l'energie interne (U) et l'enthalpie (H) reelles de l'air
    (CoolProp) -> plus precis que l'hypothese gaz parfait a gamma constant.

Convention Python (patron ThermodynamicCycles) :
    Inlet = etat d'admission (T1, P1 ; fluid='air' par defaut)
Le cycle est ferme : Inlet fixe l'etat 1, les parametres (taux, T3/cycle) le reste.

VALIDATION (test/ThermodynamicCycles/test_reciprocating_engine_moran_2003.py, 08/12/2026)
---------------------------------------------------------------------------------------
Moran & Shapiro, 5e ed. (2003) (`moran_2003`), relus sur la page, aucune
modification du calcul :
  * Example 9.1 p. 228-229 (Otto) : r = 8, T1 = 540 R (300 K), p1 = 1 atm,
    T3 = 3600 R (2000 K). Publie : T2 1212 R, p2 17,96 atm, p3 53,3 atm,
    T4 1878 R, eta 0,51 (1 - 250,16/510,14 = 0,5096). Mesure : T2 675,6 K
    (673,3), p3 53,86 atm (+1,1 %), T4 1039,6 K (1043,3), eta 0,5116 (+0,4 %),
    Q_in 1 185,6 kJ/kg pour 510,14 Btu/lb = 1 186,6 kJ/kg.
  * Example 9.2 p. 232-234 (Diesel) : r = 18, T1 = 300 K, p1 = 0,1 MPa,
    rc = 2 -> T3 = 1796,6 K (impose ici : la classe prend T3, pas rc).
    Publie : T2 898,3 K, p2 5,39 MPa, T4 887,7 K, eta 0,578, W 617,9 kJ/kg.
    Mesure : T2 905,6 K (+0,8 %), p2 5,54 MPa (+2,7 %), rc 1,969, T4 879,5 K,
    eta 0,5824 (+0,8 %), W 618,6 kJ/kg (+0,1 %).
Ecart : air reel CoolProp (Lemmon) contre gaz parfait a cp(T) des tables
T-9 / T-9E de l'ouvrage. Scene « Moteurs Otto et Diesel (Moran 2003 ex. 9.1
et 9.2) » (famille « 1 - Cycles thermodynamiques »).

VALIDATION (test/ThermodynamicCycles/ReciprocatingEngine/test_ReciprocatingEngine_Gicquel.py, 25/12/2026)
-------------------------------------------------------------------------------------------------------
R. Gicquel, Energy Systems: A New Approach to Engineering Thermodynamics, 2e éd.,
CRC Press, 2021 (``gicquel_2021``), ch. 9, p. 235-236, figures 9.24 et 9.25 :
moteur à gaz industriel en cycle de Beau de Rochas, air admis à 10 °C et 1 bar,
rapport volumétrique 12, fin de combustion à 1 834,19 °C. Publié : 91,57 bar en
fin de combustion. Mesuré : 90,71 bar.
ÉCART CONNU, NON CORRIGÉ : −0,94 %. La classe est un cycle à air pur réel
(CoolProp, Z = 1,015 à l'état 3) ; le livre brûle du gaz naturel à facteur d'air
1,6 et traite les fumées en gaz parfait, de constante massique 1,0253 fois celle
de l'air (rapport lu sur les états 2 et 3 de la figure 9.24).
NON COMPARABLE : la fin de compression du livre (488,57 °C, 32,28 bar) vient d'un
rendement isentropique de 0,95 en système fermé ; la classe comprime et détend de
façon isentropique (471,4 °C, 31,94 bar) et n'a pas ce réglage. Le rendement
publié (37,56 %) compte 21 % de pertes de combustion.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd


class Object:
    INTERFACE = {
        'titre': 'Moteur alternatif (cycle Otto ou Diesel)',
        'entrees': [], 'sorties': [],  # admission par T1_degC / P1_bar (Inlet reste utilisable en Python)
        'parametres': [
            {'k': 'compression_ratio', 'l': 'Rapport volumétrique', 'u': '-', 'defaut': 9.0},
            {'k': 'T3_degC', 'l': 'Température maximale (fin de combustion)', 'u': '°C', 'defaut': 1800.0},
            {'k': 'T1_degC', 'l': "Température d'admission (si Inlet non renseigné)", 'u': '°C', 'defaut': 25.0},
            {'k': 'P1_bar', 'l': "Pression d'admission", 'u': 'bar', 'defaut': 1.0},
        ],
        'choix': [
            {'k': 'cycle', 'l': 'Cycle', 'options': ['otto', 'diesel'], 'defaut': 'otto'},
        ],
        'resultats': [
            {'k': 'eta', 'l': 'Rendement du cycle', 'u': '-'},
            {'k': 'W_net_spec', 'l': 'Travail net massique', 'u': 'J/kg'},
            {'k': 'Q_in_spec', 'l': 'Chaleur apportée massique', 'u': 'J/kg'},
            {'k': 'T2_degC', 'l': 'Température en fin de compression', 'u': '°C'},
            {'k': 'P3_bar', 'l': 'Pression maximale', 'u': 'bar'},
            {'k': 'T4_degC', 'l': 'Température en fin de détente', 'u': '°C'},
            {'k': 'eta_ideal', 'l': 'Rendement théorique gaz parfait', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort(fluid='air')     # etat d'admission (1)

        # --- Parametres ---
        self.compression_ratio = 9.0            # r = v1/v2
        self.cycle = 'otto'                     # 'otto' (V=cste) ou 'diesel' (P=cste)
        self.T3_degC = 1800.0                   # temperature max (fin de combustion)
        self.T1_degC = 25.0                     # admission (si Inlet non renseigne)
        self.P1_bar = 1.0

        # --- Sorties ---
        self.eta = None
        self.W_net_spec = None                  # J/kg
        self.Q_in_spec = None
        self.Q_out_spec = None
        self.cutoff_ratio = None                # v3/v2 (Diesel)
        self.T2_degC = None
        self.P2_bar = None
        self.P3_bar = None
        self.T4_degC = None
        self.eta_ideal = None                   # 1 - 1/r^(gamma-1), repere gaz parfait
        self.df = None

    def calculate(self):
        f = self.Inlet.fluid or 'air'
        # etat 1 (admission)
        if self.Inlet.P is not None and self.Inlet.h is not None:
            P1 = self.Inlet.P
            T1 = ThermoPropsSI('T', 'P', P1, 'H', self.Inlet.h, f)
        else:
            P1 = self.P1_bar * 1e5
            T1 = self.T1_degC + 273.15
        v1 = 1.0 / ThermoPropsSI('D', 'P', P1, 'T', T1, f)
        s1 = ThermoPropsSI('S', 'P', P1, 'T', T1, f)
        u1 = ThermoPropsSI('U', 'P', P1, 'T', T1, f)

        r = self.compression_ratio
        T3 = self.T3_degC + 273.15

        # 1->2 compression isentropique : v2 = v1/r, s2 = s1
        v2 = v1 / r
        d2 = 1.0 / v2
        T2 = ThermoPropsSI('T', 'D', d2, 'S', s1, f)
        P2 = ThermoPropsSI('P', 'D', d2, 'S', s1, f)
        u2 = ThermoPropsSI('U', 'D', d2, 'T', T2, f)
        h2 = ThermoPropsSI('H', 'D', d2, 'T', T2, f)

        if self.cycle.lower() == 'diesel':
            # 2->3 apport a PRESSION constante : P3 = P2, T3 impose
            P3 = P2
            d3 = ThermoPropsSI('D', 'P', P3, 'T', T3, f)
            v3 = 1.0 / d3
            u3 = ThermoPropsSI('U', 'P', P3, 'T', T3, f)
            h3 = ThermoPropsSI('H', 'P', P3, 'T', T3, f)
            s3 = ThermoPropsSI('S', 'P', P3, 'T', T3, f)
            self.Q_in_spec = h3 - h2            # isobare : Q = dH
            self.cutoff_ratio = v3 / v2
        else:
            # 2->3 apport a VOLUME constant : v3 = v2, T3 impose
            v3 = v2
            d3 = d2
            P3 = ThermoPropsSI('P', 'D', d3, 'T', T3, f)
            u3 = ThermoPropsSI('U', 'D', d3, 'T', T3, f)
            s3 = ThermoPropsSI('S', 'D', d3, 'T', T3, f)
            self.Q_in_spec = u3 - u2            # isochore : Q = dU
            self.cutoff_ratio = 1.0

        # 3->4 detente isentropique : v4 = v1, s4 = s3
        d4 = 1.0 / v1
        T4 = ThermoPropsSI('T', 'D', d4, 'S', s3, f)
        u4 = ThermoPropsSI('U', 'D', d4, 'T', T4, f)

        # 4->1 rejet a volume constant
        self.Q_out_spec = u4 - u1
        self.W_net_spec = self.Q_in_spec - self.Q_out_spec
        self.eta = self.W_net_spec / self.Q_in_spec

        # repere gaz parfait (gamma de l'air ~1.4 a l'admission)
        cp = ThermoPropsSI('C', 'P', P1, 'T', T1, f)
        cv = ThermoPropsSI('O', 'P', P1, 'T', T1, f)   # 'O' = cv (CoolProp)
        gamma = cp / cv
        self.eta_ideal = 1.0 - 1.0 / r ** (gamma - 1.0)

        self.T2_degC, self.P2_bar = T2 - 273.15, P2 / 1e5
        self.P3_bar, self.T4_degC = P3 / 1e5, T4 - 273.15

        self.df = pd.DataFrame(
            {'ReciprocatingEngine': [
                self.Timestamp, self.cycle, round(r, 2),
                round(self.eta * 100, 3), round(self.eta_ideal * 100, 3),
                round(self.W_net_spec / 1000, 3), round(self.Q_in_spec / 1000, 3),
                round(self.T2_degC, 1), round(self.P2_bar, 2), round(self.P3_bar, 2),
                round(self.T3_degC, 1), round(self.T4_degC, 1), round(self.cutoff_ratio, 3),
            ]},
            index=['Timestamp', 'cycle', 'taux_compression', 'Rendement_%',
                   'Rendement_ideal_%', 'W_net_kJ_kg', 'Q_in_kJ_kg',
                   'T2_degC', 'P2_bar', 'P3_bar', 'T3_degC', 'T4_degC', 'rapport_coupure'])
