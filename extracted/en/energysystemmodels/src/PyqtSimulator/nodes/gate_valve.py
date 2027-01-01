# -*- coding: utf-8 -*-
"""Nœud Vanne d'isolement (Gate Valve) — Standard ou passage intégral."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GATE_VALVE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import GateValve
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_GATE_VALVE)
class CalcNode_GateValve(CalcNode):
    icon = "icons/iso_vanne_opercule.svg"
    op_code = OP_NODE_GATE_VALVE
    op_title = "Vanne d'isolement (Gate)"
    content_label_objname = "calc_node_gate_valve"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 380

    FIELDS = [
        ("d_hyd", "Diamètre hydraulique (mm)", 50.0),
        ("d_in_pouces", "Diamètre nominal (pouces)", 2.0),
        ("ouverture", "Ouverture (%)", 100.0),
    ]
    CHOICES = [
        ("bore_type", "Type de passage",
         ["Standard", "Passage intégral (full-bore)"], "Standard"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("zeta", "ζ (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = GateValve.Object()
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None

        m.d_hyd = self.num("d_hyd") / 1000.0
        m.D_in_pouces = self.num("d_in_pouces")
        bore_choice = self.choice("bore_type", "Standard")
        m.bore_type = 'full-bore' if 'intégral' in bore_choice else 'standard'
        ouverture_pct = self.num("ouverture")
        m.set_opening(ouverture_pct)
        self._model = m

        try:
            m.calculate()
        except Exception:
            self.markInvalid()
            self.grNode.setToolTip("Erreur calcul vanne d'isolement")
            self.show_result("v", "-")
            self.show_result("re", "-")
            self.show_result("zeta", "-")
            self.show_result("dp", "erreur")
            self.show_result("pout", "-")
            self.value = fluid_out(a)
            return self.value

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("zeta", "%.5f" % (m.zeta if m.zeta else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
