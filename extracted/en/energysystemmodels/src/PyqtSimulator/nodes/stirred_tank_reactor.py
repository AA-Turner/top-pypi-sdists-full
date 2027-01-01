# -*- coding: utf-8 -*-
"""Nœud Réacteur agité continu (liquide) : équivalent du bloc RCSTR (T et P
imposées, phase « liquide seule », volume de réaction imposé), réactions en
loi de puissance.

Deux entrées de fluide FACULTATIVES (24/12/2026) : les courants reliés remplacent
le champ « Alimentations » (composition, débit, T et P de chaque courant). La sortie
porte la composition, le débit, T et P calculés. Modèle : ``ThermodynamicCycles.StirredTankReactor`` (voir sa
section VALIDATION). Valeurs pré-remplies = RCSTR d'éthylbenzène d'Al-Malah,
*Aspen Plus: Chemical Engineering Applications*, Wiley 2017, ch. 15
p. 410-420 (cinétique de Luyben, éq. 15.7-15.9) : 0,1 kmol/s d'éthylène à
346,3 K + 0,2 kmol/s de benzène à 350,2 K, 60 m3, 400 K, 15 bar. SRK au lieu
du PSRK d'Aspen : écart documenté dans le modèle (Q +1,3 %).

Alimentations : une par constituant pur, « espèce:kmol/s:T(K) », à la
pression du réacteur (comme les courants FE1/FB1 de la Fig. 15.11, après
vannes). Réactions : champs simples (une réaction) ou JSON (plusieurs ; A
en unités SI, r en mol/(m3.s) ; E en J/mol), le JSON l'emporte s'il est
rempli.
"""
import json
import re

from PyqtSimulator.calc_conf import register_node, OP_NODE_STIRRED_TANK_REACTOR
from PyqtSimulator.calc_node_base import lire_nombre
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, port_relie
from NodeEditor.nodeeditor.utils import dumpException

#: éq. 15.7-15.9 d'Al-Malah 2017 (p. 411), A de m3/(kmol.s) en m3/(mol.s)
REACTIONS_AL_MALAH_CH15 = [
    {"nu": {"ethylene": -1, "benzene": -1, "ethylbenzene": 1},
     "orders": {"ethylene": 1, "benzene": 1}, "A": 1528.0, "E": 71160.0},
    {"nu": {"ethylene": -1, "ethylbenzene": -1, "1,3-diethylbenzene": 1},
     "orders": {"ethylene": 1, "ethylbenzene": 1}, "A": 27.78, "E": 83680.0},
    {"nu": {"benzene": -1, "1,3-diethylbenzene": -1, "ethylbenzene": 2},
     "orders": {"1,3-diethylbenzene": 1, "benzene": 1}, "A": 0.0004167, "E": 62760.0},
]


def _decouper(text):
    """Découpe une liste séparée par des virgules SANS couper une virgule entre
    deux chiffres : « benzene, 1,3-diethylbenzene » -> 2 éléments ; « a:1,5 »
    reste un élément (virgule décimale)."""
    return [t.strip() for t in re.split(r"(?<!\d),|,(?!\d)", text) if t.strip()]


def _paires(text, champ, vide_permis=False):
    """« a:1, b:-2 » -> {'a': 1.0, 'b': -2.0}."""
    out = {}
    for part in _decouper(text):
        if ":" not in part:
            raise ValueError("%s « %s » : écrire espèce:valeur, séparées par des virgules."
                             % (champ, part.strip()))
        sp, x = part.rsplit(":", 1)
        v = lire_nombre(x, None, "%s de %s" % (champ, sp.strip()))
        if v is None:
            raise ValueError("%s de %s manquant." % (champ, sp.strip()))
        out[sp.strip()] = v
    if not out and not vide_permis:
        raise ValueError("%s vide." % champ)
    return out


def _alimentations(text):
    """« ethylene:0.1:346.3, benzene:0.2:350.2 » -> [(espèce, kmol/s, K), ...]."""
    out = []
    for part in _decouper(text):
        morceaux = part.rsplit(":", 2)
        if len(morceaux) != 3:
            raise ValueError("Alimentation « %s » : écrire espèce:kmol/s:T(K), séparées par "
                             "des virgules." % part.strip())
        sp = morceaux[0].strip()
        f = lire_nombre(morceaux[1], None, "débit de %s" % sp)
        t = lire_nombre(morceaux[2], None, "T de %s" % sp)
        if f is None or t is None:
            raise ValueError("Alimentation de %s : débit ou T manquant." % sp)
        out.append((sp, f, t))
    if not out:
        raise ValueError("Aucune alimentation.")
    return out


