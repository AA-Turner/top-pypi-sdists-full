# -*- coding: utf-8 -*-
"""Nœud Réacteur piston (gaz) : équivalent du bloc RPlug pour UNE réaction en
loi de puissance (k = exp(ln A - (E/R)/T)), gaz parfait, pression constante,
adiabatique ou refroidi à température imposée.

Entrée de fluide FACULTATIVE (24/12/2026) : le courant relié remplace la composition,
le débit, T et P d'entrée saisis. La sortie porte l'état calculé. Modèle : ``ThermodynamicCycles.PlugFlowReactor`` (plusieurs
réactions possibles par l'API ; le nœud n'en expose qu'une). Valeurs
pré-remplies = craquage de l'acétone d'Al-Malah 2017 ch. 6 (Fogler ex. 8.5),
écart de données au cétène documenté dans le modèle.
"""
import math

from PyqtSimulator.calc_conf import register_node, OP_NODE_PLUG_FLOW_REACTOR
from PyqtSimulator.calc_node_base import lire_nombre
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, port_relie
from NodeEditor.nodeeditor.utils import dumpException

ADIABATIQUE = "Adiabatique"
REFROIDI = "Fluide à T imposée"
PROFIL = "Profil de T imposé"


def _paires(text, champ, vide_permis=False):
    """« a:1, b:-2 » -> {'a': 1.0, 'b': -2.0}."""
    out = {}
    for part in text.split(","):
        if not part.strip():
            continue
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


@register_node(OP_NODE_PLUG_FLOW_REACTOR)
class CalcNode_PlugFlowReactor(CalcNode):
    icon = "icons/iso_reacteur_piston.svg"
    op_code = OP_NODE_PLUG_FLOW_REACTOR
    op_title = "Réacteur piston (gaz)"
    content_label_objname = "calc_node_plug_flow_reactor"

    SOCKET_POS_INPUTS = [('center', 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [('center', 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    #: sans liaison, le nœud calcule avec ses champs (comportement d'origine)
    OPTIONAL_INPUT_INDICES = (0,)
    HEIGHT = 760
    WIDTH = 300
    CHOICES = [("mode", "Thermique", [ADIABATIQUE, REFROIDI, PROFIL], ADIABATIQUE)]
    FIELDS = [
        ("species", "Constituants (noms chemicals)", "acetone, ketene, methane"),
        ("nu", "Stœchiométrie espèce:coef", "acetone:-1, ketene:1, methane:1"),
        ("orders", "Ordres espèce:ordre", "acetone:1"),
        ("lna", "ln A (A en mol, m3, s)", 34.34),
        ("e_r", "E/R (K)", 34222.0),
        ("feed", "Alimentation, fractions molaires", "acetone:1"),
        ("q", "Débit (kg/h)", 7850.0),
        ("t", "Température d'entrée (K)", 1035.0),
        ("p", "Pression (bar)", 1.621),
        ("l", "Longueur d'un tube (m)", 3.0),
        ("d", "Diamètre intérieur (m)", 1.0),
        ("n", "Nombre de tubes", 1),
        ("tc", "T du fluide, mode refroidi (K)", 1150.0),
        ("u", "U, mode refroidi (W/m².K)", 110.0),
        ("hf", "Hf imposées espèce:J/mol (vide = chemicals)", ""),
        ("profil", "Profil, mode profil : fraction:°C, …", "0:150, 0.9:280, 1:267"),
        ("eps", "Porosité du lit (cinétique lhhw)", 0.5),
        ("rhop", "Masse volumique des grains (kg/m3)", 2000.0),
        ("json", "Réactions (JSON, remplace stœchiométrie/ordres/A/E ; vide = champs simples)", ""),
    ]
    RESULTS = [
        ("x", "Conversion du 1er réactif (-)"),
        ("tout", "T de sortie (°C)"),
        ("fout", "Débits de sortie (kmol/h)"),
        ("q", "Puissance reçue (kW)"),
        ("bal", "Écart bilans atomes / enthalpie"),
    ]
    SIGNAL_LABELS = {"conversion": "Conversion (-)", "T_out": "T de sortie (K)"}

    def evalImplementation(self):
        self._model = None
        try:
            from ThermodynamicCycles.PlugFlowReactor.PlugFlowReactor import Object, R
            r = Object()
            r.species = [s.strip() for s in self.get_param_text("species", "").split(",")
                         if s.strip()]
            texte_json = self.get_param_text("json", "").strip()
            if texte_json:
                import json
                try:
                    r.reactions = json.loads(texte_json)
                except ValueError as e:
                    raise ValueError("Réactions (JSON) illisibles : %s" % e)
                for rx in r.reactions:
                    for cle in ("driving", "adsorption"):
                        if cle in rx:
                            rx[cle] = [tuple(t) for t in rx[cle]]
                r.bed_voidage, r.particle_density = self.num("eps"), self.num("rhop")
            else:
                r.reactions = [{"nu": _paires(self.get_param_text("nu", ""), "Stœchiométrie"),
                                "orders": _paires(self.get_param_text("orders", ""), "Ordre"),
                                "A": math.exp(self.num("lna")), "E": self.num("e_r") * R}]
            r.length, r.diameter, r.n_tubes = self.num("l"), self.num("d"), int(self.num("n"))
            mode = self.choice("mode", ADIABATIQUE)
            if mode == REFROIDI:
                r.mode, r.T_coolant, r.U = "coolant", self.num("tc"), self.num("u")
            elif mode == PROFIL:
                pts = _paires(self.get_param_text("profil", ""), "Profil")
                r.mode = "profile"
                r.T_profile = [(float(k), v + 273.15) for k, v in pts.items()]
            r.Hf_override = _paires(self.get_param_text("hf", ""), "Hf", vide_permis=True) or None
            entrant = port_relie(self, 0)
            if entrant is not None:
                from ThermodynamicCycles.FluidPort.debits_especes import debits_molaires, porter_debits_molaires
                if entrant.T is None:
                    raise ValueError("Courant d'entrée sans température : la porter depuis la source.")
                porter_debits_molaires(r.Inlet, debits_molaires(entrant, r.species), P=entrant.P, T=entrant.T)
            else:
                feed = _paires(self.get_param_text("feed", ""), "Alimentation")
                r.Inlet.set_composition(feed, basis="mole", P=1e5 * self.num("p"),
                                        F=self.num("q") / 3600.0)
                r.Inlet.T = self.num("t")
            r.calculate()
            self._model = r
            self.show_result("x", fmt(r.conversion, "%.4f"))
            self.show_result("tout", fmt(r.T_out - 273.15, "%.2f"))
            self.show_result("fout", ", ".join("%s %.3f" % (s, f * 3.6)
                                               for s, f in zip(r.species, r.F_out_mol)))
            self.show_result("q", fmt(r.Q_W, "%.2f", 1e-3))
            self.show_result("bal", "%.1e / %s" % (
                r.atom_balance_error, "Q déduit" if r.enthalpy_balance_error is None
                else "%.1e" % r.enthalpy_balance_error))
            self.value = fluid_out(r.Outlet)
            self.markDirty(False)
            self.markInvalid(r.status != "converged")
            self.grNode.setToolTip("" if r.status == "converged" else "Bilans non fermés")
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
