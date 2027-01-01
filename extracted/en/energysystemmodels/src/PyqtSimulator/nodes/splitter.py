# -*- coding: utf-8 -*-
"""Nœud Diviseur (Splitter) : un flux -> deux flux (fraction réglable).

Sortie 1 = fraction `Ratio`, Sortie 2 = fraction `1 - Ratio`."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SPLITTER
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, fmt, is_air_payload)

from ThermodynamicCycles.Fittings import Splitter
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_SPLITTER)
class CalcNode_Splitter(CalcNode):
    icon = "icons/cta_diviseur.svg"
    op_code = OP_NODE_SPLITTER
    op_title = "Diviseur"
    content_label_objname = "calc_node_splitter"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Alignes sur les branches du symbole en Y inverse (icons/cta_diviseur.svg).
    SOCKET_POS_INPUTS = [("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -20), ("center", 50, 37, 20)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1]
    HEIGHT = 280
    FIELDS = [
        ("ratio", "Fraction vers sortie 1 (0-1)", 0.5),
    ]
    RESULTS = [
        ("fb", "Débit sortie 1 (kg/s)"),
        ("fc", "Débit sortie 2 (kg/s)"),
    ]

    def evalOperation(self, input1, input2):
        if is_air_payload(input1):
            # Chaine CTA : port d'air humide [w, F, P, h]. La division est un
            # simple partage de debit -- w, P et h sont conserves -- et le port
            # de sortie doit rester un port d'air, pas un FluidPort.
            w, f_kgs, p_bar, h = input1[0], input1[1], input1[2], input1[3]
            ratio = self.num("ratio")
            f_b, f_c = f_kgs * ratio, f_kgs * (1.0 - ratio)
            self.show_result("fb", fmt(f_b, "%.4f"))
            self.show_result("fc", fmt(f_c, "%.4f"))
            self.value = [[w, f_b, p_bar, h], [w, f_c, p_bar, h]]
            return self.value

        a = make_fluid_port(input1)
        M = Splitter.Object()
        Fluid_connect(M.Inlet, a)
        M.Ratio = self.num("ratio")
        M.calculate()
        self._signal_model = M
        self.show_result("fb", fmt(M.F_b, "%.4f"))
        self.show_result("fc", fmt(M.F_c, "%.4f"))
        self.value = [fluid_out(M.Outlet_b), fluid_out(M.Outlet_c)]
        return self.value
