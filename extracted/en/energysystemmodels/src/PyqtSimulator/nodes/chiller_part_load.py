# -*- coding: utf-8 -*-
"""Nœud « Groupe froid à charge partielle » (op 714, autonome, sans port).

Frontend de ``ThermodynamicCycles.ChillerPerf.part_load`` : la courbe de
puissance du constructeur (charge %, puissance %) devient une ``CourbePLR``
(facteur d'EER = charge / puissance), puis ``GroupeFroidChargePartielle`` rend
le PLR, l'EER réel, la puissance du compresseur, les auxiliaires et la mise à
l'arrêt sous le seuil de modulation. Pré-rempli : groupe à vis d'ASHRAE HVAC
S&E 2024, ch. 43, Fig. 13 p. 43.15 (courbe « 5 K de moins à l'entrée du
condenseur », relevée sur la figure), modulation jusqu'à 10 % (même page).
L'EER nominal et la capacité sont des données de la machine : leurs valeurs
par défaut ne servent qu'à rendre la puissance relative lisible.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_CHILLER_PART_LOAD
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.ChillerPerf.part_load import CourbePLR, GroupeFroidChargePartielle


def _liste(texte):
    try:
        return [float(t.strip()) for t in str(texte).replace(";", ",").split(",") if t.strip()]
    except ValueError:
        raise ValueError("Courbe : écrire des nombres séparés par des virgules (« %s »)" % texte)


@register_node(OP_NODE_CHILLER_PART_LOAD)
class CalcNode_ChillerPartLoad(CalcNode):
    icon = "icons/iso_groupe_froid_charge_partielle.svg"
    op_code = OP_NODE_CHILLER_PART_LOAD
    op_title = "Groupe froid à charge partielle"
    content_label_objname = "calc_node_chiller_part_load"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 560
    WIDTH = 290
    FIELDS = [
        ("charges", "Courbe : charges (%)", "15, 25, 35, 45, 55, 65, 75, 85, 100"),
        ("puissances", "Courbe : puissances (%)", "23.9, 29.7, 36.1, 42.6, 51.3, 60.7, 71.4, 82.3, 100"),
        ("coupure", "Seuil de modulation (PLR, arrêt en dessous)", 0.10),
        ("eer", "EER nominal (donnée machine)", 5.0),
        ("capacite", "Capacité nominale (kW)", 100.0),
        ("demande", "Demande de froid (kW)", 50.0),
        ("aux_fixe", "Auxiliaires fixes (kW)", 0.0),
        ("aux_var", "Auxiliaires proportionnels (kW à 100 %)", 0.0),
    ]
    RESULTS = [
        ("plr", "Taux de charge PLR (-)"),
        ("facteur", "Facteur d'EER (-)"),
        ("eer", "EER réel (-)"),
        ("wrel", "Puissance compresseur / nominale (%)"),
        ("wcomp", "Puissance compresseur (kW)"),
        ("wtot", "Puissance totale (kW)"),
        ("etat", "État"),
    ]
    SIGNAL_LABELS = {
        "plr": "Taux de charge PLR (-)",
        "eer_reel": "EER réel (-)",
        "w_comp_kW": "Puissance compresseur (kW)",
        "w_total_kW": "Puissance totale (kW)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            charges = _liste(self.get_param_text("charges", ""))
            puissances = _liste(self.get_param_text("puissances", ""))
            if len(charges) != len(puissances):
                raise ValueError("autant de charges que de puissances")
            if any(p <= 0 for p in puissances):
                raise ValueError("puissances de la courbe > 0")
            courbe = CourbePLR([(c / 100.0, (c / 100.0) / (p / 100.0))
                                for c, p in zip(charges, puissances)],
                               plr_coupure=self.num("coupure"))
            g = GroupeFroidChargePartielle(
                eer_nominal=self.num("eer"), courbe=courbe,
                puissance_aux_fixe_kW=self.num("aux_fixe"),
                puissance_aux_variable_kW=self.num("aux_var"))
            cap = self.num("capacite")
            r = g.calculer(self.num("demande"), cap)
            self._model = r
            w_nom = cap / g.eer_nominal
            self.show_result("plr", fmt(r["plr"], "%.3f"))
            self.show_result("facteur", fmt(r.get("facteur", 0.0), "%.4f"))
            self.show_result("eer", fmt(r["eer_reel"], "%.3f"))
            self.show_result("wrel", fmt(100.0 * r["w_comp_kW"] / w_nom, "%.2f"))
            self.show_result("wcomp", fmt(r["w_comp_kW"], "%.3f"))
            self.show_result("wtot", fmt(r["w_total_kW"], "%.3f"))
            self.show_result("etat", "marche" if r["marche"] else "arrêt")
            self.value = []
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("\n".join(r["avertissements"]))
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
