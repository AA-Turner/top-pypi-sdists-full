# -*- coding: utf-8 -*-
"""Nœud Clapet à volet mobile.

Modèle : ``ThermodynamicCycles.Hydraulic.MovableFlap``. Trois constructions
tabulées : volet simple à charnière haute, volet double, volet simple à
charnière centrale. L'angle d'ouverture doit être strictement positif — un
volet à 0 degré est fermé, et le modèle lève plutôt que de rendre un nombre.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MOVABLE_FLAP
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import MovableFlap
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_MOVABLE_FLAP)
class CalcNode_MovableFlap(CalcNode):
    icon = "icons/iso_clapet_volet.svg"
    op_code = OP_NODE_MOVABLE_FLAP
    op_title = "Clapet à volet mobile"
    content_label_objname = "calc_node_movable_flap"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 510

    FIELDS = [
        ("dmm", "Diamètre (mm)", 200.0),
        ("alpha", "Angle d'ouverture (deg, > 0)", 45.0),
        ("lsurb", "Rapport l/b (-)", 1.0),
        ("hbcorr", "Corrections handbook (0 = non, 1 = oui)", 0.0),
        ("hbrough", "Multiplicateur de rugosité (0 = auto)", 0.0),
        ("hbaspect", "Rapport de section a/b (0 = sans objet)", 0.0),
    ]
    CHOICES = [
        ("flap", "Construction", ['single_top_hinged', 'double_top_hinged', 'single_center_hinged', 'double_top_bottom_hinged'], "single_top_hinged"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("xi", "Coefficient zeta (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = MovableFlap.Object()
        Fluid_connect(m.Inlet, a)
        m.d_hyd = self.num("dmm") / 1000.0
        m.flap_type = self.choice("flap", "single_top_hinged")
        m.alpha_deg = self.num("alpha")
        m.l_over_b = self.num("lsurb")
        m.apply_handbook_corrections = self.num("hbcorr") >= 0.5
        hb_rough = self.num("hbrough")
        m.handbook_roughness_multiplier = hb_rough if hb_rough > 0 else None
        hb_aspect = self.num("hbaspect")
        m.handbook_aspect_ratio = hb_aspect if hb_aspect > 0 else None
        m.calculate()
        self._model = m

        self.show_result("v", "%.3f" % (m.V or 0.0))
        self.show_result("xi", "%.4f" % (m.ksi_loc or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.value = fluid_out(m.Outlet)
        return self.value
