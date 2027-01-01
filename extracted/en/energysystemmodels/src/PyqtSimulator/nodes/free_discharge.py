# -*- coding: utf-8 -*-
"""Nœud Décharge libre.

Modèle : ``ThermodynamicCycles.Hydraulic.FreeDischarge``. À profil uniforme,
zeta vaut exactement 1 : toute l'énergie cinétique est perdue. À profil en loi
de puissance, zeta dépend de l'exposant m et dépasse 1 — le profil non uniforme
coûte plus que le profil plat, ce qui est le fait, pas une correction.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FREE_DISCHARGE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import FreeDischarge
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_FREE_DISCHARGE)
class CalcNode_FreeDischarge(CalcNode):
    icon = "icons/iso_decharge_libre.svg"
    op_code = OP_NODE_FREE_DISCHARGE
    op_title = "Décharge libre"
    content_label_objname = "calc_node_free_discharge"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 390

    FIELDS = [
        ("dmm", "Diamètre (mm)", 100.0),
        ("mprof", "Exposant m du profil (-)", 7.0),
    ]
    CHOICES = [
        ("profile", "Profil de vitesse", ['uniform', 'power_law'], "uniform"),
    ]
    RESULTS = [
        ("w0", "Vitesse (m/s)"),
        ("xi", "Coefficient zeta (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = FreeDischarge.Object()
        Fluid_connect(m.Inlet, a)
        m.d_hyd = self.num("dmm") / 1000.0
        m.velocity_profile = self.choice("profile", "uniform")
        m.m_profile = self.num("mprof")
        m.calculate()
        self._model = m

        self.show_result("w0", "%.3f" % (m.w0 or 0.0))
        self.show_result("xi", "%.4f" % (m.ksi_loc or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.value = fluid_out(m.Outlet)
        return self.value
