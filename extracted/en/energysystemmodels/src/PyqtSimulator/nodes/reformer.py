# -*- coding: utf-8 -*-
"""Nœud Reformer — reformage vapeur du méthane (SMR), production d'hydrogène.

Bloc autonome : à partir du débit de méthane, du rapport vapeur/carbone et des
taux de conversion, calcule les flux molaires du syngas (H2, CO, CO2), le
rendement en H2 et la chaleur endothermique du reformage."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_REFORMER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.Reformer.Reformer import Object as Reformer


#: Libellés -> options de ``Reformer`` (voir sa docstring : 'exact' + 'cantera'
#: retombe sur GibbsReactor à 1e-6 ; corrélation de Kp non sourcée, -3 à -13 %).
WGS_METHODES = {"Approximation Kp/(1+Kp)": "legacy",
                "Équilibre exact (avancement)": "exact"}
WGS_KP = {"Corrélation": "correlation", "Cantera (NASA)": "cantera"}


@register_node(OP_NODE_REFORMER)
class CalcNode_Reformer(CalcNode):
    icon = "icons/iso_reformeur.svg"
    op_code = OP_NODE_REFORMER
    op_title = "Reformage vapeur (H2)"
    content_label_objname = "calc_node_reformer"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 400
    WIDTH = 250
    CHOICES = [
        ("wgseq", "Équilibre WGS à T", ["Non", "Oui"], "Non"),
        # options du modèle (2026-12-01), défauts inchangés au bit près
        ("wgsm", "Calcul de l'équilibre WGS", list(WGS_METHODES), "Approximation Kp/(1+Kp)"),
        ("wgskp", "Source de Kp WGS", list(WGS_KP), "Corrélation"),
    ]
    FIELDS = [
        ("mch4", "Débit méthane (kg/s)", 1.0),
        ("nch4", "Débit molaire CH4 (mol/s, 0 = débit massique)", 0.0),
        ("sc", "Rapport vapeur/carbone (-)", 3.0),
        ("xreform", "Taux conversion CH4 (0-1)", 1.0),
        ("xwgs", "Fraction CO déplacée WGS (0-1)", 0.0),
        ("treactor", "T° réacteur (°C)", 800.0),
    ]
    RESULTS = [
        ("nh2", "Débit H2 (mol/s)"),
        ("nco", "Débit CO (mol/s)"),
        ("nco2", "Débit CO2 (mol/s)"),
        ("mdoth2", "Débit H2 (kg/s)"),
        ("h2yield", "Rendement H2 (mol/mol CH4)"),
        ("qreform", "Chaleur reformage (kW)"),
        ("kpwgs", "Kp WGS (-)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "n_H2": "Débit H2 (mol/s)",
        "n_CO": "Débit CO (mol/s)",
        "n_CO2": "Débit CO2 (mol/s)",
        "mdot_H2": "Débit H2 (kg/s)",
        "H2_yield": "Rendement H2 (mol/mol CH4)",
        "Q_reform_W": "Chaleur de reformage (W)",
        "Kp_wgs": "Kp WGS",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            M = Reformer()
            M.mdot_CH4 = self.num("mch4")
            n_ch4 = self.num("nch4", 0.0)
            M.n_CH4_in = n_ch4 if n_ch4 > 0 else None     # prioritaire si saisi
            M.steam_carbon_ratio = self.num("sc")
            M.X_reform = self.num("xreform")
            M.X_wgs = self.num("xwgs")
            M.T_reactor_degC = self.num("treactor")
            M.use_wgs_equilibrium = (self.choice("wgseq", "Non") == "Oui")
            M.wgs_method = WGS_METHODES[self.choice("wgsm", "Approximation Kp/(1+Kp)")]
            M.wgs_Kp_method = WGS_KP[self.choice("wgskp", "Corrélation")]
            M.calculate()
            self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("nh2", fmt(M.n_H2, "%.4f"))
            self.show_result("nco", fmt(M.n_CO, "%.4f"))
            self.show_result("nco2", fmt(M.n_CO2, "%.4f"))
            self.show_result("mdoth2", fmt(M.mdot_H2, "%.5f"))
            self.show_result("h2yield", fmt(M.H2_yield, "%.3f"))
            self.show_result("qreform", fmt(M.Q_reform_W, "%.3f", 1e-3))
            self.show_result("kpwgs", fmt(M.Kp_wgs, "%.4g"))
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
