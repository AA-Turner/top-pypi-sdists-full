"""SolarThermalCollector -- capteur solaire thermique (modele de rendement EN ISO 9806).

Modele de rendement instantane a l'etat quasi-stationnaire (Hottel-Whillier-Bliss,
formalisme de la norme EN ISO 9806 pour les certificats Solar Keymark), base sur
la surface d'ouverture :

    eta = eta0 - a1 (Tm - Ta) / G - a2 (Tm - Ta)^2 / G
    Q_utile = A * (eta0 G - a1 dT - a2 dT^2)   avec dT = Tm - Ta

    eta0 : rendement optique (sans pertes, pic)               [-]
    a1   : coefficient de pertes lineaire                     [W/m2-K]
    a2   : coefficient de pertes quadratique                  [W/m2-K2]
    G    : eclairement global dans le plan du capteur         [W/m2]
    Ta   : temperature ambiante                               [degC]
    Tm   : temperature moyenne du fluide = (Ti + To) / 2      [degC]
    A    : surface d'ouverture                                [m2]

Tm depend de To (donc de Q) -> resolution implicite de To par bissection sur
l'equilibre Q_optique(To) = mdot cp (To - Ti).

Valeurs par defaut : capteur plan vitre typique (eta0=0.75, a1=3.5, a2=0.015).
Pour un tube sous vide : ~ eta0=0.72, a1=1.5, a2=0.005. Les coefficients reels
proviennent du certificat EN ISO 9806 / Solar Keymark du capteur.

Convention Python (patron ThermodynamicCycles) :
    Inlet  = fluide caloporteur entrant (port_a, F > 0 ; ex. 'water' ou glycol)
    Outlet = fluide sortant rechauffe (F = Inlet.F)
Meteo (scalaires) : G (eclairement) et Ta (ambiante).

OPTIONS (08/12/2026, defauts inchanges bit pour bit) :
  * ``temperature_basis`` : 'mean' (defaut, Tm, EN 12975-2) ou 'inlet' (Ti,
    admis par ISO 9806-1:1994 -- Kalogirou 2014, p. 226) ; en 'inlet', Q ne
    depend plus de To : eta = eta0 K_theta - a1 (Ti-Ta)/G - a2 (Ti-Ta)^2/G.
  * ``K_theta`` : modificateur d'angle d'incidence applique a eta0
    (defaut 1,0 : incidence normale), Kalogirou eq. (4.24)-(4.25).

VALIDATION (test/ThermodynamicCycles/test_solar_collector_kalogirou_ex4_2.py, 08/12/2026)
---------------------------------------------------------------------------------------
Kalogirou, *Solar Energy Engineering*, 2e ed. (2014)
(`kalogirou_2014`), Example 4.2, p. 244-245 (PDF 249-250)
(Table 4.3 et 4.4), relu sur la page : capteur plan 2 m2,
eta = 0,76 - 5,6 (Ti-Ta)/Gt, Ti = 50 degC, K_theta publie heure par heure.
Rejoue avec temperature_basis='inlet', a2 = 0 et le K_theta de la Table 4.4 :
12 h (Ta 35, G 950, K 0,976) : 4 468,8 kJ pour 4 460,8 (+0,18 %) ; jour
(heures a Q > 0) : 19 281,5 kJ pour 19 273,4 (+0,04 %) ; les 8 autres heures
a Q > 0 retombent sur la Table 4.4 au dixieme de kJ. Ecart : l'ouvrage arrondit
DT/Gt a 3 decimales (0,016 pour 15/950 = 0,01579). Les heures a Q < 0 sont
mises a 0 par l'ouvrage (pompe arretee) : ce n'est pas le role du capteur,
elles sont exclues de la comparaison.
Defaut 'mean' NON valide ici (aucun exemple publie detenu en Tm) ; les
coefficients par defaut (0,75 / 3,5 / 0,015) restent SANS citation.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import PropsSI
import pandas as pd


class Object:
    INTERFACE = {
        'titre': 'Capteur solaire thermique (EN ISO 9806)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'area_m2', 'l': "Surface d'ouverture", 'u': 'm2', 'defaut': 2.0},
            {'k': 'eta0', 'l': 'Rendement optique', 'u': '-', 'defaut': 0.75},
            {'k': 'a1', 'l': 'Coefficient de pertes linéaires', 'u': 'W/m2/K', 'defaut': 3.5},
            {'k': 'a2', 'l': 'Coefficient de pertes quadratiques', 'u': 'W/m2/K2', 'defaut': 0.015},
            {'k': 'K_theta', 'l': "Modificateur d'angle d'incidence", 'u': '-', 'defaut': 1.0},
            {'k': 'G', 'l': 'Éclairement global dans le plan', 'u': 'W/m2', 'defaut': 1000.0},
            {'k': 'Ta_degC', 'l': 'Température ambiante', 'u': '°C', 'defaut': 20.0},
        ],
        'choix': [
            {'k': 'temperature_basis', 'l': 'Température de référence des pertes', 'options': ['mean', 'inlet'], 'defaut': 'mean'},
        ],
        'resultats': [
            {'k': 'Q_flow', 'l': 'Puissance utile', 'u': 'W'},
            {'k': 'eta', 'l': 'Rendement instantané', 'u': '-'},
            {'k': 'To_degC', 'l': 'Température de sortie', 'u': '°C'},
            {'k': 'Tm_degC', 'l': 'Température moyenne du fluide', 'u': '°C'},
            {'k': 'stagnation_degC', 'l': 'Température de stagnation', 'u': '°C'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()    # caloporteur
        self.Outlet = FluidPort()

        # --- Geometrie et coefficients (EN ISO 9806) ---
        self.area_m2 = 2.0          # surface d'ouverture
        self.eta0 = 0.75            # rendement optique
        self.a1 = 3.5               # W/m2-K (pertes lineaires)
        self.a2 = 0.015             # W/m2-K2 (pertes quadratiques)
        self.temperature_basis = 'mean'  # 'mean' (Tm, EN 12975-2) ou 'inlet' (Ti, ISO 9806-1)
        self.K_theta = 1.0          # modificateur d'angle d'incidence (1 = incidence normale)

        # --- Meteo ---
        self.G = 1000.0             # eclairement global dans le plan (W/m2)
        self.Ta_degC = 20.0         # temperature ambiante

        # --- Sorties ---
        self.Q_flow = None          # W utiles transmis au fluide
        self.eta = None             # rendement instantane
        self.To_degC = None
        self.Tm_degC = None
        self.dT_K = None            # Tm - Ta
        self.stagnation_degC = None # To si mdot -> 0 (Q=0)
        self.df = []

    def _q_optique(self, Ti, To):
        if self.temperature_basis == 'inlet':
            T_ref = Ti
        elif self.temperature_basis == 'mean':
            T_ref = 0.5 * (Ti + To)
        else:
            raise ValueError("temperature_basis : 'mean' ou 'inlet' attendu")
        dT = T_ref - self.Ta_degC
        return self.area_m2 * (self.eta0 * self.K_theta * self.G - self.a1 * dT - self.a2 * dT * dT)

    def calculate(self):
        P = self.Inlet.P if self.Inlet.P is not None else 101325.0
        Ti = self.Inlet.T - 273.15 if self.Inlet.T is not None else None
        if Ti is None:
            raise ValueError("SolarThermalCollector: fluide entrant (Inlet) non defini")

        self.Outlet.fluid = self.Inlet.fluid
        self.Outlet.F = self.Inlet.F
        self.Outlet.P = self.Inlet.P

        cp = PropsSI('C', 'T', self.Inlet.T, 'P', P, self.Inlet.fluid)

        # --- Temperature de stagnation (Q optique = 0 : eta0 G = a1 dT + a2 dT^2) ---
        # dT = (-a1 + sqrt(a1^2 + 4 a2 eta0 G)) / (2 a2)
        if self.a2 > 0:
            dT_stag = (-self.a1 + (self.a1 ** 2 + 4 * self.a2 * self.eta0 * self.K_theta * self.G) ** 0.5) / (2 * self.a2)
        else:
            dT_stag = self.eta0 * self.K_theta * self.G / self.a1 if self.a1 > 0 else float('inf')
        self.stagnation_degC = self.Ta_degC + dT_stag

        if self.Inlet.F is None or self.Inlet.F <= 0:
            # pas de debit : le capteur monte a la stagnation, Q utile nul
            self.To_degC = self.stagnation_degC
            self.Q_flow = 0.0
        else:
            # bissection sur To : equilibre Q_optique(To) = mdot cp (To - Ti)
            lo, hi = Ti - 5.0, self.stagnation_degC + 1.0
            for _ in range(80):
                To = 0.5 * (lo + hi)
                f = self._q_optique(Ti, To) - self.Inlet.F * cp * (To - Ti)
                if f > 0:      # gain optique > gain fluide -> To doit monter
                    lo = To
                else:
                    hi = To
            self.To_degC = 0.5 * (lo + hi)
            self.Q_flow = self.Inlet.F * cp * (self.To_degC - Ti)

        self.Tm_degC = 0.5 * (Ti + self.To_degC)
        self.dT_K = self.Tm_degC - self.Ta_degC
        denom = self.area_m2 * self.G
        self.eta = self.Q_flow / denom if denom > 0 else 0.0

        # enthalpie de sortie
        self.Outlet.h = PropsSI('H', 'T', self.To_degC + 273.15, 'P', self.Outlet.P, self.Outlet.fluid)

        self.df = pd.DataFrame(
            {'SolarThermalCollector': [
                self.Timestamp,
                round(Ti, 3),
                round(self.To_degC, 3),
                round(self.Ta_degC, 3),
                round(self.G, 1),
                round(self.eta, 4),
                round(self.Q_flow, 2),
                round(self.Q_flow / self.area_m2, 2) if self.area_m2 else None,
                round(self.stagnation_degC, 2),
            ]},
            index=['Timestamp', 'T_entree_degC', 'T_sortie_degC', 'T_ambiante_degC',
                   'Eclairement_W_m2', 'Rendement', 'Q_utile_W', 'Q_par_m2_W',
                   'T_stagnation_degC'])
