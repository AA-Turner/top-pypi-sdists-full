# -*- coding: utf-8 -*-
"""Nœud Osmose inverse (ReverseOsmosis) — dessalement.

Bloc autonome : à partir du débit de perméat produit, du taux de conversion et
des salinités, calcule les pressions osmotiques, la puissance de la pompe HP et
la consommation spécifique par m³ d'eau douce."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_REVERSE_OSMOSIS
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.ReverseOsmosis.ReverseOsmosis import Object as ReverseOsmosis

LOIS_PI = {
    "Van't Hoff (idéale)": "van_t_hoff",
    "Applegate (Seader 2011, éq. 14-92)": "applegate",
    "75,84 kPa par g/L (El-Dessouky 2002)": "tds_lineaire",
}


@register_node(OP_NODE_REVERSE_OSMOSIS)
class CalcNode_ReverseOsmosis(CalcNode):
    icon = "icons/iso_osmose_inverse.svg"
    op_code = OP_NODE_REVERSE_OSMOSIS
    op_title = "Osmose inverse"
    content_label_objname = "calc_node_reverse_osmosis"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 600
    WIDTH = 250
    CHOICES = [
        ("piloi", "Loi de la pression osmotique", list(LOIS_PI), "Van't Hoff (idéale)"),
    ]
    FIELDS = [
        ("mperm", "Débit perméat (kg/s)", 1.0),
        ("recovery", "Taux de conversion (0-1)", 0.10),
        ("sfeed", "Salinité alimentation (g/L)", 35.0),
        ("sperm", "Salinité perméat (g/L)", 0.5),
        ("t", "Température (°C)", 25.0),
        ("ivant", "Coeff. van't Hoff (-)", 2),
        ("dp", "Pression appliquée (bar)", 65.0),
        ("etapump", "Rendement pompe HP (-)", 1.0),
        ("rho", "Masse volumique (kg/m3)", 1025.0),
        ("aperm", "Perméabilité à l'eau A (m/s/Pa, 0 = non définie)", 0.0),
        ("bperm", "Perméabilité au sel B (m/s, 0 = non définie)", 0.0),
    ]
    RESULTS = [
        ("pifeed", "Pression osmotique alim. (bar)"),
        ("piperm", "Pression osmotique perméat (bar)"),
        ("dpi", "Δ pression osmotique (bar)"),
        ("mfeed", "Débit alimentation (kg/s)"),
        ("mbrine", "Débit saumure (kg/s)"),
        ("wcomp", "Puissance pompe HP (kW)"),
        ("wspec", "Conso spécifique (kWh/m3)"),
        ("retention", "Taux de rétention (-)"),
        ("je", "Flux de solvant Je (m/s), éq. 17.7"),
        ("js", "Flux de soluté Js (kg/m2/s), éq. 17.9"),
        ("sbrine", "Salinité saumure (g/L)"),
        ("pibrine", "Pression osmotique saumure (bar)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "pi_feed_bar": "Pression osmotique alimentation (bar)",
        "pi_permeate_bar": "Pression osmotique perméat (bar)",
        "dpi_bar": "Δ pression osmotique (bar)",
        "salinity_brine_g_L": "Salinité saumure (g/L)",
        "pi_brine_bar": "Pression osmotique saumure (bar)",
        "mdot_feed": "Débit alimentation (kg/s)",
        "mdot_brine": "Débit saumure (kg/s)",
        "W_comp_kW": "Puissance pompe HP (kW)",
        "W_specific_kWh_per_m3": "Consommation spécifique (kWh/m³)",
        "retention": "Taux de rétention",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            M = ReverseOsmosis()
            M.mdot_permeate = self.num("mperm")
            M.recovery = self.num("recovery")
            M.salinity_feed_g_L = self.num("sfeed")
            M.salinity_permeate_g_L = self.num("sperm")
            M.T_degC = self.num("t")
            M.i_vant_hoff = self.num("ivant")
            M.osmotic_method = LOIS_PI[self.choice("piloi", "Van't Hoff (idéale)")]
            M.dP_bar = self.num("dp")
            M.eta_pump = self.num("etapump")
            M.rho = self.num("rho")
            a, b = self.num("aperm", 0.0), self.num("bperm", 0.0)
            M.A_perm = a if a > 0 else None
            M.B_perm = b if b > 0 else None
            M.calculate()
            self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("pifeed", fmt(M.pi_feed_bar, "%.2f"))
            self.show_result("piperm", fmt(M.pi_permeate_bar, "%.2f"))
            self.show_result("dpi", fmt(M.dpi_bar, "%.2f"))
            self.show_result("mfeed", fmt(M.mdot_feed, "%.4f"))
            self.show_result("mbrine", fmt(M.mdot_brine, "%.4f"))
            self.show_result("wcomp", fmt(M.W_comp_kW, "%.3f"))
            self.show_result("wspec", fmt(M.W_specific_kWh_per_m3, "%.3f"))
            self.show_result("retention", fmt(M.retention, "%.4f"))
            self.show_result("je", fmt(M.Je_flux, "%.4g"))
            self.show_result("js", fmt(M.Js_flux, "%.4g"))
            self.show_result("sbrine", fmt(M.salinity_brine_g_L, "%.2f"))
            self.show_result("pibrine", fmt(M.pi_brine_bar, "%.2f"))
            self.value = []
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
