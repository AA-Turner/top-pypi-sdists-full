# -*- coding: utf-8 -*-
"""Nœud Compresseur à pistons semi-empirique (Winandy) : débit, puissance et
température de refoulement à toute charge et toute vitesse, à ports fluides.

Modèle : ``ThermodynamicCycles.Compressor.ReciprocatingCompressorWinandy``
(voir sa section VALIDATION : 25 essais de la Table 1 de Winandy, Saavedra &
Lebrun 2002). Le débit est un RÉSULTAT (cylindrée, espace mort, laminage) :
celui de la source amont n'est pas repris. Valeurs pré-remplies = paramètres
identifiés de l'article (p. 189-190, R-12) et refoulement de l'essai A1
(9,6 bar, 6,1 tr/s, 23,6 °C ambiant) ; source R-12 à 6,2 bar / 32,5 °C
-> 0,133 kg/s (0,1407 mesuré) et 2,51 kW (2,307 mesurés).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_RECIP_COMP_WINANDY
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Compressor import ReciprocatingCompressorWinandy as RW
from ThermodynamicCycles.Connect import Fluid_connect

_P = RW.PARAMETRES_WINANDY_2002


@register_node(OP_NODE_RECIP_COMP_WINANDY)
class CalcNode_RecipCompressorWinandy(CalcNode):
    icon = "icons/iso_compresseur_piston_semi_empirique.svg"
    op_code = OP_NODE_RECIP_COMP_WINANDY
    op_title = "Compresseur à pistons (Winandy)"
    content_label_objname = "calc_node_recip_comp_winandy"

    SOCKET_POS_INPUTS = [("center", 50, 0, 42)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -42)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 560
    WIDTH = 270
    FIELDS = [
        ("pout", "Pression de refoulement (bar)", 9.6),
        ("n", "Vitesse de rotation (tr/s)", 6.1),
        ("tamb", "Température ambiante (°C)", 23.6),
        ("vs", "Cylindrée Vs (cm³)", _P["Vs"] * 1e6),
        ("cf", "Facteur d'espace mort Cf (-)", _P["Cf"]),
        ("dsu", "Diamètre réduit d'aspiration δsu (-)", _P["delta_su"]),
        ("ausu", "AU aspiration (W/K)", _P["AU_su"]),
        ("auex", "AU refoulement (W/K)", _P["AU_ex"]),
        ("auamb", "AU ambiance (W/K)", _P["AU_amb"]),
        ("w0", "Pertes constantes W_loss0 (W)", _P["W_loss0"]),
        ("alpha", "Pertes proportionnelles α (-)", _P["alpha"]),
        ("n0", "Vitesse de référence N0 (tr/s)", _P["N0"]),
        ("dpa", "ΔP refoulement fixe (bar)", _P["dPex_a"] * 1e-5),
        ("dpb", "ΔP refoulement en (M/Mref)² (bar)", _P["dPex_b"] * 1e-5),
        ("mref", "Débit de référence Mref (kg/s)", _P["M_ref"]),
    ]
    RESULTS = [
        ("m", "Débit (kg/s)"),
        ("w", "Puissance à l'arbre (kW)"),
        ("tout", "T de refoulement (°C)"),
        ("tw", "T de paroi (°C)"),
        ("qamb", "Pertes à l'ambiance (W)"),
    ]
    SIGNAL_LABELS = {
        "M": "Débit massique (kg/s)",
        "W_sh": "Puissance à l'arbre (W)",
        "T_out": "Température de refoulement (K)",
        "T_wall": "Température de paroi (K)",
        "Q_amb": "Pertes à l'ambiance (W)",
    }

    def evalOperation(self, input1, input2):
        self._model = None
        c = RW.Object()
        Fluid_connect(c.Inlet, make_fluid_port(input1))
        c.Vs = self.num("vs") * 1e-6
        c.Cf = self.num("cf")
        c.delta_su = self.num("dsu")
        c.AU_su = self.num("ausu")
        c.AU_ex = self.num("auex")
        c.AU_amb = self.num("auamb")
        c.W_loss0 = self.num("w0")
        c.alpha = self.num("alpha")
        c.N0 = self.num("n0")
        c.dPex_a = 1e5 * self.num("dpa")
        c.dPex_b = 1e5 * self.num("dpb")
        c.M_ref = self.num("mref")
        c.P_out = 1e5 * self.num("pout")
        c.N = self.num("n")
        c.T_amb = self.num("tamb") + 273.15
        c.calculate()
        self._model = c
        self.show_result("m", fmt(c.M, "%.4f"))
        self.show_result("w", fmt(c.W_sh, "%.3f", 1e-3))
        self.show_result("tout", "%.2f" % (c.T_out - 273.15))
        self.show_result("tw", "%.2f" % (c.T_wall - 273.15))
        self.show_result("qamb", fmt(c.Q_amb, "%.1f"))
        self.value = fluid_out(c.Outlet)
        return self.value
