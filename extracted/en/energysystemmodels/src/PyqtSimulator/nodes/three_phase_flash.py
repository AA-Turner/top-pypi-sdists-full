# -*- coding: utf-8 -*-
"""Nœud Flash triphasique (NRTL) : décanteur liquide-liquide-vapeur à T et P
imposées, équivalent du bloc « Flash3 » d'Aspen Plus.

Bloc autonome. Modèle : ``Separation.ThreePhaseFlash`` (section VALIDATION :
Al-Malah 2017 ch. 4, FLSH3-2 retrouvé à 0,002 kg/h). Les alimentations sont
SOMMÉES (mélangeur en amont, sans perte de charge) ; la température du flash
étant imposée, leur température n'intervient pas dans le partage.
Valeurs pré-remplies = exemple du livre : FL1-H2O + 50 kg/h de MIBK, 50 °C,
1 atm, paramètres NRTL APV88 VLE-IG de la Fig. 3.2 p. 73.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_THREE_PHASE_FLASH
from PyqtSimulator.calc_node_base import lire_nombre
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, port_relie
from NodeEditor.nodeeditor.utils import dumpException


def _debits(text):
    """« acetone:10.177, water:42.865 » -> {'acetone': 10.177, ...} (kg/h)."""
    out = {}
    for part in text.split(","):
        if not part.strip():
            continue
        if ":" not in part:
            raise ValueError("Alimentation « %s » : écrire constituant:débit en kg/h, "
                             "séparés par des virgules." % part.strip())
        sp, x = part.rsplit(":", 1)
        v = lire_nombre(x, None, "débit de " + sp.strip())
        if v is None or v < 0:
            raise ValueError("Débit de %s manquant ou négatif." % sp.strip())
        out[sp.strip()] = out.get(sp.strip(), 0.0) + v
    if not out:
        raise ValueError("Alimentation vide.")
    return out


def _nrtl(text):
    """« i/j: aij aji bij bji cij ; ... » -> {(i, j): (aij, aji, bij, bji, cij)}."""
    out = {}
    for part in text.split(";"):
        if not part.strip():
            continue
        try:
            couple, vals = part.split(":", 1)
            i, j = (c.strip() for c in couple.split("/"))
            v = [lire_nombre(x, None, "NRTL %s/%s" % (i, j)) for x in vals.split()]
        except ValueError as e:
            raise ValueError("Paramètres NRTL « %s » : écrire i/j: AIJ AJI BIJ BJI CIJ, "
                             "couples séparés par « ; » (%s)." % (part.strip(), e))
        if len(v) != 5:
            raise ValueError("Paramètres NRTL %s/%s : 5 valeurs attendues (AIJ AJI BIJ BJI "
                             "CIJ), %d reçues." % (i, j, len(v)))
        out[(i, j)] = tuple(v)
    return out


@register_node(OP_NODE_THREE_PHASE_FLASH)
class CalcNode_ThreePhaseFlash(CalcNode):
    icon = "icons/iso_flash_triphasique.svg"
    op_code = OP_NODE_THREE_PHASE_FLASH
    op_title = "Flash triphasique (NRTL)"
    content_label_objname = "calc_node_three_phase_flash"

    SOCKET_POS_INPUTS = [('center', 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [('center', 50, 0, -22), ('center', 50, 37, 0), ('center', 50, 0, 22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1, 1]
    #: sans liaison, le nœud calcule avec ses champs (comportement d'origine)
    OPTIONAL_INPUT_INDICES = (0,)
    HEIGHT = 520
    WIDTH = 300
    FIELDS = [
        ("species", "Constituants (noms thermo)", "acetone, water, methyl isobutyl ketone"),
        ("feed", "Alimentations cumulées, constituant:kg/h",
         "acetone:10.177, water:42.865, methyl isobutyl ketone:1.428, "
         "methyl isobutyl ketone:50"),
        ("nrtl", "NRTL i/j: AIJ AJI BIJ BJI CIJ ; …",
         "acetone/water: 6.3981 0.0544 -1808.99 419.972 0.3 ; "
         "acetone/methyl isobutyl ketone: -5.4452 5.3013 1833.52 -1735.91 0.3 ; "
         "water/methyl isobutyl ketone: 9.16294 -3.23048 -1248.74 1208.88 0.2"),
        ("t", "Température du flash (°C)", 50.0),
        ("p", "Pression du flash (bar)", 1.01325),
        ("key2", "Constituant clé de la 2e phase liquide (vide = la plus dense)", ""),
    ]
    RESULTS = [
        ("phases", "Phases présentes"),
        ("vap", "Vapeur (kg/h)"),
        ("l1", "1re phase liquide (kg/h)"),
        ("l2", "2e phase liquide (kg/h)"),
        ("w1", "1re phase, fractions massiques"),
        ("w2", "2e phase, fractions massiques"),
        ("res", "Résidu ln(fugacité) / statut"),
    ]
    SIGNAL_LABELS = {
        "vapor_fraction": "Fraction vaporisée (-)",
        "residual": "Résidu ln(fugacité) (-)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            from Separation.ThreePhaseFlash import Object
            especes = [s.strip() for s in self.get_param_text("species", "").split(",")
                       if s.strip()]
            entrant = port_relie(self, 0)      # facultatif : remplace les alimentations saisies
            if entrant is not None:
                from ThermodynamicCycles.FluidPort.debits_especes import debits_massiques
                kg = {s: 3600.0 * m for s, m in debits_massiques(entrant, especes).items()}
            else:
                kg = _debits(self.get_param_text("feed", ""))
            f = Object()
            f.species, f.nrtl = especes, _nrtl(self.get_param_text("nrtl", ""))
            f.T, f.P = self.num("t") + 273.15, 1e5 * self.num("p")
            f.key_component_liquid2 = self.get_param_text("key2", "").strip() or None
            total = sum(kg.values())
            f.Inlet.set_composition({s: v / total for s, v in kg.items()}, basis="mass",
                                    P=f.P, F=total / 3600.0)
            f.calculate()
            self._model = f
            self.show_result("phases", str(f.phase_count))
            for cle, port in (("vap", f.Outlet_vapor), ("l1", f.Outlet_liquid1),
                              ("l2", f.Outlet_liquid2)):
                self.show_result(cle, fmt(port.F * 3600.0, "%.3f"))
            for cle, ph in (("w1", "liquid1"), ("w2", "liquid2")):
                w = (f.mass_fractions or {}).get(ph)
                self.show_result(cle, ", ".join("%s %.4f" % (s, w[s]) for s in especes)
                                 if w else "—")
            self.show_result("res", "%.1e / %s" % (f.residual, f.status))
            self.value = [fluid_out(p) for p in (f.Outlet_vapor, f.Outlet_liquid1, f.Outlet_liquid2)]
            self.markDirty(False)
            self.markInvalid(f.status != "converged")
            self.grNode.setToolTip("" if f.status == "converged" else
                                   "Équilibre non atteint : résidu %.2e" % f.residual)
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
