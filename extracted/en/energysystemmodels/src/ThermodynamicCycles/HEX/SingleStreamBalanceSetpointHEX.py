from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd
from datetime import datetime
from ThermodynamicCycles.results_frame import stamp, tableaux_demandes
from ThermodynamicCycles.HEX.stream_table import completer, lignes_courant


#: titre de l'etat sature vise en sortie
SATURATED_STATES = {'saturated_vapor': 1, 'saturated_liquid': 0}


def saturated_outlet(P, fluid, state, delta_T=0.0):
    """Etat de sortie defini par la saturation a la pression `P` (Pa) : calcul COMMUN de
    l'evaporateur (vapeur + surchauffe), du condenseur (liquide - sous-refroidissement), du
    desurchauffeur (vapeur saturee) et de la consigne `outlet_state` de l'echangeur monofluide
    (VB167, 24/12/2026 : une seule ecriture de ce bilan).

    `state` : 'saturated_vapor' ou 'saturated_liquid' ; `delta_T` (K, >= 0) : surchauffe pour la
    vapeur, sous-refroidissement pour le liquide. Rend (T_sat, h_sat, s_sat, T, h, s) en K, J/kg,
    J/kg/K. A ecart nul la sortie est lue par le titre : a saturation le couple (P, T) est ambigu
    et CoolProp le refuse.
    """
    if state not in SATURATED_STATES:
        raise ValueError("saturated_outlet : state = %r inconnu ('saturated_vapor' ou "
                         "'saturated_liquid')" % (state,))
    q = SATURATED_STATES[state]
    T_sat = ThermoPropsSI('T', 'P', P, 'Q', q, fluid)
    h_sat = ThermoPropsSI('H', 'P', P, 'Q', q, fluid)
    s_sat = ThermoPropsSI('S', 'P', P, 'Q', q, fluid)
    T = T_sat + delta_T if q else T_sat - delta_T
    if delta_T <= 1e-6:
        return T_sat, h_sat, s_sat, T, h_sat, s_sat
    return (T_sat, h_sat, s_sat, T, ThermoPropsSI('H', 'P', P, 'T', T, fluid),
            ThermoPropsSI('S', 'P', P, 'T', T, fluid))


