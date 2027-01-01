"""RefrigerationBangBang -- groupe froid avec commande tout-ou-rien hysteretique
(Modelica VolBal.GroupeFrig).

Logique :
  - quand T_mesure >= T_opening : groupe DEMARRE (P_f := P_f_opening)
  - quand T_mesure <= T_closing : groupe ARRETE (P_f := 0)
  - entre les deux : etat conserve (hysteresis)

Convention :
  - T_opening > T_closing (ex : -39 et -40 degC pour une chambre froide) ;
    des seuils égaux ou inversés sont refusés (ValueError)
  - P_f_opening : puissance frigorifique (W) lorsque le groupe tourne

Le composant lit T (du ColdStorageTank) et publie P_f (vers le tank).

PAS DE TEMPS ET NOMBRE DE DÉMARRAGES
------------------------------------
``calculate()`` n'agit qu'une fois par pas : la température dépasse les seuils
avant d'être lue et le cycle s'allonge. ``advance(tank)`` avance l'ensemble
régulateur + ``ColdStorageTank`` d'un pas ``tank.t`` :
  * ``step_cutting = False`` (défaut) : une lecture par pas, résultat identique
    au bit près à l'enchaînement manuel calculate() / tank.calculate() ;
  * ``step_cutting = True`` : le pas est coupé à l'instant où le seuil est
    franchi. dT/dt est constant entre deux commutations, l'instant est exact.

VALIDATION (test/Reference/test_vb27_37_va115_corrections.py) : solution exacte
du bilan, période = m Cp dT/(P - Q) + m Cp dT/Q = 291,9 s pour 0,06 m3 de
saumure, bande 1 K, 2 kW d'apports, 3 kW de froid, soit 12,33 démarrages/h.
Une lecture par pas : 10,0 à 30 s, 12,0 à 5 s. Pas coupé : 12,33 à 5, 30 et
300 s. Énergie et temps de marche sont justes dans tous les cas.
LIMITE : ni durée minimale de marche, ni anti-court-cycle.
"""

import pandas as pd


class Object:
    INTERFACE = {'titre': 'Régulation tout-ou-rien d’un groupe froid', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'T_opening', 'l': 'Température de démarrage', 'u': 'K', 'defaut': 234.15}, {'k': 'T_closing', 'l': 'Température d’arrêt', 'u': 'K', 'defaut': 233.15}, {'k': 'P_f_opening', 'l': 'Puissance frigorifique en marche', 'u': 'W', 'defaut': 3000.0}, {'k': 'T_measured', 'l': 'Température mesurée', 'u': 'K', 'defaut': 233.15}], 'choix': [], 'resultats': [{'k': 'P_f_out', 'l': 'Puissance frigorifique délivrée', 'u': 'W'}, {'k': 'is_on', 'l': 'En marche', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        # Parametres
        self.T_opening = 273.15 - 39.0     # K -- demarrage
        self.T_closing = 273.15 - 40.0     # K -- arret
        self.P_f_opening = 3000.0          # W

        # Etat persistent (relais bistable)
        self.is_on = False                 # False = arrete, True = en marche

        # Inputs
        self.T_measured = 273.15 - 40.0    # K (a actualiser avant calculate())

        # Sorties
        self.P_f_out = 0.0                 # W (vers le tank)
        self.df = []

        # Option et bilan de advance()
        self.step_cutting = False          # True : pas coupe au franchissement du seuil
        self.on_time = 0.0                 # s, marche pendant le dernier pas
        self.n_transitions = 0             # commutations pendant le dernier pas
        self.T_step_min = None             # K, extremes en fin de (sous-)pas
        self.T_step_max = None

    def _verifier_seuils(self):
        if not self.T_opening > self.T_closing:
            self.P_f_out = 0.0
            self.on_time, self.n_transitions = 0.0, 0
            self.T_step_min = self.T_step_max = None
            self.df = []
            raise ValueError(
                "RefrigerationBangBang : la temperature de demarrage T_opening (%r K) "
                "doit etre superieure a la temperature d'arret T_closing (%r K)"
                % (self.T_opening, self.T_closing))

    def advance(self, tank):
        """Avance ``tank`` (ColdStorageTank) de ``tank.t`` secondes sous régulation.

        Publie ``on_time``, ``n_transitions``, ``T_step_min`` et ``T_step_max``.
        ``tank.t`` est rendu inchangé."""
        self._verifier_seuils()
        pas = reste = tank.t
        self.on_time, self.n_transitions = 0.0, 0
        temperatures = []
        try:
            while reste > 0.0:
                avant = self.is_on
                self.T_measured = tank.T
                self.calculate()
                self.n_transitions += int(self.is_on != avant)
                duree, seuil = reste, None
                if self.step_cutting:
                    pente = (tank.Q_air - self.P_f_out) / (tank.rho * tank.V * tank.Cp)
                    vise = self.T_closing if self.is_on else self.T_opening
                    # seul un seuil VERS lequel la temperature evolue peut etre franchi
                    if (pente < 0.0) if self.is_on else (pente > 0.0):
                        franchissement = (vise - tank.T) / pente
                        if franchissement <= reste:
                            duree, seuil = franchissement, vise
                tank.t = duree
                tank.Q_f_in = self.P_f_out
                tank.calculate()
                if seuil is not None:
                    tank.T = seuil         # exact, sans l'arrondi de T + t.dT/dt
                if self.is_on:
                    self.on_time += duree
                temperatures.append(tank.T)
                reste -= duree
        finally:
            tank.t = pas
        self.T_step_min, self.T_step_max = min(temperatures), max(temperatures)

    def calculate(self):
        self._verifier_seuils()
        # Mise a jour de l'etat selon hysteresis
        if not self.is_on and self.T_measured >= self.T_opening:
            self.is_on = True
        elif self.is_on and self.T_measured <= self.T_closing:
            self.is_on = False

        self.P_f_out = self.P_f_opening if self.is_on else 0.0

        self.df = pd.DataFrame(
            {'RefrigerationBangBang': [self.Timestamp,
                                       self.T_measured - 273.15,
                                       self.T_opening - 273.15,
                                       self.T_closing - 273.15,
                                       self.is_on, self.P_f_out]},
            index=['Timestamp', 'T_meas_degC', 'T_open_degC', 'T_close_degC',
                   'is_on', 'P_f_W'])
