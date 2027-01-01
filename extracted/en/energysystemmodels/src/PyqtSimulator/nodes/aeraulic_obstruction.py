# -*- coding: utf-8 -*-
"""Nœud Obstruction en gaine (catalogue ASHRAE ch.34).

Modèle : ``ThermodynamicCycles.Aeraulic.Obstruction``. Une obstruction est un
corps qui barre partiellement la section : sonde, barre de renfort, batterie
hors service. Les tables du ch.34 la décrivent par un taux de vide (``n``) ou
par un rapport de sections (``A1/Ao``) selon le code retenu — les deux champs
sont donc offerts, et le modèle lève si celui que sa table exige est absent
plutôt que de deviner.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AERAULIC_OBSTRUCTION
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, air_as_fluid_port, is_air_payload)

from ThermodynamicCycles.Aeraulic import Obstruction as ObstructionModel
from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.Connect import Fluid_connect

DEFAULT_CODE = "CD6-1"


def obstruction_codes():
    """Codes d'obstruction du catalogue (CD6-* ronds, CR6-* rectangulaires)."""
    try:
        codes = [c for c in ashrae_fittings.list_codes()
                 if c[:1] == "C" and c[1:2] in "DR" and c[2:4] == "6-"]
        return sorted(codes, key=lambda c: (c[1], int(c.split("-")[1]))) or [DEFAULT_CODE]
    except Exception:
        return [DEFAULT_CODE]


@register_node(OP_NODE_AERAULIC_OBSTRUCTION)
class CalcNode_AeraulicObstruction(CalcNode):
    icon = "icons/cta_obstruction_gaine.svg"
    op_code = OP_NODE_AERAULIC_OBSTRUCTION
    op_title = "Obstruction en gaine"
    content_label_objname = "calc_node_aeraulic_obstruction"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 420

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 200.0),
        ("n", "Taux de vide n (-)", 0.5),
        ("a1ao", "Rapport A1/Ao (-)", 0.5),
    ]
    CHOICES = [
        ("code", "Code ASHRAE ch.34", obstruction_codes(), DEFAULT_CODE),
    ]
    RESULTS = [
        ("u", "Vitesse (m/s)"),
        ("xi", "Coefficient Co (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("src", "Source du coefficient"),
    ]

    def evalOperation(self, input1, input2):
        air_mode = is_air_payload(input1)
        a = air_as_fluid_port(input1) if air_mode else make_fluid_port(input1)
        m = ObstructionModel()
        Fluid_connect(m.Inlet, a)

        code = self.choice("code", DEFAULT_CODE)
        if code[1:2] == "R":
            side = self.num("dmm") / 1000.0
            m.shape, m.a, m.b = "rectangular", side, side
        else:
            m.shape = "circular"
            m.d_hyd = self.num("dmm") / 1000.0
        m.ashrae_code = code
        m.free_area_ratio = self.num("n")
        m.area_ratio = self.num("a1ao")
        m.calculate()
        self._model = m

        self.show_result("u", "%.3f" % (m.u or 0.0))
        self.show_result("xi", "%.4f" % (m.C_o if m.C_o is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.show_result("src", str(getattr(m, "citation", None) or "-"))

        if air_mode:
            w, f_kgs, _p_in, h = input1[0], input1[1], input1[2], input1[3]
            self.value = [w, f_kgs, (m.Outlet.P or 0.0) / 1e5, h]
        else:
            self.value = fluid_out(m.Outlet)
        return self.value
