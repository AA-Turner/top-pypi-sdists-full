"""ColdStorageTank -- chambre/ballon froid avec apport thermique et groupe froid
(Modelica VolBal.Ballon).

Modele simplifie d'une enceinte refrigeree :
- masse thermique m = rho * V (eau/saumure equivalente)
- apport thermique externe Q_air (W) -- pertes parois, infiltrations, etc.
- extraction par groupe froid Q_f (W) -- positif quand le groupe est ON

Bilan d'energie (forme reduite) :
    m * Cp * dT/dt = Q_air - Q_f

Cette ecriture est mathematiquement equivalente a la formulation Modelica :
    m*Cp*der(T) = -Qf + debit*Cp*(Te-T)
    avec  Te = T + Q_air/(debit*Cp)  =>  debit*Cp*(Te-T) = Q_air

Etat persistent : T (Kelvin), updates par Euler explicite a chaque calculate().

VALIDATION (test/ThermodynamicCycles/test_cold_storage_ashrae_pulldown.py, 08/12/2026)
------------------------------------------------------------------------------------
ASHRAE Handbook Refrigeration (2018) (`ashrae_refrigeration_2018`), ch. 13
« Secondary Coolants », Example 1 « Pulldown Time », p. 13.4-13.5, relu sur
la page : circuit de saumure ramene de 37,8 a -6,7 degC ; chaleur totale a
evacuer et puissance nette de mise en froid tabulees (Fig. 3 et 4).
  * 37,8 -> 21,1 degC : 33,27 - 20,76 = 12,51 GJ, puissance nette lineaire
    105,1 -> 103,6 kW (moyenne 104,35) : publie 33,3 h. Rejoue avec
    m Cp = 12,51 GJ / 16,7 K, Q_air = 0 (la puissance publiee est deja NETTE
    des apports), Q_f = 104,35 kW, pas de 60 s : 33,32 h.
  * 21,1 -> -6,7 degC : q = 54,868 + 1,713 t + 0,02880 t^2 (kW), 20,76 GJ :
    publie 88,2 h (« correct answer », chaleur par degre variable). Rejoue
    avec m Cp CONSTANT = 20,76 GJ / 27,8 K et Q_f = q(T) a chaque pas :
    86,8 h (-1,6 %) -- ecart de la masse thermique constante du modele
    (l'ouvrage lisse la chaleur evacuee par un polynome en T).
Aucune modification du calcul. Scene « Mise en froid d'une saumure (ASHRAE
Refrigeration 2018 ch. 13) » (famille 2), noeud chambre froide bang-bang.
"""

import pandas as pd

from ThermodynamicCycles.recalcul import refuser


class Object:
    INTERFACE = {'titre': 'Bac de stockage de froid (saumure)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'V', 'l': 'Volume thermique équivalent', 'u': 'm³', 'defaut': 0.06}, {'k': 'rho', 'l': 'Masse volumique', 'u': 'kg/m³', 'defaut': 1060.0}, {'k': 'Cp', 'l': 'Capacité thermique massique', 'u': 'J/kg/K', 'defaut': 3060.0}, {'k': 'Q_air', 'l': 'Apport thermique externe', 'u': 'W', 'defaut': 2000.0}, {'k': 'Q_f_in', 'l': 'Puissance frigorifique du groupe', 'u': 'W', 'defaut': 0.0}, {'k': 't', 'l': 'Pas de temps', 'u': 's', 'defaut': 60.0}], 'choix': [], 'resultats': [{'k': 'T', 'l': 'Température du bac', 'u': 'K'}, {'k': 'dT_dt', 'l': 'Vitesse de variation de température', 'u': 'K/s'}, {'k': 'm', 'l': 'Masse de saumure', 'u': 'kg'}]}

    def __init__(self):
        self.Timestamp = None

        # Parametres physiques
        self.V = 60e-3             # m3 (volume thermique equivalent)
        self.rho = 1060.0          # kg/m3 (saumure typique)
        self.Cp = 3060.0           # J/kg/K
        self.Q_air = 2000.0        # W (apport thermique externe constant ou variable)

        # Pas de temps
        self.t = 60.0              # s

        # Inputs externes (a actualiser avant calculate())
        self.Q_f_in = 0.0          # W (cooling du groupe froid, >= 0)

        # Etat persistent
        self.T = 273.15 - 40.0     # K (init -40 degC)

        # Sorties
        self.m = None
        self.dT_dt = None
        self.df = []

    def _refuser(self, message):
        # T est l'etat du bac, pas un resultat a effacer
        refuser(self, "ColdStorageTank : " + message, sorties=(), sauf=('T',))

    def calculate(self):
        for nom in ('V', 'rho', 'Cp'):
            if not getattr(self, nom) > 0:
                self._refuser("%s = %r, valeur > 0 attendue" % (nom, getattr(self, nom)))
        if not self.Q_f_in >= 0:
            self._refuser("Q_f_in = %r W, puissance frigorifique >= 0 attendue (un apport de chaleur "
                          "se saisit dans Q_air)" % (self.Q_f_in,))
        # masse thermique
        self.m = self.rho * self.V

        # bilan energie : m*Cp * dT/dt = Q_air - Q_f
        self.dT_dt = (self.Q_air - self.Q_f_in) / (self.m * self.Cp)

        # Euler explicite
        self.T += self.t * self.dT_dt

        self.df = pd.DataFrame(
            {'ColdStorageTank': [self.Timestamp, self.T - 273.15,
                                 self.Q_air, self.Q_f_in,
                                 self.dT_dt * 60, self.m, self.V * 1000]},
            index=['Timestamp', 'T_degC', 'Q_air_W', 'Q_f_W',
                   'dT_dt_K_per_min', 'm_kg', 'V_L'])
