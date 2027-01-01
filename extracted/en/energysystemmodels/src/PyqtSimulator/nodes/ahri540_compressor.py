# -*- coding: utf-8 -*-
"""Nœud Compresseur à cartes AHRI 540 : débit et puissance par le polynôme à
dix coefficients du constructeur (AHRI 540-2015, éq. 1).

Entrée 0 : aspiration (frigorigène, P et h) ; sortie 0 : refoulement à la
pression saisie. Modèle : ``ThermodynamicCycles.Compressor.ahri540``
(températures de rosée CoolProp, correction de surchauffe annexe D,
refoulement adiabatique déclaré ; voir sa section VALIDATION). Les cartes par
DÉFAUT sont CONSTANTES (0,05 kg/s, 5 kW) : elles ne décrivent aucun
compresseur réel et doivent être remplacées par celles du constructeur.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AHRI540_COMPRESSOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Compressor import ahri540 as A
from ThermodynamicCycles.Connect import Fluid_connect


def _coefficients(texte, nom):
    vals = [float(v) for v in str(texte).replace(";", ",").split(",") if v.strip()]
    if len(vals) != 10:
        raise ValueError("%s : dix coefficients C1..C10 attendus (%d lus)" % (nom, len(vals)))
    return vals


@register_node(OP_NODE_AHRI540_COMPRESSOR)
class CalcNode_AHRI540Compressor(CalcNode):
    icon = "icons/iso_compresseur_cartes_ahri540.svg"
    op_code = OP_NODE_AHRI540_COMPRESSOR
    op_title = "Compresseur (cartes AHRI 540)"
    content_label_objname = "calc_node_ahri540_compressor"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 520
    WIDTH = 280
    CHOICES = [
        ("env", "Enveloppe AHRI 540 (Tableau 2)", ["Imposée", "Non vérifiée"], "Imposée"),
    ]
    FIELDS = [
        ("pout", "Pression de refoulement (bar)", 12.0),
        ("cmass", "Carte débit C1..C10 (kg/s, °C) — À REMPLACER",
         "0.05,0,0,0,0,0,0,0,0,0"),
        ("cpower", "Carte puissance C1..C10 (W, °C) — À REMPLACER",
         "5000,0,0,0,0,0,0,0,0,0"),
        ("sh", "Surchauffe des cartes (K)", 11.0),
        ("fv", "Facteur Fv (annexe D, 1 = approximation)", 1.0),
        ("floss", "Part de W perdue vers l'ambiance (-)", 0.0),
    ]
    RESULTS = [
        ("ts", "Rosée aspiration tS (°C)"),
        ("td", "Rosée refoulement tD (°C)"),
        ("reg", "Région AHRI 540"),
        ("m", "Débit (kg/s)"),
        ("w", "Puissance absorbée (kW)"),
        ("tout", "T refoulement (°C)"),
    ]

    def evalOperation(self, input1, input2):
        c = A.Object()
        Fluid_connect(c.Inlet, make_fluid_port(input1))
        c.P_out = self.num("pout") * 1e5
        c.C_mass = _coefficients(self.get_param_text("cmass", ""), "carte débit")
        c.C_power = _coefficients(self.get_param_text("cpower", ""), "carte puissance")
        c.rated_superheat_K = self.num("sh")
        c.Fv = self.num("fv", 1.0)
        c.f_loss = self.num("floss", 0.0)
        c.check_envelope = self.choice("env", "Imposée") == "Imposée"
        c.calculate()
        self._model = c
        from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
        t_out = ThermoPropsSI('T', 'P', c.Outlet.P, 'H', c.Outlet.h, c.Outlet.fluid) - 273.15
        self.show_result("ts", fmt(c.tS_C, "%.2f"))
        self.show_result("td", fmt(c.tD_C, "%.2f"))
        self.show_result("reg", str(c.region) if c.region is not None else "non vérifiée")
        self.show_result("m", fmt(c.mass_flow, "%.4f"))
        self.show_result("w", fmt(c.W_elec, "%.3f", 1e-3))
        self.show_result("tout", fmt(t_out, "%.2f"))
        self.value = fluid_out(c.Outlet)
        return self.value
