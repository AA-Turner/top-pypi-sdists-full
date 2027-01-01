# -*- coding: utf-8 -*-
"""Nœud « Ventilateur (courbe) » (op 703) : surpression, rendement et
puissance au point de fonctionnement, à toute vitesse par similitude.

Modèle : ``ThermodynamicCycles.Aeraulic.Fan`` (voir sa section VALIDATION :
Mérigoux, TI BM 4 500, § 3.4). Le débit vient de la source amont. Pré-rempli :
courbe passant par le point de l'exemple du § 3.4 (2,78 m3/s ; 800 Pa ; 0,73
à 2 450 tr/min, air à 40 °C), pertes de transmission 5 %.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FAN_CURVE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Aeraulic import Fan
from ThermodynamicCycles.Connect import Fluid_connect


def _liste(texte):
    try:
        return [float(t.replace(" ", "")) for t in str(texte).replace(";", ",").split(",") if t.strip()]
    except ValueError:
        raise ValueError("Courbe : écrire des nombres séparés par des virgules (« %s »)" % texte)


@register_node(OP_NODE_FAN_CURVE)
class CalcNode_FanCurve(CalcNode):
    icon = "icons/iso_ventilateur_courbe.svg"
    op_code = OP_NODE_FAN_CURVE
    op_title = "Ventilateur (courbe)"
    content_label_objname = "calc_node_fan_curve"

    SOCKET_POS_INPUTS = [("center", 50, -42, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 22, -42)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 470
    WIDTH = 270
    FIELDS = [
        ("qv", "Courbe : débits (m³/s)", "1.5, 2.78, 3.5"),
        ("dp", "Courbe : surpressions totales (Pa)", "1100, 800, 550"),
        ("eta", "Courbe : rendements (-)", "0.80, 0.73, 0.62"),
        ("nref", "Vitesse de la courbe (tr/min)", 2450.0),
        ("rhoref", "Masse volumique de la courbe (kg/m³)", 1.128),
        ("n", "Vitesse de fonctionnement (tr/min)", 2450.0),
        ("trans", "Pertes de transmission (-)", 0.05),
    ]
    RESULTS = [
        ("qv", "Débit volumique (m³/s)"),
        ("dp", "Surpression (Pa)"),
        ("eta", "Rendement (-)"),
        ("p", "Puissance à l'arbre (kW)"),
        ("pm", "Puissance moteur (kW)"),
    ]
    SIGNAL_LABELS = {
        "P_shaft": "Puissance à l'arbre (W)",
        "P_motor": "Puissance moteur (W)",
        "dp": "Surpression (Pa)",
        "qv": "Débit volumique (m³/s)",
    }

    def evalOperation(self, input1, input2):
        self._model = None
        f = Fan.Object()
        Fluid_connect(f.Inlet, make_fluid_port(input1))
        f.qv_curve = _liste(self.get_param_text("qv", ""))
        f.dp_curve = _liste(self.get_param_text("dp", ""))
        f.eta_curve = _liste(self.get_param_text("eta", ""))
        f.N_ref = self.num("nref")
        f.rho_ref = self.num("rhoref")
        f.N = self.num("n")
        f.transmission_losses = self.num("trans")
        f.calculate()
        self._model = f
        self.show_result("qv", fmt(f.qv, "%.4f"))
        self.show_result("dp", fmt(f.dp, "%.1f"))
        self.show_result("eta", fmt(f.eta, "%.3f"))
        self.show_result("p", fmt(f.P_shaft, "%.3f", 1e-3))
        self.show_result("pm", fmt(f.P_motor, "%.3f", 1e-3))
        self.value = fluid_out(f.Outlet)
        return self.value
