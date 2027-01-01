# -*- coding: utf-8 -*-
"""Nœud Machine à absorption (AbsorptionChiller) : froid produit à partir de
chaleur motrice (LiBr/H2O).

Bloc autonome : le modèle n'a pas besoin d'un port fluide connecté. Le froid
produit est fixé par le paramètre `Q_evap` (kW) et les niveaux de température ;
le nœud n'expose donc que des paramètres et affiche les indicateurs (COP,
chaleur motrice, rejets)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_ABSORPTION_CHILLER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.AbsorptionChiller.AbsorptionChiller import Object as AbsorptionChiller


@register_node(OP_NODE_ABSORPTION_CHILLER)
class CalcNode_AbsorptionChiller(CalcNode):
    icon = "icons/iso_absorption_chiller.svg"
    op_code = OP_NODE_ABSORPTION_CHILLER
    op_title = "Machine à absorption"
    content_label_objname = "calc_node_absorption_chiller"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 450
    WIDTH = 240
    FIELDS = [
        ("tevap", "T° évaporateur / froid (°C)", 5.0),
        ("tcond", "T° condenseur (°C)", 35.0),
        ("tabs", "T° absorbeur (°C)", 35.0),
        ("tgen", "T° générateur / moteur (°C)", 90.0),
        ("eta2", "Rendement 2nd principe (-)", 0.46),
        ("copimp", "COP imposé (-, 0 = déduit de η_II)", 0.0),
        ("qevap", "Puissance frigorifique (kW)", 100.0),
    ]
    RESULTS = [
        ("cop", "COP effectif (-)"),
        ("coprev", "COP réversible (-)"),
        ("qgen", "Chaleur motrice Q_gen (kW)"),
        ("qrej", "Chaleur rejetée (kW)"),
        ("qevap", "Froid produit (kW)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "COP_out": "COP effectif (-)",
        "COP_rev": "COP réversible (-)",
        "Q_evap": "Froid produit (W)",
        "Q_gen": "Chaleur motrice Q_gen (W)",
        "Q_reject": "Chaleur rejetée (W)",
        "circulation_ratio": "Taux de circulation (-)",
        "X_dilute": "Solution diluée (% LiBr)",
        "X_concentrated": "Solution concentrée (% LiBr)",
        "P_evap_kPa": "Pression évaporateur (kPa)",
        "P_cond_kPa": "Pression condenseur (kPa)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            M = AbsorptionChiller()
            M.T_evap_degC = self.num("tevap")
            M.T_cond_degC = self.num("tcond")
            M.T_abs_degC = self.num("tabs")
            M.T_gen_degC = self.num("tgen")
            M.eta_II = self.num("eta2")
            cop = self.num("copimp", 0.0)
            M.COP = cop if cop > 0 else None          # prioritaire sur eta_II
            M.Q_evap_W = self.num("qevap") * 1000.0
            M.calculate()
            self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("cop", fmt(M.COP_out, "%.3f"))
            self.show_result("coprev", fmt(M.COP_rev, "%.3f"))
            self.show_result("qgen", fmt(M.Q_gen, "%.3f", 1e-3))
            self.show_result("qrej", fmt(M.Q_reject, "%.3f", 1e-3))
            self.show_result("qevap", fmt(M.Q_evap, "%.3f", 1e-3))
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
