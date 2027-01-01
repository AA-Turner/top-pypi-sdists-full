# -*- coding: utf-8 -*-
"""Nœud Séparateur de constituants : séparation SPÉCIFIÉE par espèce (« split
fractions »), équivalent du « Sep » / « Component Splitter » des simulateurs de
procédés (Aspen Plus Sep, HYSYS Component Splitter).

Bloc autonome. Modèle : ``Separation.ComponentSeparator`` (Seader, Henley &
Roper 2011 ch. 1 §1.7 p. 14-16, éq. 1-1 à 1-3). Le nœud ne calcule RIEN
lui-même : il lit l'alimentation et les SF, appelle
``ComponentSeparator.calculate()`` et affiche les deux produits. Bilan
matière seul : ni enthalpie, ni pression, ni équilibre (cf. le modèle).

Valeurs pré-remplies = Haydary 2019 Example 7.3 (filtre des cristaux de
CuSO4·5H2O, Table 7.5 p. 163) : 98 % des cristaux et 0,1 % du liquide vers
CRYSTAL. Rejoué dans ``test/ThermodynamicCycles/Haydary/test_haydary_ch7_9_filtre.py``.

Ajouté le 2026-12-12 (VB86, proposition de l'agent Haydary ch. 7-9).
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_COMPONENT_SEPARATOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode
from PyqtSimulator.nodes.kremser_cascade import _debits
from NodeEditor.nodeeditor.utils import dumpException


def _liste(d):
    return "; ".join("%s:%.6g" % (sp, v) for sp, v in d.items())


@register_node(OP_NODE_COMPONENT_SEPARATOR)
class CalcNode_ComponentSeparator(CalcNode):
    icon = "icons/iso_separateur_constituants.svg"
    op_code = OP_NODE_COMPONENT_SEPARATOR
    op_title = "Séparateur de constituants (split fractions)"
    content_label_objname = "calc_node_component_separator"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 470
    WIDTH = 300
    FIELDS = [
        ("alim", "Alimentation, espèce:débit (unité libre)",
         "H2O:301.18; CuSO4.5H2O:412.371; Cu2+:14.4899; SO4--:21.9053"),
        ("sf", "Split fractions vers le produit 1, espèce:SF (0-1)",
         "H2O:0.001; CuSO4.5H2O:0.98; Cu2+:0.001; SO4--:0.001"),
    ]
    RESULTS = [
        ("p1", "Produit 1, espèce:débit"),
        ("f1", "Débit total produit 1"),
        ("p2", "Produit 2, espèce:débit"),
        ("f2", "Débit total produit 2"),
        ("bal", "Écart bilan matière (-)"),
    ]
    SIGNAL_LABELS = {"F1": "Débit total produit 1", "F2": "Débit total produit 2"}

    def evalImplementation(self):
        self._model = None
        try:
            from Separation.ComponentSeparator import ComponentSeparator
            alim = _debits(self.get_param_text("alim", ""), "Alimentation")
            sf = _debits(self.get_param_text("sf", ""), "Split fraction")
            sep = ComponentSeparator(sf)
            p1, p2 = sep.calculate(alim)
            sep.F1, sep.F2 = sum(p1.values()), sum(p2.values())
            self._model = sep
            entrant = sum(alim.values())
            ecart = abs(entrant - sep.F1 - sep.F2) / max(entrant, 1e-300)
            self.show_result("p1", _liste(p1))
            self.show_result("f1", "%.6g" % sep.F1)
            self.show_result("p2", _liste(p2))
            self.show_result("f2", "%.6g" % sep.F2)
            self.show_result("bal", "%.1e" % ecart)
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