@register_node(OP_NODE_STIRRED_TANK_REACTOR)
class CalcNode_StirredTankReactor(CalcNode):
    icon = "icons/iso_reacteur_agite.svg"
    op_code = OP_NODE_STIRRED_TANK_REACTOR
    op_title = "Réacteur agité continu (liquide)"
    content_label_objname = "calc_node_stirred_tank_reactor"

    SOCKET_POS_INPUTS = [('center', 50, -37, -11), ('center', 50, -37, 11)]
    SOCKET_POS_OUTPUTS = [('center', 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    #: sans liaison, le nœud calcule avec ses champs (comportement d'origine)
    OPTIONAL_INPUT_INDICES = (0, 1)
    HEIGHT = 640
    WIDTH = 300
    CHOICES = [("eos", "Équation d'état (kij = 0)", ["SRK", "PR"], "SRK")]
    FIELDS = [
        ("species", "Constituants (noms chemicals)",
         "benzene, 1,3-diethylbenzene, ethylene, ethylbenzene"),
        ("feeds", "Alimentations espèce:kmol/s:T(K), …", "ethylene:0.1:346.3, benzene:0.2:350.2"),
        ("v", "Volume de liquide (m3)", 60.0),
        ("t", "Température (K)", 400.0),
        ("p", "Pression (bar)", 15.0),
        ("nu", "Stœchiométrie espèce:coef (1 réaction)", "ethylene:-1, benzene:-1, ethylbenzene:1"),
        ("orders", "Ordres espèce:ordre", "ethylene:1, benzene:1"),
        ("a", "A (r en mol/m3.s, C en mol/m3)", 1528.0),
        ("e", "E (J/mol)", 71160.0),
        ("hf", "Hf imposées espèce:J/mol (vide = chemicals)", ""),
        ("json", "Réactions (JSON, remplace stœchiométrie/ordres/A/E ; vide = champs simples)",
         json.dumps(REACTIONS_AL_MALAH_CH15)),
    ]
    RESULTS = [
        ("x", "Conversion du 1er réactif (-)"),
        ("fout", "Débits de sortie (kmol/s)"),
        ("qv", "Débit volumique de sortie (m3/s)"),
        ("tau", "Temps de séjour (s)"),
        ("q", "Puissance reçue (kW)"),
        ("bal", "Résidu / écart bilan atomique"),
    ]
    SIGNAL_LABELS = {"conversion": "Conversion (-)", "Q_W": "Puissance reçue (W)",
                     "Qv_out": "Débit volumique de sortie (m3/s)"}

    def evalImplementation(self):
        self._model = None
        try:
            from chemicals import CAS_from_any, MW
            from ThermodynamicCycles.StirredTankReactor.StirredTankReactor import Object
            from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
            from ThermodynamicCycles.FluidPort.debits_especes import debits_molaires, porter_debits_molaires
            r = Object()
            r.species = _decouper(self.get_param_text("species", ""))
            texte_json = self.get_param_text("json", "").strip()
            if texte_json:
                try:
                    r.reactions = json.loads(texte_json)
                except ValueError as e:
                    raise ValueError("Réactions (JSON) illisibles : %s" % e)
            else:
                r.reactions = [{"nu": _paires(self.get_param_text("nu", ""), "Stœchiométrie"),
                                "orders": _paires(self.get_param_text("orders", ""), "Ordre"),
                                "A": self.num("a"), "E": self.num("e")}]
            r.volume, r.T, r.P = self.num("v"), self.num("t"), 1e5 * self.num("p")
            r.eos = self.choice("eos", "SRK")
            r.Hf_override = _paires(self.get_param_text("hf", ""), "Hf", vide_permis=True) or None
            ports = [p for p in (port_relie(self, 0), port_relie(self, 1)) if p is not None]
            for p in ports:
                debits = debits_molaires(p, r.species)      # noms du courant rangés sur ceux du réacteur
                if p.T is None:
                    raise ValueError("Alimentation reliée sans température : la porter depuis la source.")
                T, P = p.T, p.P
                porter_debits_molaires(p, debits, P=P, T=T)
            for sp, kmols, T in ([] if ports else _alimentations(self.get_param_text("feeds", ""))):
                p = FluidPort()
                cas = CAS_from_any(sp)
                p.set_composition({sp: 1.0}, basis="mole", P=r.P, F=kmols * MW(cas))
                p.T = T
                ports.append(p)
            r.Inlets = ports
            r.calculate()
            self._model = r
            self.show_result("x", fmt(r.conversion, "%.4f"))
            self.show_result("fout", ", ".join("%s %.5f" % (s, f / 1e3)
                                               for s, f in zip(r.species, r.F_out_mol)))
            self.show_result("qv", fmt(r.Qv_out, "%.5f"))
            self.show_result("tau", fmt(r.residence_time, "%.1f"))
            self.show_result("q", fmt(r.Q_W, "%.2f", 1e-3))
            self.show_result("bal", "%.1e / %.1e" % (r.residual, r.atom_balance_error))
            self.value = fluid_out(r.Outlet)
            self.markDirty(False)
            self.markInvalid(r.status != "converged")
            self.grNode.setToolTip("" if r.status == "converged"
                                   else "Bilans non fermés (résidu %.1e)" % r.residual)
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
