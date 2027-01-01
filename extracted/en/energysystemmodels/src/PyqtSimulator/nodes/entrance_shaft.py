# -*- coding: utf-8 -*-
"""Nœud Prise d'entrée en puits.

Modèle : ``ThermodynamicCycles.Hydraulic.EntranceShaft``. Coefficient d'entrée
d'un puits selon le schéma d'implantation (1 à 6 du diagramme d'Idel'chik) et
l'enfoncement relatif h/D. Le schéma est un ENTIER de 1 à 6 : hors de cette
plage le modèle lève, il n'extrapole pas.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_ENTRANCE_SHAFT
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import EntranceShaft
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_ENTRANCE_SHAFT)
class CalcNode_EntranceShaft(CalcNode):
    icon = "icons/iso_conduite.svg"
    op_code = OP_NODE_ENTRANCE_SHAFT
    op_title = "Prise d'entrée en puits"
    content_label_objname = "calc_node_entrance_shaft"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 480

    FIELDS = [
        ("dmm", "Diamètre D0 (mm)", 200.0),
        ("scheme", "Schéma (1 à 6)", 4.0),
        ("hsurd", "Enfoncement h/D (-)", 0.5),
        ("hbcorr", "Corrections handbook (0 = non, 1 = oui)", 0.0),
        ("hbrough", "Multiplicateur de rugosité (0 = auto)", 0.0),
        ("hbaspect", "Rapport de section a/b (0 = sans objet)", 0.0),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("xi", "Coefficient zeta (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = EntranceShaft.Object()
        Fluid_connect(m.Inlet, a)
        m.d_hyd = self.num("dmm") / 1000.0
        m.scheme = int(self.num("scheme"))
        m.h_over_D = self.num("hsurd")
        m.apply_handbook_corrections = self.num("hbcorr") >= 0.5
        hb_rough = self.num("hbrough")
        m.handbook_roughness_multiplier = hb_rough if hb_rough > 0 else None
        hb_aspect = self.num("hbaspect")
        m.handbook_aspect_ratio = hb_aspect if hb_aspect > 0 else None
        m.calculate()
        self._model = m

        self.show_result("v", "%.3f" % (m.V or 0.0))
        self.show_result("re", "%.0f" % (m.Re or 0.0))
        self.show_result("xi", "%.4f" % (m.ksi_loc or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.value = fluid_out(m.Outlet)
        return self.value
