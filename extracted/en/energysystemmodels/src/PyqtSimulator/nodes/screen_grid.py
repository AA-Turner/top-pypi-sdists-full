# -*- coding: utf-8 -*-
"""Nœud Grille / tamis.

Modèle : ``ThermodynamicCycles.Hydraulic.ScreenGrid``. Deux corrélations au
choix : ``idelchik`` (défaut depuis le 10/12/2026 : Idel'chik 2008, Diagr. 8.6
p. 598) et ``legacy`` (comportement historique, conservé bit à bit). Une scène
enregistrée avec ``legacy`` garde ce choix.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SCREEN_GRID
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import ScreenGrid
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_SCREEN_GRID)
class CalcNode_ScreenGrid(CalcNode):
    icon = "icons/iso_grille.svg"
    op_code = OP_NODE_SCREEN_GRID
    op_title = "Grille / tamis"
    content_label_objname = "calc_node_screen_grid"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 540

    FIELDS = [
        ("dmm", "Diamètre (mm)", 100.0),
        ("poro", "Fraction ouverte (0 à 1)", 0.6),
        ("shape", "Facteur de forme (-, « legacy » seul)", 1.0),
        ("hbcorr", "Corrections handbook (0 = non, 1 = oui)", 0.0),
        ("hbrough", "Multiplicateur de rugosité (0 = auto)", 0.0),
        ("hbaspect", "Rapport de section a/b (0 = sans objet)", 0.0),
        ("dwire", "Diamètre du fil (mm ; 0 = inconnu, sans correction à bas Re)", 0.0),
        ("k0", "k0 état de surface (1,0 neuf / 1,3 courant / 2,1 soie)", 1.3),
    ]
    CHOICES = [
        ("zeta", "Corrélation", ['idelchik', 'legacy'], "idelchik"),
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
        m = ScreenGrid.Object()
        Fluid_connect(m.Inlet, a)
        m.d_hyd = self.num("dmm") / 1000.0
        m.porosity = self.num("poro")
        m.shape_factor = self.num("shape")
        m.zeta_model = self.choice("zeta", "idelchik")
        m.apply_handbook_corrections = self.num("hbcorr") >= 0.5
        hb_rough = self.num("hbrough")
        m.handbook_roughness_multiplier = hb_rough if hb_rough > 0 else None
        hb_aspect = self.num("hbaspect")
        m.handbook_aspect_ratio = hb_aspect if hb_aspect > 0 else None
        m.k0 = self.num("k0")
        d_wire = self.num("dwire")
        m.d_wire = d_wire / 1000.0 if d_wire > 0 else None
        m.calculate()
        self._model = m

        self.show_result("v", "%.3f" % (m.V or 0.0))
        self.show_result("re", "%.0f" % (m.Re or 0.0))
        self.show_result("xi", "%.4f" % (m.ksi_loc or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.value = fluid_out(m.Outlet)
        return self.value
