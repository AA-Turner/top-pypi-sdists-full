"""MVR -- recompression mecanique de vapeur, composee de sous-modeles existants.

Le modele est un **compose**, a la maniere de `Chiller` : il assemble
`Compressor` (la recompression) et `Condenser` (la condensation de la vapeur
recompressee), branches par `Fluid_connect`. Aucune equation de thermodynamique
n'est reecrite ici : proprietes, compression isentropique corrigee du rendement,
rendement polytropique (`eta_poly`) et refus de la compression humide viennent
du `Compressor` existant.

Reference : R. Gicquel, "Energy Systems", chap. 17, section "Mechanical vapor
compression".

    Compressor.Inlet  <- vapeur saturee a P_evap (ou etat impose sur le port)
    Compressor.HP     =  P_sat(T_sat(P_evap) + dT_lift)
    Condenser.Inlet   <- Compressor.Outlet

    W_comp = Compressor.Q_comp                          (W)
    h45    = Compressor.Outlet.h - Condenser.Outlet.h    (condensation reelle)
    ratio  = (Compressor.Outlet.h - Compressor.Inlet.h) / h45

Les compresseurs de ce depot travaillent a **pression de refoulement imposee**
(aucun ne compresse a debit impose) : un MVR qui doit pulser un debit donne se
resout par la boucle de vapeur complete (evaporateur -> compresseur ->
condenseur -> detente). Imposer `F` a l'aspiration avec du liquide ne vaporise
pas (verifie le 2026-11-26 : 0,03 kW au lieu de la latente).

Ports (contrat de `Compressor`) : `Inlet` et `Outlet`, tous deux alimentes.
"""

from ThermodynamicCycles.Compressor import Compressor
from ThermodynamicCycles.Condenser import Condenser
from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.results_frame import stamp
import pandas as pd

#: Au-dela de cette elevation de temperature de saturation, ce n'est plus une
#: recompression : Gicquel (ch. 17) la situe a quelques kelvins (5-6 C).
DT_LIFT_MAX = 30.0