class Object:
    """Echangeur monofluide UNIQUE (fusion de l'ancien Heater). Modes :
      - consigne de temperature : imposer `To`  -> calcule la puissance `Qth` ;
      - puissance imposee        : imposer `Qth` (ou `Q_flow_W`) -> calcule la sortie ;
      - charge partielle         : `u` * `Q_flow_nominal` (rechauffeur regule) ;
      - bilan de debit           : imposer `Qth` ET `To` -> calcule le debit `F` ;
      - sortie a saturation      : `outlet_state = 'saturated_vapor'` (desurchauffeur)
        ou `'saturated_liquid'` -> sortie saturee a la pression de sortie, calcule
        `Qth` et `To` ; `outlet_delta_T` (K) y ajoute une surchauffe (vapeur) ou un
        sous-refroidissement (liquide), comme l'evaporateur et le condenseur. Meme bilan Q = F (h_sortie - h_entree) : le desurchauffeur
        `Desuperheater.Object` est ce mode, sans perte de charge (VB167, 24/12/2026).
    Alias de compatibilite (ex-Heater) : `Q_flow_W`, `Q_flow`, `To_degC`, `u`,
    `Q_flow_nominal`.

    VALIDATION (test/Reference/test_vb178_echangeur_bilan_cengel.py, 25/12/2026, VB178)
    Y. A. Çengel et A. J. Ghajar, Heat and Mass Transfer, 5e éd. SI, McGraw-Hill, 2015, ch. 8
    (``cengel_2015``), eau prise à 2 bar (pression non donnée par le livre ; 0,05 % d'effet de 2 à 10 bar) :
    * Example 8-1 p. 484, 0,3 kg/s de 15 à 115 °C. Consigne de température : 125,83 kW pour 125,6
      (+0,18 % : enthalpie de CoolProp, cp moyen 4 194 J/kg.K, contre cp de 4 187 à 65 °C dans le livre).
      Puissance imposée de 125,6 kW : sortie à 114,82 °C pour 115 ;
    * Example 8-5 p. 502-503, 10 L/min de 15 à 65 °C (0,1654 kg/s). Consigne de température : 34,58 kW
      pour 34,6. Bilan de débit (34,6 kW et 65 °C imposés) : 0,16548 kg/s pour 0,1654, soit 10,006 L/min
      à 40 °C pour 10.
    Tolérances : 3e-3 sur 8-1, 2e-3 sur la puissance et 1e-3 sur le débit de 8-5, 0,25 K sur la sortie.
    Le mode « sortie à saturation » est validé par ``Desuperheater.Object`` (même bilan).
    """

    INTERFACE = {'titre': 'Échange thermique sur un fluide (consigne ou puissance imposée)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'To', 'l': 'Température de sortie visée', 'u': '°C', 'defaut': None}, {'k': 'Qth', 'l': 'Puissance imposée (au lieu de la température)', 'u': 'W', 'defaut': None}, {'k': 'u', 'l': 'Taux de charge (0 à 1)', 'u': '', 'defaut': None}, {'k': 'Q_flow_nominal', 'l': 'Puissance nominale', 'u': 'W', 'defaut': None}, {'k': 'P_drop', 'l': 'Perte de charge', 'u': 'Pa', 'defaut': 0}, {'k': 'outlet_delta_T', 'l': 'Surchauffe ou sous-refroidissement (sortie à saturation)', 'u': 'K', 'defaut': 0.0}], 'choix': [{'k': 'outlet_state', 'l': 'Sortie à saturation', 'options': [(None, 'Non'), ('saturated_vapor', 'Vapeur saturée'), ('saturated_liquid', 'Liquide saturé')], 'defaut': None}], 'resultats': [{'k': 'Q_flow', 'l': 'Puissance échangée', 'u': 'W'}, {'k': 'To_degC', 'l': 'Température de sortie', 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.To = None
        self.P_drop = 0
        self.Qth = None
        # consigne « sortie a saturation » : None, 'saturated_vapor' ou 'saturated_liquid'
        self.outlet_state = None
        self.outlet_delta_T = 0.0     # K : surchauffe (vapeur) ou sous-refroidissement (liquide)

        # --- mode 'rechauffeur' (fusion Heater) ---
        self.Q_flow_W = None          # puissance imposee (W) ; alias direct de Qth
        self.u = None                 # ratio de charge (0..1)
        self.Q_flow_nominal = None    # puissance nominale (W) -> Q = u * Q_flow_nominal
        # --- sorties alias (ex-Heater) ---
        self.Q_flow = None            # = Qth (W)
        self.To_degC = None           # = To (temperature de sortie, degC)
        self.Ti_degC = None

        self.df = pd.DataFrame()
        # valeurs produites par le dernier calcul (cf. calculate : idempotence)
        self._Qth_calcule = None
        self._To_calcule = None

    def calculate(self):

        stamp(self)
        # Idempotence (corrige le 10/11/2026) : `Qth` et `To` servent a la fois
        # de DONNEES (imposees par l'appelant) et de RESULTATS (ecrits par ce
        # calcul). Rappele dans une boucle (FlowsheetSolver, Bouclage), le
        # modele relisait son propre resultat du tour precedent comme une
        # donnee : avec To ET Qth renseignes, il passait en mode « debit
        # deduit » et RECALCULAIT LE DEBIT d'entree au lieu de la puissance.
        # Mesure sur le cycle combine de Gicquel (Fig. 10.5) : evaporateur
        # 102 572 kW au lieu de 88 669, debit d'eau altere, statut « converge ».
        # Une valeur que ce calcul a lui-meme produite redevient inconnue.
        if self._Qth_calcule is not None and self.Qth == self._Qth_calcule:
            self.Qth = None
        if self._To_calcule is not None and self.To == self._To_calcule:
            self.To = None
        qth_impose = self.Qth is not None
        to_impose = self.To is not None
        thermo_fluid = self._resolve_thermo_fluid_payload()

        self.Outlet.P = self.Inlet.P - self.P_drop
        self.Outlet.F = self.Inlet.F
        self.Outlet.fluid = thermo_fluid

        if self.outlet_state is not None:
            # Sortie a saturation (desurchauffeur) : l'etat de sortie est la consigne.
            if self.outlet_state not in SATURATED_STATES:
                raise ValueError("SingleStreamBalanceSetpointHEX : outlet_state = %r inconnu "
                                 "(None, 'saturated_vapor' ou 'saturated_liquid')" % (self.outlet_state,))
            if not (self.outlet_delta_T or 0.0) >= 0:
                raise ValueError("SingleStreamBalanceSetpointHEX : outlet_delta_T = %r K, ecart >= 0 "
                                 "attendu (surchauffe ou sous-refroidissement)" % (self.outlet_delta_T,))
            if qth_impose or to_impose:
                raise ValueError("SingleStreamBalanceSetpointHEX : la sortie a saturation est deja une "
                                 "consigne ; ne pas imposer en plus To ou Qth")
            _Ts, _hs, _ss, T_sortie, self.Outlet.h, s_sortie = saturated_outlet(
                self.Outlet.P, thermo_fluid, self.outlet_state, self.outlet_delta_T or 0.0)
            self.To = T_sortie - 273.15
            self.Qth = (self.Inlet.F or 0.0) * (self.Outlet.h - self.Inlet.h)
        else:
            # Mode 'rechauffeur' : sans consigne To ni Qth, la puissance vient de
            # Q_flow_W (imposee) ou de u * Q_flow_nominal (charge partielle).
            if self.Qth is None and self.To is None:
                if self.Q_flow_W is not None:
                    self.Qth = self.Q_flow_W
                elif self.u is not None and self.Q_flow_nominal is not None:
                    self.Qth = self.u * self.Q_flow_nominal

            # Debit nul/absent : pas de transfert (garde ex-Heater).
            if (self.Inlet.F is None or self.Inlet.F <= 0) and self.To is None:
                self.Outlet.h = self.Inlet.h
                self.Qth = 0.0

            if self.Outlet.F is not None and self.Outlet.F and self.To is not None and self.Qth is None:
                self.Outlet.T = self.To + 273.15
                self.Outlet.h = ThermoPropsSI('H', 'P', self.Outlet.P, 'T', self.Outlet.T, thermo_fluid)
                self.Qth = self.Inlet.F * (self.Outlet.h - self.Inlet.h)

            if self.Qth is not None and self.To is not None:
                self.Outlet.T = self.To + 273.15
                self.Outlet.h = ThermoPropsSI('H', 'P', self.Outlet.P, 'T', self.Outlet.T, thermo_fluid)
                if (self.Outlet.h - self.Inlet.h) != 0:
                    self.Inlet.F = self.Qth / (self.Outlet.h - self.Inlet.h)
                elif qth_impose:
                    self.Inlet.F = 0.0
                # sinon (26/12/2026) : Qth vient d'etre CALCULE ci-dessus, a 0 parce que le fluide
                # arrive deja a la temperature cible. Ce n'est pas une puissance imposee : le debit
                # recu traverse l'echangeur inchange. Avant, il etait mis a 0 et un appoint place
                # derriere un generateur qui couvrait toute la charge coupait le circuit.
                self.Outlet.F = self.Inlet.F

            if self.Outlet.F is not None and self.Qth is not None and self.To is None:
                self.Outlet.h = (self.Qth + self.Inlet.F * self.Inlet.h) / self.Inlet.F
                self.To = ThermoPropsSI('T', 'P', self.Outlet.P, 'H', self.Outlet.h, thermo_fluid) - 273.15

            if self.Outlet.h is None:
                if self.To is not None:
                    self.Outlet.T = self.To + 273.15
                    self.Outlet.h = ThermoPropsSI('H', 'P', self.Outlet.P, 'T', self.Outlet.T, thermo_fluid)
                    if self.Qth is None and self.Inlet.F is not None and self.Inlet.h is not None:
                        self.Qth = self.Inlet.F * (self.Outlet.h - self.Inlet.h)
                elif self.Inlet.h is not None:
                    self.Outlet.h = self.Inlet.h
                    if self.Qth is None:
                        self.Qth = 0.0

        if self.outlet_state is not None:
            # a saturation, (P, h) ne distingue pas les deux phases a l'arrondi pres : lire par le titre
            self.Outlet.S = s_sortie
        else:
            self.Outlet.S = ThermoPropsSI('S', 'P', self.Outlet.P, 'H', self.Outlet.h, thermo_fluid)
        self.Outlet.calculate_properties()

        # Alias de compatibilite (ex-Heater) : meme grandeurs, autres noms.
        self.Q_flow = self.Qth
        self.To_degC = self.To
        if self.Inlet.h is not None:
            self.Ti_degC = ThermoPropsSI('T', 'P', self.Inlet.P, 'H', self.Inlet.h, thermo_fluid) - 273.15

        # memorise ce que CE calcul a produit (et non recu) : cf. debut
        self._Qth_calcule = None if qth_impose else self.Qth
        self._To_calcule = None if to_impose else self.To

        if not tableaux_demandes():          # point fixe d'un appelant : tableau non construit
            return
        q_kw = (self.Qth / 1000) if self.Qth is not None else 0.0
        self.df = pd.DataFrame(
            {'Simple_HEX': [self.Timestamp, self.To, q_kw]},
            index=['Timestamp', 'Simple_HEX(°C)', 'hex_Qhex(kW)']
        )
        self.df = completer(self.df, lignes_courant("fluide", self.Inlet, self.Outlet, self.Qth))

    def _resolve_thermo_fluid_payload(self):
        fluid = self.Inlet.fluid
        if isinstance(fluid, dict):
            return fluid
        if isinstance(fluid, str) and fluid == 'humid_gas_mixture':
            composition = getattr(self.Inlet, 'composition', None)
            if composition:
                return {
                    'fluid': 'humid_gas_mixture',
                    'backend': 'humid_gas_mixture',
                    'composition': dict(composition),
                }
        if isinstance(fluid, str) and fluid == 'mixture':
            # Melange reel (`FluidPort.set_mixture`, gaz parfait CoolProp +
            # residuel Peng-Robinson) : sans ce payload, ThermoPropsSI passait
            # le nom 'mixture' a CoolProp, qui le refusait (10/11/2026, fumees
            # de la chaudiere de recuperation du cycle combine Gicquel Fig. 10.5).
            composition = getattr(self.Inlet, 'composition', None)
            if composition:
                return {
                    'fluid': 'mixture',
                    'backend': 'mixture',
                    'composition': dict(composition),
                    'phase': getattr(self.Inlet, '_mix_phase', 'auto'),
                    'eos': getattr(self.Inlet, '_mix_eos', 'internal'),
                }
        return fluid


SingleStreamSetpointHEX = Object
SingleStreamBalanceSetpointHEX = Object
