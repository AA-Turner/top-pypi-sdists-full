# -*- coding: utf-8 -*-
"""Nœud Roue enthalpique (Thermal_wheel_exchanger) - air humide (chaleur + humidité).

Entrée 1 = air neuf, Entrée 2 = air extrait.
Sortie 1 = air neuf traité, Sortie 2 = air extrait."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_THERMAL_WHEEL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out, fmt

from AHU.HeatRecovery import Thermal_wheel_exchanger
from AHU.Connect import Air_connect


def _with_dry(arr):
    a = make_air_port(arr)
    try:
        a.F_dry = a.F / (1.0 + a.w / 1000.0)
    except (TypeError, ZeroDivisionError):
        a.F_dry = a.F
    return a


def _fix_air_F(port, fallback_F):
    """Reconstruit Outlet.F si le modèle ne l'a pas fixé (conservation de masse)."""
    if port.F is None:
        try:
            port.F = port.F_dry * (1.0 + port.w / 1000.0)
        except (TypeError, ZeroDivisionError):
            port.F = fallback_F
    return port


@register_node(OP_NODE_THERMAL_WHEEL)
class CalcNode_ThermalWheel(CalcNode):
    icon = "icons/cta_roue_enthalpique.svg"
    op_code = OP_NODE_THERMAL_WHEEL
    op_title = "Roue enthalpique"
    content_label_objname = "calc_node_thermal_wheel"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 340
    FIELDS = [
        ("eff", "Efficacité température (%)", 80.0),
        ("ttarget", "T° cible (°C)", 16.0),
    ]
    RESULTS = [
        ("q", "Récupération flux 1 (kW)"),
        ("t1o", "T° sortie flux 1 (°C)"),
        ("heff", "Rendement enthalpique (%)"),
    ]

    def evalOperation(self, input1, input2):
        a = _with_dry(input1)
        b = _with_dry(input2)
        M = Thermal_wheel_exchanger.Object()
        Air_connect(M.Inlet1, a)
        Air_connect(M.Inlet2, b)
        M.T_efficiency = self.num("eff")
        M.T_target = self.num("ttarget")
        M.calculate()
        self._signal_model = M
        _fix_air_F(M.Outlet1, input1[1])
        _fix_air_F(M.Outlet2, input2[1])
        self.show_result("q", fmt(M.heat_transfer1, "%.3f"))
        self.show_result("t1o", fmt(M.T1o, "%.2f"))
        self.show_result("heff", fmt(M.h_efficiency, "%.1f"))
        self.value = [air_out(M.Outlet1), air_out(M.Outlet2)]
        return self.value
