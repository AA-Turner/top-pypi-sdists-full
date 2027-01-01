# -*- coding: utf-8 -*-
"""Nœud Batterie froide (CoolingCoil_Tc) - air humide.

Refroidissement / déshumidification d'un flux d'air humide."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COOLING_COIL_TC
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out, fmt

from AHU.Coil import CoolingCoil_Tc
from AHU.Connect import Air_connect


@register_node(OP_NODE_COOLING_COIL_TC)
class CalcNode_CoolingCoilTc(CalcNode):
    icon = "icons/cta_batterie_froide_tc.svg"
    op_code = OP_NODE_COOLING_COIL_TC
    op_title = "Batterie froide (Tc)"
    content_label_objname = "calc_node_cooling_coil_tc"

    SOCKET_POS_INPUTS = [("left", 60, 20)]
    SOCKET_POS_OUTPUTS = [("right", 60, -20)]
    
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 460
    FIELDS = [
        ("ttarget", "Température cible (°C)", 12.0),
        ("wtarget", "Humidité cible (g/kg)", 8.0),
        ("tsat", "T° rosée batterie (°C)", 7.0),
        ("fb", "Facteur de bypass", 0.2),
        ("eff", "Efficacité", 0.8),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("to", "T° sortie (°C)"),
        ("rh", "HR sortie (%)"),
        ("contact", "Facteur de contact"),
        ("bypass", "Facteur de bypass (calculé)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_air_port(input1)
        M = CoolingCoil_Tc.Object()
        Air_connect(M.Inlet, a)
        M.T_target = self.num("ttarget")
        M.w_target = self.num("wtarget")
        M.T_sat = self.num("tsat")
        M.FB = self.num("fb")
        M.Eff = self.num("eff")
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("q", fmt(M.Q_th, "%.3f"))
        self.show_result("to", fmt(M.Outlet.T, "%.2f"))
        self.show_result("rh", fmt(M.Outlet.RH, "%.1f"))
        # Facteurs calculés (Trott & Welch 2000, ch. 24 p. 249 : contact =
        # (T_in - T_out)/(T_in - T_ADP), bypass = 1 - contact).
        self.show_result("contact", fmt(M.Eff, "%.4f"))
        self.show_result("bypass", fmt(M.FB, "%.4f"))
        self.value = air_out(M.Outlet)
        return self.value
