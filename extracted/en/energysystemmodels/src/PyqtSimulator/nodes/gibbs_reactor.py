# -*- coding: utf-8 -*-
"""Nœud Réacteur de Gibbs : équilibre chimique par minimisation de l'énergie
de Gibbs (équivalent RGibbs), calcul délégué à Cantera.

Bloc autonome. Modèle : ``ThermodynamicCycles.GibbsReactor`` (voir sa section
VALIDATION : White, Johnson & Dantzig 1958 retrouvé à 1e-4 mol). Valeurs
pré-remplies = exemple de l'article (atomes de 1/2 N2H4 + 1/2 O2, 3500 K,
750 psi = 51,71 bar, 10 espèces).

Mode « T imposée » : le choix « Alimentation » dit à quelle température entre
la charge. « à la T de sortie (historique) » (défaut, valeurs inchangées au bit
près) laisse ``Inlet.T`` vide : le modèle prend l'alimentation à la T de sortie
et Q est la chaleur de réaction isotherme. « à la T d'alimentation saisie »
pose ``Inlet.T`` = champ « T d'alimentation » : Q inclut alors le chauffage ou
le refroidissement de la charge (four, refroidissement de fumées : Haydary
2019, Ex. 11.1 et 11.3).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GIBBS_REACTOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException


def _composition(text):
    """« A:1, B:0.5 » -> {'A': 1.0, 'B': 0.5} ; erreur explicite sinon."""
    out = {}
    for part in text.replace(";", ",").split(","):
        if not part.strip():
            continue
        if ":" not in part:
            raise ValueError("Composition « %s » : écrire espèce:quantité, séparées par "
                             "des virgules (ex. H2:1, N2:0.5, O2:0.5)." % part.strip())
        sp, x = part.split(":", 1)
        out[sp.strip()] = float(x.strip().replace(" ", ""))
    if not out:
        raise ValueError("Composition d'alimentation vide.")
    return out


@register_node(OP_NODE_GIBBS_REACTOR)
class CalcNode_GibbsReactor(CalcNode):
    icon = "icons/iso_appareil_sous_enveloppe.svg"
    op_code = OP_NODE_GIBBS_REACTOR
    op_title = "Réacteur d'équilibre (Gibbs)"
    content_label_objname = "calc_node_gibbs_reactor"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 490
    WIDTH = 280
    ALIM_HISTORIQUE = "à la T de sortie (historique)"
    ALIM_SAISIE = "à la T d'alimentation saisie"
    CHOICES = [
        ("mode", "Mode", ["T imposée", "Adiabatique"], "T imposée"),
        ("alim", "Alimentation (mode T imposée)", [ALIM_HISTORIQUE, ALIM_SAISIE],
         ALIM_HISTORIQUE),
    ]
    CHOICE_VISIBILITY = {"alim": ("mode", "T imposée")}
    FIELDS = [
        ("feed", "Alimentation, fractions molaires (noms Cantera)", "H2:1, N2:0.5, O2:0.5"),
        ("species", "Produits possibles (vide = tout le mécanisme)",
         "H, H2, H2O, N, N2, NH, NO, O, O2, OH"),
        ("f", "Débit d'alimentation (kg/s)", 1.0),
        ("p", "Pression (bar)", 51.71),
        ("t", "T de sortie, mode T imposée (K)", 3500.0),
        ("tin", "T d'alimentation (K) : adiabatique ou alimentation saisie", 300.0),
    ]
    RESULTS = [
        ("teq", "T d'équilibre (K)"),
        ("q", "Puissance échangée (kW)"),
        ("major", "Espèce majoritaire"),
        ("bal", "Écart bilan atomique (-)"),
    ]
    SIGNAL_LABELS = {
        "T_eq_K": "Température d'équilibre (K)",
        "Q_W": "Puissance échangée (W)",
        "element_balance_error": "Écart du bilan atomique (-)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            from ThermodynamicCycles.GibbsReactor import GibbsReactor
            texte = self.get_param_text("species", "").strip()
            especes = [s.strip() for s in texte.replace(";", ",").split(",") if s.strip()] or None
            r = GibbsReactor.Object(species=especes)
            r.Inlet.set_composition(_composition(self.get_param_text("feed", "")),
                                    basis='mole', P=1e5 * self.num("p"), F=self.num("f"))
            if self.choice("mode", "T imposée") == "T imposée":
                r.mode, r.T_out_K = 'TP', self.num("t")
                if self.choice("alim", self.ALIM_HISTORIQUE) == self.ALIM_SAISIE:
                    r.Inlet.T = self.num("tin")
            else:
                r.mode = 'HP'
                r.Inlet.T = self.num("tin")
            r.calculate()
            self._model = r
            self.show_result("teq", fmt(r.T_eq_K, "%.2f"))
            self.show_result("q", fmt(r.Q_W, "%.3f", 1e-3))
            major = max(r.composition_out, key=r.composition_out.get)
            self.show_result("major", "%s (%.4f)" % (major, r.composition_out[major]))
            self.show_result("bal", fmt(r.element_balance_error, "%.1e"))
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
