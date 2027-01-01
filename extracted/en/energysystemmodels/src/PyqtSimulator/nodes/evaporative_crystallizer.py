# -*- coding: utf-8 -*-
"""Nœud Cristalliseur évaporatif : bilan matière d'un cristalliseur à un sel,
éventuellement hydraté (équivalent du bloc « Crystallizer » d'Aspen Plus en
spécification de solubilité).

Entrée de fluide FACULTATIVE (24/12/2026) : solution d'un sel anhydre dans l'eau (deux
constituants) ; elle remplace la masse et le titre saisis, les résultats sont alors en kg/h.
Sorties : vapeur d'eau, cristaux, solution mère. Modèle : ``Separation.EvaporativeCrystallizer`` (Seader, Henley
& Roper 2011 ch. 4 §4.10.1 p. 166, éq. 4-33 et exemple 4.17). Le nœud ne
calcule RIEN lui-même : il convertit la solubilité saisie et affiche ce que
rend ``EvaporativeCrystallizer.calculate()``.

Solubilité saisie en g de sel ANHYDRE par kg d'eau, comme les tables de
solubilité usuelles ; le modèle attend une fraction massique :
s = g / (1000 + g). Aucune table de solubilité n'est fournie : c'est une
DONNÉE du cas (invariant n° 1).

Valeurs pré-remplies = Haydary 2019 Example 7.2 à 20 °C (CuSO4·5H2O,
p. 160-162) : 5 000 kg/h à 6 %, évaporé jusqu'à 40 % (450 kg/h d'eau
restante), solubilité 207 g/kg d'eau (Table 7.3). Écart à Aspen Plus
(366,4 kg/h de cristaux pour 412,4, -11,1 %) DOCUMENTÉ dans
``test/ThermodynamicCycles/Haydary/test_haydary_ch7_9_cristallisoir_cuso4.py``.

Ajouté le 2026-12-12 (VB86, proposition de l'agent Haydary ch. 7-9).
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_EVAPORATIVE_CRYSTALLIZER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, port_relie
from NodeEditor.nodeeditor.utils import dumpException


@register_node(OP_NODE_EVAPORATIVE_CRYSTALLIZER)
class CalcNode_EvaporativeCrystallizer(CalcNode):
    icon = "icons/iso_cristalliseur_evaporatif.svg"
    op_code = OP_NODE_EVAPORATIVE_CRYSTALLIZER
    op_title = "Cristalliseur évaporatif"
    content_label_objname = "calc_node_evaporative_crystallizer"

    SOCKET_POS_INPUTS = [('center', 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [('center', 50, 0, -30), ('center', 50, 0, 30), ('center', 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1, 1]
    #: sans liaison, le nœud calcule avec ses champs (comportement d'origine)
    OPTIONAL_INPUT_INDICES = (0,)
    HEIGHT = 560
    WIDTH = 300
    FIELDS = [
        ("f", "Solution entrante (masse, unité libre)", 5000.0),
        ("w", "Titre en sel anhydre (fraction massique)", 0.06),
        ("evap", "Fraction de l'eau entrante évaporée (0-1)", 1.0 - 450.0 / 4700.0),
        ("sol", "Solubilité à T de marche (g sel anhydre / kg d'eau)", 207.0),
        ("n", "Molécules d'eau de l'hydrate (0 = anhydre)", 5),
        ("msel", "Masse molaire du sel anhydre (g/mol)", 159.6086),
        ("meau", "Masse molaire de l'eau (g/mol)", 18.015268),
    ]
    RESULTS = [
        ("cr", "Cristaux (hydrate compris)"),
        ("ev", "Eau évaporée"),
        ("ws", "Sel anhydre resté en solution"),
        ("we", "Eau de la solution mère"),
        ("sat", "Solution mère saturée"),
    ]
    SIGNAL_LABELS = {"masse_cristaux": "Cristaux"}

    def evalImplementation(self):
        self._model = None
        try:
            from Separation.EvaporativeCrystallizer import EvaporativeCrystallizer
            g = self.num("sol")
            if not g > 0:
                raise ValueError("Solubilité %r g/kg d'eau : une valeur positive est "
                                 "attendue (donnée du cas, aucune table fournie)." % g)
            entrant, sel = port_relie(self, 0), "sel"
            masse, titre = self.num("f"), self.num("w")
            if entrant is not None:
                sel, masse, titre = EvaporativeCrystallizer.lire_courant(entrant)
                masse *= 3600.0
            c = EvaporativeCrystallizer(
                masse, titre, self.num("evap"), g / (1000.0 + g),
                moles_eau_hydrate=self.num("n"), masse_molaire_sel=self.num("msel"),
                masse_molaire_eau=self.num("meau"))
            r = c.calculate()
            self._model = r
            self.show_result("cr", fmt(r.masse_cristaux, "%.4f"))
            self.show_result("ev", fmt(r.masse_eau_evaporee, "%.4f"))
            self.show_result("ws", fmt(r.masse_sel_en_solution, "%.4f"))
            self.show_result("we", fmt(r.masse_eau_en_solution, "%.4f"))
            self.show_result("sat", "Oui" if r.saturee else "Non (aucun cristal)")
            # sans courant relié, l'unité de masse est libre : aucun débit en kg/s à transmettre
            self.value = [] if entrant is None else [
                fluid_out(p) for p in r.courants(sel, 1.0 / 3600.0, P=entrant.P)]
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
