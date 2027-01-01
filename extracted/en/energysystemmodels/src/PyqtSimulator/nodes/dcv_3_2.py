# -*- coding: utf-8 -*-
"""Nœud Distributeur 3/2 (DCV_3_2) : sélectionne une source (P ou T) vers A.

Entrée 1 = source P, Entrée 2 = source T, Sortie = voie A."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DCV_3_2
from PyqtSimulator.nodes import dcv_catalogue
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.DirectionalControl import DCV_3_2
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DCV_3_2)
class CalcNode_DCV_3_2(CalcNode):
    icon = "icons/iso_distributeur_3_2.svg"
    op_code = OP_NODE_DCV_3_2
    op_title = "Distributeur 3/2"
    content_label_objname = "calc_node_dcv_3_2"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 280
    CHOICES = [
        ("route", "Source active", ["P (entrée 1)", "T (entrée 2)"], "P (entrée 1)"),
    ]
    RESULTS = [
        ("f", "Débit sortie (kg/s)"),
        ("p", "Pression sortie (bar)"),
    ]
    RESULTS = RESULTS + dcv_catalogue.RESULTS
    FIELDS = list(dcv_catalogue.FIELDS)

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        if input2 is None and not self.choice("route", "P").startswith("T"):
            input2 = input1       # voie P passante : l'entrée T ne sert pas
        b = make_fluid_port(input2)
        M = DCV_3_2.Object()
        Fluid_connect(M.Inlet_P, a)
        Fluid_connect(M.Inlet_T, b)
        M.u = self.choice("route", "P").startswith("T")
        dcv_catalogue.configurer(self, M)
        M.calculate()
        dcv_catalogue.afficher(self, M)
        self.show_result("f", fmt(M.Outlet_A.F, "%.4f"))
        self.show_result("p", fmt(M.Outlet_A.P, "%.4f", 1e-5))
        self.value = fluid_out(M.Outlet_A)
        return self.value
