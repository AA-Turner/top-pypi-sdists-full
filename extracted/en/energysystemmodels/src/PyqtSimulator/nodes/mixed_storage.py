# -*- coding: utf-8 -*-
"""Nœud Ballon de stockage mélangé (MixedStorage).

Modèle dynamique : une évaluation = un pas de temps depuis la T° initiale.
Une instance neuve est créée à chaque calcul (nœud sans état persistant).

Déperdition (choix « Déperdition ») :
* « Coefficient U × S » (défaut, inchangé) : U, S et T° ambiante saisis ;
* « Port de chaleur » (2026-11-23) : socket de CHALEUR (ajoutée après la socket
  de signal), à la température du ballon, reliée à un réseau thermique (paroi,
  isolant, convection, ambiance...). Le modèle du ballon n'est pas modifié : le
  réseau vu du ballon est ramené à son équivalent ``Q = G (T - T_eq)``, obtenu en
  le résolvant à deux températures du ballon au début du pas, puis passé au
  modèle comme U·S = G et T° ambiante = T_eq. Exact pour un réseau linéaire
  (couches, convection à h donné) ; **linéarisé au début du pas** s'il contient
  du rayonnement ou de la convection naturelle (le nœud l'affiche). Le réseau est
  résolu à nouveau à la température de fin de pas pour l'affichage.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MIXED_STORAGE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Tank import MixedStorage
from ThermodynamicCycles.Connect import Fluid_connect
from PyqtSimulator.nodes.thermal_network import HeatPortMixin


@register_node(OP_NODE_MIXED_STORAGE)
class CalcNode_MixedStorage(HeatPortMixin, CalcNode):
    icon = "icons/iso_ballon_melange.svg"
    op_code = OP_NODE_MIXED_STORAGE
    op_title = "Ballon de stockage"
    content_label_objname = "calc_node_mixed_storage"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 420
    FIELDS = [
        ("v", "Volume (m³)", 1.0),
        ("rho", "Masse volumique (kg/m³)", 1000.0),
        ("tinit", "T° initiale (°C)", 12.0),
        ("tamb", "T° ambiante (°C)", 12.0),
        ("u", "Coeff U pertes (W/m²K)", 0.0),
        ("s", "Surface pertes (m²)", 3.0),
        ("dt", "Pas de temps (s)", 3600.0),
        ("qin", "Puissance nette apportée (W)", 0.0),
    ]
    _LOSS_U = "Coefficient U × S"
    _LOSS_PORT = "Port de chaleur"
    CHOICES = [("loss", "Déperdition", [_LOSS_U, _LOSS_PORT], _LOSS_U)]
    FIELD_VISIBILITY = {"tamb": ("loss", "!Port de chaleur"), "u": ("loss", "!Port de chaleur"),
                        "s": ("loss", "!Port de chaleur")}
    HEAT_PORT_CHOICE = ("loss", _LOSS_PORT)
    HEAT_SOCKET_TIP = ("Port de CHALEUR : paroi du ballon (à la température du ballon), "
                       "à relier à un réseau thermique.")
    RESULTS = [
        ("t", "T° ballon (°C)"),
        ("qstr", "Puissance stockage (kW)"),
        ("qloss", "Déperdition par le port (W)"),
        ("equiv", "Équivalent du réseau (G W/K ; T_eq °C)"),
    ]

    # --- pilotage par une série chronologique (nœud « Séries chronologiques ») ---
    # Hors simulation, une évaluation = un pas depuis la T initiale (inchangé).
    # Piloté : le ballon garde sa température d'un pas au suivant. Une
    # réévaluation sans pas armé (affichage) rejoue le DERNIER pas depuis son état
    # de départ : elle ne fait jamais avancer le ballon.
    _sim_driven = False
    _sim_dt = None
    _sim_pending = False
    _sim_T_start = None
    _sim_T_now = None

    def reset_time_state(self):
        self._sim_driven = True
        self._sim_dt = None
        self._sim_pending = False
        self._sim_T_start = self._sim_T_now = self.num("tinit")

    def arm_time_step(self, dt_s):
        self._sim_dt = max(1e-6, float(dt_s))
        self._sim_pending = True

    def time_step_pending(self):
        return bool(self._sim_pending)

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        # Instance neuve = pas d'état persistant entre évaluations.
        M = MixedStorage.Object()
        Fluid_connect(M.Inlet, a)
        M.V = self.num("v")
        M.rho = max(1e-9, self.num("rho", 1000.0))
        M.Tinit_degC = self.num("tinit")
        M.Tamb_degC = self.num("tamb")
        M.U = self.num("u")
        M.S = self.num("s")
        M.t = self.num("dt")
        M.Q_in_W = self.num("qin", 0.0)
        if self._sim_driven and self._sim_dt is not None:
            M.t = self._sim_dt
            if self._sim_pending:
                self._sim_T_start = self._sim_T_now
            M.Tinit_degC = self._sim_T_start
        port_mode = self.choice("loss", self._LOSS_U) == self._LOSS_PORT
        if port_mode:
            G, T_eq = self._network_equivalent(M.Tinit_degC)
            M.U, M.S, M.Tamb_degC = G, 1.0, T_eq
        M.calculate()
        if port_mode:
            self._thermal_T_degC = M.T_degC          # réseau résolu en fin de pas (affichage)
            from PyqtSimulator.nodes.thermal_network import solve_island
            solve_island(self)
            self.markInvalid(False)
        self._model = M                       # bus de signaux : T_degC, Qstr_kW, Ti_degC…
        if self._sim_driven and self._sim_pending:
            self._sim_T_now = M.T_degC
            self._sim_pending = False
        self.show_result("t", fmt(M.T_degC, "%.2f"))
        self.show_result("qstr", fmt(M.Qstr_kW, "%.3f"))
        if port_mode:
            self.show_result("qloss", fmt(self._thermal_loss_W, "%.2f"))
            self.show_result("equiv", "%s ; %s%s" % (fmt(M.U, "%.4g"), fmt(M.Tamb_degC, "%.3f"),
                                                     " (linéarisé)" if self._thermal_linearized
                                                     else ""))
        else:
            self.show_result("qloss", "-")
            self.show_result("equiv", "-")
        self.value = fluid_out(M.Outlet)
        return self.value

    # -- port de chaleur ---------------------------------------------------------
    def build_thermal(self):
        from HeatTransfer.ThermalNetwork import HeatPort
        t = getattr(self, "_thermal_T_degC", None)
        if t is None:
            raise ValueError("Ballon « %s » pas encore calculé." % self.title)
        self._thermal_port = HeatPort(self, "Paroi")
        self._thermal_port.T_imposed = float(t) + 273.15
        return [self._thermal_port]

    def publish_thermal(self, net):
        # Q du port : positif ENTRANT dans le ballon ; la déperdition est l'opposé
        self._thermal_loss_W = -float(self._thermal_port.Q)
        self.show_result("qloss", fmt(self._thermal_loss_W, "%.2f"))

    def _network_equivalent(self, T_start_degC):
        """Réseau vu du ballon -> (G W/K, T_eq °C), par deux résolutions (T, T + 1 K)."""
        from PyqtSimulator.nodes.thermal_network import island, solve_island
        from HeatTransfer.ThermalNetwork import (NaturalConvectionHorizontalCylinder, Radiation,
                                                 RadiationExchange)
        q = []
        for dT in (0.0, 1.0):
            self._thermal_T_degC = float(T_start_degC) + dT
            solve_island(self)
            q.append(self._thermal_loss_W)
        G = q[1] - q[0]
        if G <= 0:
            raise ValueError("Port de chaleur du ballon : le réseau relié ne conduit pas la "
                             "chaleur (conductance équivalente %.3g W/K)." % G)
        T_eq = float(T_start_degC) - q[0] / G
        nodes, _e = island(self)
        self._thermal_linearized = any(
            isinstance(getattr(n, "_element", None),
                       (Radiation, RadiationExchange, NaturalConvectionHorizontalCylinder))
            for n in nodes)
        return G, T_eq
