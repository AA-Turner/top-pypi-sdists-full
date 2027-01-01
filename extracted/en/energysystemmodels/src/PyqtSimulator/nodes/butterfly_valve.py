# -*- coding: utf-8 -*-
"""Nœud Vanne papillon (Butterfly Valve) — Centée ou excentrée."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_BUTTERFLY_VALVE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import ButterflyValve
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_BUTTERFLY_VALVE)
class CalcNode_ButterflyValve(CalcNode):
    icon = "icons/iso_vanne_papillon.svg"
    op_code = OP_NODE_BUTTERFLY_VALVE
    op_title = "Vanne papillon (Butterfly)"
    content_label_objname = "calc_node_butterfly_valve"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 400

    FIELDS = [
        ("d_hyd", "Diamètre hydraulique (mm)", 50.0),
        ("d_in_pouces", "Diamètre nominal (pouces)", 2.0),
        ("ouverture", "Ouverture (%)", 100.0),
    ]
    CHOICES = [
        ("center_type", "Design de disque",
         ["Centée", "Excentrée"], "Centée"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("angle", "Angle (°)"),
        ("zeta", "ζ (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = ButterflyValve.Object()
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None

        m.d_hyd = self.num("d_hyd") / 1000.0
        m.D_in_pouces = self.num("d_in_pouces")
        center_choice = self.choice("center_type", "Centée")
        m.center_type = 'eccentric' if 'Excentrée' in center_choice else 'centered'
        ouverture_pct = self.num("ouverture")
        m.set_opening(ouverture_pct)
        self._model = m

        try:
            m.calculate()
        except Exception:
            self.markInvalid()
            self.grNode.setToolTip("Erreur calcul vanne papillon")
            self.show_result("v", "-")
            self.show_result("re", "-")
            self.show_result("angle", "-")
            self.show_result("zeta", "-")
            self.show_result("dp", "erreur")
            self.show_result("pout", "-")
            self.value = fluid_out(a)
            return self.value

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("angle", "%.1f" % (m.angle_opening if m.angle_opening else 0.0))
        self.show_result("zeta", "%.5f" % (m.zeta if m.zeta else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
