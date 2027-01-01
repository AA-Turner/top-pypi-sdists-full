# -*- coding: utf-8 -*-
"""Nœud Singularité Darby 3K — Perte de charge avec formule 3K (Darby 1999)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DARBY_METHOD_3K
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import DarbyMethod3K
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DARBY_METHOD_3K)
class CalcNode_DarbyMethod3K(CalcNode):
    icon = "icons/iso_singularite_3k.svg"
    op_code = OP_NODE_DARBY_METHOD_3K
    op_title = "Singularité Darby 3K"
    content_label_objname = "calc_node_darby_3k"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 380

    FIELDS = [
        ("d_hyd", "Diamètre hydraulique (mm)", 50.0),
        ("d_in_pouces", "Diamètre nominal (pouces)", 2.0),
        ("k1", "Coefficient K1 (laminaire)", 0.5),
        ("k_inf", "Coefficient K∞ (turbulent)", 0.3),
        ("kd", "Facteur géométrique Kd (-)", 1.0),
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
        m = DarbyMethod3K.Object()
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None

        m.d_hyd = self.num("d_hyd") / 1000.0
        m.D_in_pouces = self.num("d_in_pouces")
        m.K1 = self.num("k1")
        m.K_inf = self.num("k_inf")
        m.Kd = self.num("kd")
        self._model = m

        try:
            m.calculate()
        except Exception:
            self.markInvalid()
            self.grNode.setToolTip("Erreur calcul singularité Darby 3K")
            self.show_result("v", "-")
            self.show_result("re", "-")
            self.show_result("zeta", "-")
            self.show_result("dp", "erreur")
            self.show_result("pout", "-")
            self.value = fluid_out(a)
            return self.value

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("zeta", "%.5f" % (m.zeta if m.zeta is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
