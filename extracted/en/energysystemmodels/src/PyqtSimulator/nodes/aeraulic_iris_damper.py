# -*- coding: utf-8 -*-
"""Nœud Registre iris (loi constructeur Kt).

Modèle : ``ThermodynamicCycles.Aeraulic.IrisDamper``. Le registre iris suit une
loi de fabricant, pas une table normative :

    Qv [l/s] = Kt · sqrt(ΔPt [Pa])      soit      ΔPt = (Qv / Kt)²

Kt est une donnée du constructeur : elle n'est citée à aucune source normative,
et c'est pour cela qu'elle est saisie plutôt que choisie dans un catalogue. Le
mode ``xi`` retombe sur une perte singulière classique quand le Kt n'est pas
connu — les deux ne donnent évidemment pas le même résultat.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AERAULIC_IRIS_DAMPER
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, air_as_fluid_port, is_air_payload)

from ThermodynamicCycles.Aeraulic import IrisDamper as IrisDamperModel
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_AERAULIC_IRIS_DAMPER)
class CalcNode_AeraulicIrisDamper(CalcNode):
    icon = "icons/cta_registre_iris.svg"
    op_code = OP_NODE_AERAULIC_IRIS_DAMPER
    op_title = "Registre iris"
    content_label_objname = "calc_node_aeraulic_iris_damper"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 400

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 200.0),
        ("kt", "Kt constructeur (l/s par sqrt(Pa))", 9.1),
        ("ximan", "Coefficient ζ (mode ζ seulement)", 2.0),
    ]
    CHOICES = [
        ("law", "Loi", ["kt", "xi"], "kt"),
    ]
    RESULTS = [
        ("qv", "Débit (l/s)"),
        ("u", "Vitesse (m/s)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        air_mode = is_air_payload(input1)
        a = air_as_fluid_port(input1) if air_mode else make_fluid_port(input1)
        m = IrisDamperModel()
        Fluid_connect(m.Inlet, a)

        m.shape = "circular"
        m.d_hyd = self.num("dmm") / 1000.0
        m.use_kt_law = self.choice("law", "kt") == "kt"
        m.Kt = self.num("kt")
        m.xi_manual = self.num("ximan")
        m.calculate()
        self._model = m

        self.show_result("qv", "%.2f" % ((m.qv_m3_s or 0.0) * 1000.0))
        self.show_result("u", "%.3f" % (m.u or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        if air_mode:
            w, f_kgs, _p_in, h = input1[0], input1[1], input1[2], input1[3]
            self.value = [w, f_kgs, (m.Outlet.P or 0.0) / 1e5, h]
        else:
            self.value = fluid_out(m.Outlet)
        return self.value
