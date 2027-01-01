# -*- coding: utf-8 -*-
"""Nœud Clapet anti-retour — Trois types (tilting, swing, lift)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_CHECK_VALVE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import CheckValve
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_CHECK_VALVE)
class CalcNode_CheckValve(CalcNode):
    icon = "icons/iso_clapet.svg"
    op_code = OP_NODE_CHECK_VALVE
    op_title = "Clapet anti-retour"
    content_label_objname = "calc_node_check_valve"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 380

    FIELDS = [
        ("d_hyd", "Diamètre hydraulique (mm)", 50.0),
        ("dp_crack", "Perte ouverture (Pa)", 500.0),
    ]
    CHOICES = [
        ("check_type", "Type de clapet",
         ["Tilting (5°)", "Swing", "Lift"], "Swing"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("direction", "Direction flux"),
        ("etat", "État clapet"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = CheckValve.Object()
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None

        m.d_hyd = self.num("d_hyd") / 1000.0
        m.dp_crack = self.num("dp_crack")
        check_type_choice = self.choice("check_type", "Swing")
        if "Tilting" in check_type_choice:
            m.check_type = 'tilting'
        elif "Lift" in check_type_choice:
            m.check_type = 'lift'
        else:
            m.check_type = 'swing'
        self._model = m

        try:
            m.calculate()
        except Exception:
            self.markInvalid()
            self.grNode.setToolTip("Erreur calcul clapet anti-retour")
            self.show_result("v", "-")
            self.show_result("re", "-")
            self.show_result("direction", "-")
            self.show_result("etat", "-")
            self.show_result("dp", "erreur")
            self.show_result("pout", "-")
            self.value = fluid_out(a)
            return self.value

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("direction", m.flow_direction.upper())
        self.show_result("etat", "OUVERT" if m.is_open else "FERMÉ")
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
