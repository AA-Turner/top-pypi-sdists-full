# -*- coding: utf-8 -*-
"""Nœud Papillon rectangulaire.

Modèle : ``ThermodynamicCycles.Hydraulic.RectangularButterflyValve``. L'angle
va de 0 degré (ouverte) à 90 degrés (fermée). Le modèle publie DEUX
coefficients — laminaire et quadratique — et retient celui que le régime
impose : à bas Reynolds le quadratique seul sous-estimerait la perte.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_RECT_BUTTERFLY_VALVE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import RectangularButterflyValve
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_RECT_BUTTERFLY_VALVE)
class CalcNode_RectButterflyValve(CalcNode):
    icon = "icons/iso_papillon_rectangulaire.svg"
    op_code = OP_NODE_RECT_BUTTERFLY_VALVE
    op_title = "Papillon rectangulaire"
    content_label_objname = "calc_node_rect_butterfly_valve"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 400

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 100.0),
        ("delta", "Angle de fermeture (deg, 0 = ouverte)", 0.0),
    ]
    # 'idelchik_9_18' : Idel'chik (2008) Diagram 9.18 p. 647 (tableau zeta_quad,
    # courbes 1 a 4) ; 'legacy' : defaut historique inchange (ecart documente).
    CHOICES = [
        ("zeta", "Corrélation", ['legacy', 'idelchik_9_18'], "legacy"),
        ("curve", "Courbe 9.18 (1-3 plan mince, 4 biseauté)", ['1', '2', '3', '4'], "1"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("xilam", "zeta laminaire (-)"),
        ("xiquad", "zeta quadratique (-)"),
        ("xi", "zeta retenu (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = RectangularButterflyValve.Object()
        Fluid_connect(m.Inlet, a)
        m.d_hyd = self.num("dmm") / 1000.0
        m.delta_deg = self.num("delta")
        m.zeta_model = self.choice("zeta", "legacy")
        m.curve = int(self.choice("curve", "1"))
        m.calculate()
        self._model = m

        self.show_result("v", "%.3f" % (m.V or 0.0))
        self.show_result("re", "%.0f" % (m.Re or 0.0))
        self.show_result("xilam", "%.4f" % (m.ksi_loc_lam or 0.0))
        self.show_result("xiquad", "%.4f" % (m.ksi_loc_quad or 0.0))
        self.show_result("xi", "%.4f" % (m.ksi_loc or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.value = fluid_out(m.Outlet)
        return self.value
