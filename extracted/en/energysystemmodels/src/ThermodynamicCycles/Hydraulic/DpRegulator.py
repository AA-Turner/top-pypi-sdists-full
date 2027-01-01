"""DpRegulator -- regulateur de pression differentielle (STAP / STAM IMI TA).

MODELE AJOUTE en 2026-09 (boucle autonome, it. 6). `TA_Valve` porte deja les
Kv MAX des STAP / STAM / STAP-R (documentation IMI TA citee dans TA_Valve),
mais les traite en vanne pleinement ouverte : la CONSIGNE n'existait nulle
part. Ce modele l'ajoute.

PRINCIPE
--------
Un regulateur de delta p maintient constante la pression differentielle entre
sa sortie et un point de reference aval (capillaire relie a la vanne
partenaire STAM, ou au retour de la colonne) :

    P_out - P_return = dp_setpoint          tant que la pression le permet

Il absorbe pour cela une perte  dp_reg = P_in - P_return - dp_setpoint.
Quand cette perte serait INFERIEURE a sa perte propre a pleine ouverture
dp_open = (Q / Kv_max)^2 . 1e5, il est ouvert en grand et ne regule plus :

    dp_reg = max( dp_open,  P_in - P_return - dp_setpoint )

C'est la meme equation continue par morceaux que `network.DpRegulatorElement`,
ou la pression de reference est celle du noeud d'arrivee de la branche. Ici,
avec des ports, la reference doit etre FOURNIE (`p_return`, Pa) ; sans elle
le regulateur est evalue pleinement ouvert et `regulating` vaut None.

Convention Python :
    Inlet  -> port amont
    Outlet -> port aval (pression regulee)
    Parametres : dn (cle STAP/STAM de TA_Valve, donne Kv_max) OU kv_max,
                 dp_setpoint (Pa), p_return (Pa ou None)
"""

import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


def regulator_types():
    """Cles STAP / STAM / STAP-R du catalogue TA_Valve (Kv max tabule)."""
    from ThermodynamicCycles.Hydraulic import TA_Valve
    kv = TA_Valve.Object().kv_values
    return sorted(k for k in kv if k.startswith(("STAP", "STAM")))


def kv_max_of(dn):
    from ThermodynamicCycles.Hydraulic import TA_Valve
    kv = TA_Valve.Object().kv_values
    if dn not in kv or not dn.startswith(("STAP", "STAM")):
        raise ValueError("type de regulateur inconnu %r (STAP / STAM / STAP-R "
                         "attendus) ; disponibles : %s" % (dn, ", ".join(regulator_types())))
    return max(v for _, v in kv[dn])


def regulator_dp(dp_open, p_in, p_return, dp_setpoint):
    """dp absorbe par le regulateur ; rend (dp, regulating)."""
    if p_return is None or p_in is None:
        return dp_open, None
    wanted = p_in - p_return - dp_setpoint
    return (wanted, True) if wanted > dp_open else (dp_open, False)


class Object(TwoPortPressureMixin):
    #: le regulateur IMPOSE sa perte (consigne) : pas d'adaptation au fluide
    FLUID_REGIME_ADAPT = False
    INTERFACE = {'titre': 'Régulateur de pression différentielle', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'dn', 'l': 'Référence de vanne (Kv max)', 'u': '', 'defaut': 'STAP-DN25'}, {'k': 'kv_max', 'l': 'Kv maximal (si pas de référence)', 'u': 'm³/h', 'defaut': None}, {'k': 'dp_setpoint', 'l': 'Consigne de pression différentielle', 'u': 'Pa', 'defaut': 20000.0}, {'k': 'p_return', 'l': 'Pression au point de référence', 'u': 'Pa', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'q', 'l': 'Débit volumique', 'u': 'm³/h'}, {'k': 'Kv_max', 'l': 'Kv maximal', 'u': ''}, {'k': 'dp_open', 'l': 'Perte de charge pleine ouverture', 'u': 'Pa'}, {'k': 'regulating', 'l': 'En régulation', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.dn = "STAP-DN25"        # cle TA_Valve -> Kv max ; None -> kv_max direct
        self.kv_max = None           # m3/h, utilise si dn est None
        self.dp_setpoint = 20e3      # Pa (20 kPa, plage courante STAP 10-60 kPa)
        self.p_return = None         # Pa, pression au point de reference (capillaire)

        # Sorties
        self.rho = None
        self.q = None                # m3/h
        self.Kv_max = None
        self.dp_open = None
        self.delta_P = None
        self.regulating = None
        self.df = []

        self._wire_pressure_callbacks()

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0
        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.q = m * 3600.0 / self.rho
        self.Kv_max = kv_max_of(self.dn) if self.dn is not None else float(self.kv_max)
        if self.Kv_max is None or self.Kv_max <= 0:
            raise ValueError("Kv_max doit etre > 0 (dn ou kv_max)")
        self.dp_open = (self.q / self.Kv_max) ** 2 * 1e5
        self.delta_P, self.regulating = regulator_dp(
            self.dp_open, self.Inlet.P, self.p_return, float(self.dp_setpoint))

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'DpRegulator': [self.Timestamp, fluid, m, self.q, self.dn, self.Kv_max,
                             self.dp_setpoint, self.p_return, self.dp_open,
                             self.delta_P, self.regulating, self.Outlet.P]},
            index=['Timestamp', 'fluid', 'F_kgs', 'Q_m3h', 'dn', 'Kv_max',
                   'dp_setpoint_Pa', 'p_return_Pa', 'dp_open_Pa', 'dP_Pa',
                   'regulating', 'P_out_Pa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        info = ["%s  Kv max %.1f" % (self.dn or "-", self.Kv_max or 0.0),
                "Consigne: %.1f kPa" % (self.dp_setpoint / 1e3),
                "Regule: %s" % self.regulating]
        return dict(dp_series=[("delta_P", "Régulateur de Δp")],
                    set_flow=lambda mdl, F: setattr(mdl.Inlet, "F", F),
                    get_flow=lambda mdl: mdl.Inlet.F, area=None,
                    title="Courbe - Régulateur de Δp %s" % (self.dn or ""), info=info)

    def Plot(self):
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