class Object:
    """Recompression mecanique de vapeur (compresseur + condenseur).

    VALIDATION (09/12/2026, VA103) -- PARTIELLE : Gicquel, *Energy Systems*
    (2021), ch. 17. Texte p. 479 (Fig. 17.11, dessalement) : « compressor
    power is only 35 kW » -> 35 kW a 4 kW pres ; Fig. 17.7 p. 477
    (evapoconcentration) : 14,4 kW lu sur le synoptique, a 1,5 kW pres. Le
    livre ne publie pas les etats du cycle en tableau : tolerances larges,
    non resserrables. Test : test/ThermodynamicCycles/test_MVR_compose.py.
    """

    INTERFACE = {'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 1, 't_c': 110, 'p_bar': 1.01325}], 'titre': 'Recompression mécanique de vapeur (CMV)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'mdot_vapor', 'l': 'Débit de vapeur', 'u': 'kg/s', 'defaut': 1.0}, {'k': 'P_evap_bar', 'l': "Pression d'évaporation", 'u': 'bar', 'defaut': 1.0}, {'k': 'dT_lift_degC', 'l': 'Élévation de température de saturation', 'u': 'K', 'defaut': 5.5}, {'k': 'eta_is', 'l': 'Rendement isentropique', 'u': '', 'defaut': 0.75}, {'k': 'eta_poly', 'l': 'Rendement polytropique (prioritaire)', 'u': '', 'defaut': None}, {'k': 'subcooling', 'l': 'Sous-refroidissement du condenseur', 'u': 'K', 'defaut': 0.0}, {'k': 'fluid', 'l': 'Fluide', 'u': '', 'defaut': 'water'}], 'choix': [], 'resultats': [{'k': 'W_comp_kW', 'l': 'Puissance du compresseur', 'u': 'kW'}, {'k': 'Q_cond_kW', 'l': 'Puissance au condenseur', 'u': 'kW'}, {'k': 'P_discharge_bar', 'l': 'Pression de refoulement', 'u': 'bar'}, {'k': 'T_condensation_degC', 'l': 'Température de condensation', 'u': '°C'}, {'k': 'W_specific_kWh_per_t', 'l': 'Consommation spécifique', 'u': 'kWh/t'}, {'k': 'Overheat_discharge_K', 'l': 'Surchauffe au refoulement', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp = None           # None -> horodate au premier calculate()
        # Sous-modeles, comme Chiller (COMP / COND)
        self.COMP = Compressor.Object()
        self.COND = Condenser.Object()
        # Ports (alimentes par calculate)
        self.Inlet = self.COMP.Inlet     # vapeur a recomprimer
        self.Outlet = self.COMP.Outlet   # vapeur recompressee
        # Entrees
        self.mdot_vapor = None          # kg/s (facultatif si Inlet porte un etat)
        self.P_evap_bar = 1.0
        self.dT_lift_degC = 5.5
        self.eta_is = 0.75
        self.subcooling = 0.0           # sous-refroidissement du condenseur (K)
        self.eta_poly = None            # rendement polytropique (prioritaire)
        self.fluid = 'water'

    def _entree(self):
        """Etat d'aspiration : etat impose sur `Inlet`, sinon vapeur saturee a P_evap."""
        port = self.COMP.Inlet
        if port.P is not None and port.h is not None:
            if port.F is None and self.mdot_vapor is not None:
                port.F = float(self.mdot_vapor)
            if port.F is None:
                raise ValueError("MVR : le port `Inlet` porte un etat mais pas de debit (F).")
            if port.F <= 0:
                raise ValueError(
                    "MVR : le debit d'aspiration doit etre > 0 (recu F=%r) ; "
                    "un debit nul ou negatif publierait une puissance fausse." % (port.F,))
            self.fluid = port.fluid
            return port
        if self.mdot_vapor is None:
            raise ValueError(
                "MVR : donner `mdot_vapor` (kg/s) ou un etat complet sur `Inlet` "
                "(fluid, P, h) ; aucun des deux n'est fourni.")
        if self.mdot_vapor <= 0:
            raise ValueError("MVR : `mdot_vapor` doit etre > 0 (recu %r)." % (self.mdot_vapor,))
        if self.P_evap_bar <= 0:
            raise ValueError("MVR : `P_evap_bar` doit etre > 0 (recu %r)." % (self.P_evap_bar,))
        P = self.P_evap_bar * 1e5
        try:
            ThermoPropsSI('T', 'P', P, 'Q', 1, self.fluid)
        except Exception as exc:
            raise ValueError(
                "MVR : `P_evap_bar` = %r n'a pas de vapeur saturee pour %s "
                "(au-dela du point critique ?)" % (self.P_evap_bar, self.fluid)) from exc
        port.fluid = self.fluid
        port.P = P
        port.h = ThermoPropsSI('H', 'P', P, 'Q', 1, self.fluid)
        port.F = float(self.mdot_vapor)
        return port

    def calculate(self):
        stamp(self)
        if not (0 < self.eta_is <= 1):
            raise ValueError("MVR : 0 < eta_is <= 1 (recu %r)." % (self.eta_is,))
        if self.dT_lift_degC <= 0:
            raise ValueError("MVR : dT_lift_degC doit etre > 0 (recu %r)."
                             % (self.dT_lift_degC,))
        if self.dT_lift_degC > DT_LIFT_MAX:
            raise ValueError(
                "MVR : dT_lift_degC = %r K depasse %.0f K ; au-dela ce n'est plus une "
                "recompression (Gicquel ch.17 : quelques kelvins) -- utiliser "
                "`Compressor` seul." % (self.dT_lift_degC, DT_LIFT_MAX))
        port = self._entree()
        T_suc = ThermoPropsSI('T', 'P', port.P, 'H', port.h, port.fluid)
        try:
            P_dis = ThermoPropsSI('P', 'T', T_suc + self.dT_lift_degC, 'Q', 1, port.fluid)
        except Exception as exc:
            raise ValueError(
                "MVR : T_sat + dT_lift = %.2f K sort du domaine de vapeur saturee de %s."
                % (T_suc + self.dT_lift_degC, port.fluid)) from exc

        self.COMP.Inlet.fluid = port.fluid
        self.COMP.Inlet.P, self.COMP.Inlet.h, self.COMP.Inlet.F = port.P, port.h, port.F
        self.COMP.HP = P_dis
        self.COMP.HP_bar = P_dis / 1e5
        self.COMP.Tcond_degC = None
        self.COMP.eta_is = self.eta_is
        self.COMP.eta_poly = self.eta_poly
        self.COMP.Tdischarge_target = None
        self.COMP.Timestamp = self.Timestamp
        self.COMP.calculate()

        self.COND.subcooling = self.subcooling
        Fluid_connect(self.COND.Inlet, self.COMP.Outlet)
        self.COND.Timestamp = self.Timestamp
        self.COND.calculate()

        h_suc, h_dis, h_cond = self.COMP.Inlet.h, self.COMP.Outlet.h, self.COND.Outlet.h
        h45 = h_dis - h_cond
        if h45 <= 0:
            raise ValueError(
                "MVR : pas de chaleur latente a recuperer (h3 %.1f, h5 %.1f J/kg) ; "
                "verifier dT_lift_degC et la pression." % (h_dis, h_cond))
        F = self.COMP.Inlet.F
        self.P_discharge_bar = self.COMP.HP / 1e5
        self.T_suction_degC = T_suc - 273.15
        self.dh_comp_kJ_kg = (h_dis - h_suc) / 1e3
        self.Lv_discharge_kJ_kg = h45 / 1e3
        self.W_comp_kW = self.COMP.Q_comp / 1e3
        self.ratio_h23_h45 = (h_dis - h_suc) / h45
        self.W_specific_kWh_per_t = self.W_comp_kW / (F * 3.6)
        self.Q_cond_kW = self.COND.Q_cond / 1e3
        self.T_condensation_degC = self.COND.Tl_sat - 273.15
        T_dis = ThermoPropsSI('T', 'P', P_dis, 'H', h_dis, port.fluid)
        self.Overheat_discharge_K = T_dis - self.COND.Tl_sat

        self.Outlet.fluid = self.COMP.Outlet.fluid
        self.Outlet.P = self.COMP.Outlet.P
        self.Outlet.h = self.COMP.Outlet.h
        self.Outlet.F = self.COMP.Outlet.F
        self.Outlet.T = T_dis
        self.df = pd.DataFrame(
            {'MVR': [self.Timestamp, round(F, 4), round(self.P_evap_bar, 4),
                     round(self.P_discharge_bar, 4), round(self.dT_lift_degC, 2),
                     round(self.eta_is, 3), round(self.dh_comp_kJ_kg, 2),
                     round(self.Lv_discharge_kJ_kg, 1), round(self.W_comp_kW, 2),
                     round(self.ratio_h23_h45 * 100, 2), round(self.W_specific_kWh_per_t, 2)]},
            index=['Timestamp', 'vapor_kg_s', 'P_evap_bar', 'P_discharge_bar', 'dT_lift_C',
                   'eta_is', 'dh_comp_kJ_kg', 'Lv_discharge_kJ_kg', 'W_comp_kW',
                   'h23_h45_pct', 'W_kWhe_per_t'])
        return self

