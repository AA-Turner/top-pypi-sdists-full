# -*- coding: utf-8 -*-
"""Nœud Détendeur spiro ORC semi-empirique (Lemort) : débit, puissance à
l'arbre et température d'échappement, à ports fluides.

Modèle : ``ThermodynamicCycles.Turbine.ScrollExpanderLemort`` (voir sa section
VALIDATION : Fig. 11 de Lemort, Quoilin, Cuevas & Lebrun 2009 retrouvée à
0,01). Le débit est un RÉSULTAT (volume balayé, fuite, perte d'admission) :
celui de la source amont n'est pas repris. Valeurs pré-remplies = Table 3
(R-123) et point de la Fig. 11 : échappement 2,01 bar, 2 296 tr/min ; source
R-123 à 10,03 bar / 142 °C -> ε_s 0,672 environ (0,67 sur la figure).
La température ambiante n'est pas publiée (20 °C proposés, influence 1e-4/K).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SCROLL_EXPANDER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Turbine import ScrollExpanderLemort as L
from ThermodynamicCycles.Connect import Fluid_connect

_P = L.PARAMETRES_LEMORT_2009


@register_node(OP_NODE_SCROLL_EXPANDER)
class CalcNode_ScrollExpanderLemort(CalcNode):
    icon = "icons/iso_detendeur_spiro.svg"
    op_code = OP_NODE_SCROLL_EXPANDER
    op_title = "Détendeur spiro ORC (Lemort)"
    content_label_objname = "calc_node_scroll_expander"

    SOCKET_POS_INPUTS = [("center", 50, 0, -42)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, 42)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 520
    WIDTH = 270
    FIELDS = [
        ("pout", "Pression d'échappement (bar)", 2.01),
        ("n", "Vitesse de rotation (tr/min)", 2296.0),
        ("tamb", "Température ambiante (°C)", 20.0),
        ("vs", "Volume balayé en détente (cm³)", _P["Vs_exp"] * 1e6),
        ("rv", "Rapport volumique interne r_v (-)", _P["r_v_in"]),
        ("asu", "Section d'admission A_su (mm²)", _P["A_su"] * 1e6),
        ("aleak", "Section de fuite A_leak (mm²)", _P["A_leak"] * 1e6),
        ("ausu", "AU admission nominal (W/K)", _P["AU_su_n"]),
        ("auex", "AU échappement nominal (W/K)", _P["AU_ex_n"]),
        ("mn", "Débit nominal M_n (kg/s)", _P["M_n"]),
        ("auamb", "AU ambiance (W/K)", _P["AU_amb"]),
        ("tloss", "Couple de pertes (N·m)", _P["T_loss"]),
    ]
    RESULTS = [
        ("m", "Débit (kg/s)"),
        ("w", "Puissance à l'arbre (kW)"),
        ("eps", "Rendement isentropique (-)"),
        ("tout", "T d'échappement (°C)"),
        ("leak", "Débit de fuite (kg/s)"),
    ]
    SIGNAL_LABELS = {
        "M": "Débit massique (kg/s)",
        "W_sh": "Puissance à l'arbre (W)",
        "epsilon_s": "Rendement isentropique global (-)",
        "T_out": "Température d'échappement (K)",
        "M_leak": "Débit de fuite interne (kg/s)",
    }

    def evalOperation(self, input1, input2):
        self._model = None
        e = L.Object()
        Fluid_connect(e.Inlet, make_fluid_port(input1))
        e.Vs_exp = self.num("vs") * 1e-6
        e.r_v_in = self.num("rv")
        e.A_su = self.num("asu") * 1e-6
        e.A_leak = self.num("aleak") * 1e-6
        e.AU_su_n = self.num("ausu")
        e.AU_ex_n = self.num("auex")
        e.M_n = self.num("mn")
        e.AU_amb = self.num("auamb")
        e.T_loss = self.num("tloss")
        e.P_out = 1e5 * self.num("pout")
        e.N = self.num("n") / 60.0
        e.T_amb = self.num("tamb") + 273.15
        e.calculate()
        self._model = e
        self.show_result("m", fmt(e.M, "%.4f"))
        self.show_result("w", fmt(e.W_sh, "%.3f", 1e-3))
        self.show_result("eps", fmt(e.epsilon_s, "%.3f"))
        self.show_result("tout", "%.2f" % (e.T_out - 273.15))
        self.show_result("leak", fmt(e.M_leak, "%.4f"))
        self.value = fluid_out(e.Outlet)
        return self.value
