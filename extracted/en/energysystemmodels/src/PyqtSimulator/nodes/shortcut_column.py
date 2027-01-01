# -*- coding: utf-8 -*-
"""Nœud Colonne de distillation (méthode courte Fenske-Underwood-Gilliland).

Bloc autonome sur ``Distillation.ShortcutColumn`` (volatilités et enthalpies
CoolProp ; voir sa section VALIDATION : Seader 2011 ch. 9, Gilliland 1940).
Valeurs pré-remplies = cas V du Tableau I de Gilliland 1940 : benzène /
toluène 0,55 -> distillat 0,95, résidu 0,05, alimentation liquide saturée,
1 atm ; R = 1,2 R_min.

Options (2026-12-11, défaut inchangé) : « Condenseur » Total / Partiel
(distillat vapeur saturée, T de tête = point de rosée) ; résultat « Étage
d'alimentation (Kirkbride) », Haydary 2019 éq. 6.13 p. 129.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SHORTCUT_COLUMN
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException


def _composition(text):
    out = {}
    for part in text.replace(";", ",").split(","):
        if not part.strip():
            continue
        if ":" not in part:
            raise ValueError("Composition « %s » : écrire espèce:fraction, séparées par "
                             "des virgules (ex. Benzene:0.55, Toluene:0.45)." % part.strip())
        sp, x = part.split(":", 1)
        out[sp.strip()] = float(x.strip().replace(" ", ""))
    if not out:
        raise ValueError("Composition d'alimentation vide.")
    return out


_CONDENSEURS = {"Total": "total", "Partiel": "partial"}


@register_node(OP_NODE_SHORTCUT_COLUMN)
class CalcNode_ShortcutColumn(CalcNode):
    icon = "icons/iso_colonne_distillation.svg"
    op_code = OP_NODE_SHORTCUT_COLUMN
    op_title = "Colonne de distillation (méthode courte)"
    content_label_objname = "calc_node_shortcut_column"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 580
    WIDTH = 290
    CHOICES = [
        ("eos", "Équation d'état (CoolProp)", ["PR", "SRK", "HEOS"], "PR"),
        ("cond", "Condenseur", ["Total", "Partiel"], "Total"),
    ]
    FIELDS = [
        ("feed", "Alimentation, fractions molaires (noms CoolProp)", "Benzene:0.55, Toluene:0.45"),
        ("lk", "Clé légère", "Benzene"),
        ("hk", "Clé lourde", "Toluene"),
        ("rlk", "Récupération clé légère au distillat (-)", 0.959596),
        ("rhk", "Récupération clé lourde au résidu (-)", 0.938272),
        ("f", "Débit d'alimentation (kg/s)", 1.0),
        ("p", "Pression de colonne (bar)", 1.01325),
        ("q", "État thermique de l'alimentation q (-)", 1.0),
        ("rfac", "Reflux R / R_min (-)", 1.2),
    ]
    RESULTS = [
        ("nmin", "N_min (étages)"),
        ("rmin", "R_min (-)"),
        ("n", "N (étages)"),
        ("nf", "Étage d'alimentation (Kirkbride)"),
        ("qc", "Condenseur (kW)"),
        ("qr", "Rebouilleur (kW)"),
        ("td", "T distillat (°C)"),
        ("tb", "T résidu (°C)"),
    ]
    SIGNAL_LABELS = {
        "N_min": "Nombre minimal d'étages",
        "R_min": "Reflux minimal",
        "N": "Nombre d'étages",
        "feed_stage_Kirkbride": "Étage d'alimentation (Kirkbride)",
        "Q_condenser_W": "Puissance du condenseur (W)",
        "Q_reboiler_W": "Puissance du rebouilleur (W)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            from Distillation import ShortcutColumn
            c = ShortcutColumn.Object()
            c.Inlet.set_composition(_composition(self.get_param_text("feed", "")),
                                    basis='mole', P=1e5 * self.num("p"), F=self.num("f"))
            c.light_key = self.get_param_text("lk", "").strip()
            c.heavy_key = self.get_param_text("hk", "").strip()
            c.recovery_LK = self.num("rlk")
            c.recovery_HK = self.num("rhk")
            c.q = self.num("q")
            c.reflux_factor = self.num("rfac")
            c.backend = self.choice("eos", "PR")
            c.condenser = _CONDENSEURS[self.choice("cond", "Total")]
            c.calculate()
            self._model = c
            self.show_result("nmin", fmt(c.N_min, "%.2f"))
            self.show_result("rmin", fmt(c.R_min, "%.3f"))
            self.show_result("n", fmt(c.N, "%.2f"))
            self.show_result("nf", fmt(c.feed_stage_Kirkbride, "%.2f"))
            self.show_result("qc", fmt(c.Q_condenser_W, "%.2f", 1e-3))
            self.show_result("qr", fmt(c.Q_reboiler_W, "%.2f", 1e-3))
            self.show_result("td", "%.2f" % (c.T_distillate_K - 273.15))
            self.show_result("tb", "%.2f" % (c.T_bottoms_K - 273.15))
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
