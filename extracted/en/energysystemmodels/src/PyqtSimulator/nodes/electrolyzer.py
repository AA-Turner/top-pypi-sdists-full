# -*- coding: utf-8 -*-
"""Nœud Électrolyseur (Electrolyzer) : production d'hydrogène à partir
d'électricité.

Bloc source autonome : piloté par la puissance électrique absorbée `P_el`
(kW). Les flux produits (H2/O2) ne portent pas d'état thermodynamique complet
dans le modèle ; le nœud n'expose donc que des paramètres et affiche les débits
et la chaleur fatale."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_ELECTROLYZER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.Electrolyzer.Electrolyzer import Object as Electrolyzer


@register_node(OP_NODE_ELECTROLYZER)
class CalcNode_Electrolyzer(CalcNode):
    icon = "icons/iso_electrolyzer.svg"
    op_code = OP_NODE_ELECTROLYZER
    op_title = "Électrolyseur"
    content_label_objname = "calc_node_electrolyzer"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 470
    WIDTH = 250
    CHOICES = [
        ("op", "Point de fonctionnement", ["Rendement HHV imposé", "Tension de cellule"],
         "Rendement HHV imposé"),
    ]
    FIELDS = [
        ("pel", "Puissance électrique (kW)", 1000.0),
        ("eta", "Rendement HHV (-)", 0.70),
        ("vcell", "Tension de cellule (V)", 1.9),
        ("ncells", "Nombre de cellules (-)", 100),
        ("etaf", "Rendement faradique (-)", 1.0),
        ("tout", "T° sortie H2 (°C)", 60.0),
        ("pout", "Pression sortie H2 (bar)", 30.0),
    ]
    RESULTS = [
        ("etahhv", "Rendement HHV effectif (-)"),
        ("mh2", "Débit H2 (kg/h)"),
        ("mo2", "Débit O2 (kg/h)"),
        ("qwaste", "Chaleur fatale (kW)"),
        ("spec", "Énergie spéc. (kWh/kg H2)"),
        ("istack", "Courant de pile (A)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "P_el_W": "Puissance électrique (W)",
        "eta_HHV_out": "Rendement HHV effectif",
        "mdot_H2": "Débit H2 (kg/s)",
        "mdot_O2": "Débit O2 (kg/s)",
        "Q_waste": "Chaleur fatale (W)",
        "spec_energy_kWh_per_kg": "Énergie spécifique (kWh/kg H2)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            M = Electrolyzer()
            M.P_el_W = self.num("pel") * 1000.0
            M.eta_HHV = self.num("eta")
            if self.choice("op", "Rendement HHV imposé") == "Tension de cellule":
                # rendement = V_tn/V_cell x eta_faraday (V_tn HHV = 1,481 V)
                M.V_cell = self.num("vcell")
                M.n_cells = max(1, int(round(self.num("ncells", 1))))
                M.eta_faraday = self.num("etaf")
            M.T_out_degC = self.num("tout")
            M.P_out_bar = self.num("pout")
            M.calculate()
            self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("etahhv", fmt(M.eta_HHV_out, "%.3f"))
            self.show_result("mh2", fmt(M.mdot_H2, "%.3f", 3600.0))
            self.show_result("mo2", fmt(M.mdot_O2, "%.3f", 3600.0))
            self.show_result("qwaste", fmt(M.Q_waste, "%.3f", 1e-3))
            self.show_result("spec", fmt(M.spec_energy_kWh_per_kg, "%.2f"))
            self.show_result("istack", fmt(M.I_stack, "%.1f"))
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
