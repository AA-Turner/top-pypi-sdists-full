# -*- coding: utf-8 -*-
"""Base commune des nœuds d'équipements d'EPANET (2026-11-09).

Vannes de consigne (PRV, PSV, FCV), brise-charge (PBV), vanne à courbe de
perte (GPV) et émetteur : un fichier par nœud (`prv.py`, `psv.py`, `fcv.py`,
`pbv.py`, `gpv.py`, `emitter.py`), cette base n'en enregistre aucun.

Ces équipements n'ont de sens que RÉSEAU RÉSOLU : la pression aval d'une PRV
ou le débit d'une buse dépendent de tout le réseau. Le moteur historique, à
passe unique, les REFUSE explicitement (nœud invalide et message) plutôt que
de les traverser sans effet -- invariant n.2 de CLAUDE.md. « Simuler » confie
au solveur nodal toute scène hydraulique qu'il sait traduire. Modèles validés
contre EPANET 2.2 : `test/Hydraulic/test_vannes_prv_psv_fcv_epanet.py`,
`test_equipements_epanet_2026_11.py`.
"""

from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port

NODAL_ONLY = ("{titre} : calculé par le solveur nodal seulement (réseau résolu). "
              "Cette scène n'a pas pu lui être confiée : « Simuler ▾ > Forcer le "
              "solveur nodal » en donne la raison.")



def nodal_only_message(node, titre):
    """Message d'un noeud « solveur nodal seulement » evalue par le moteur
    historique : avec la RAISON du refus du solveur nodal quand `simulate`
    l'a retenue (2026-11-23), sinon le renvoi a « Forcer le solveur nodal »."""
    scene = getattr(node, "scene", None)
    raison = (getattr(scene, "_nodal_refusal_by_node", {}) or {}).get(
        getattr(node, "id", None))
    if not raison:
        return NODAL_ONLY.format(titre=titre)
    return ("%s : calculé par le solveur nodal seulement, qui refuse cette scène.\n"
            "Raison : %s" % (titre, raison))


EMITTER_LAWS = ["Facteur K (L/min/bar^γ)", "Orifice (Cd, A)"]


def parse_floats(text):
    """Liste de nombres d'un champ « a, b, c » (séparateurs , ou ;)."""
    return [float(t) for t in str(text or "").replace(";", ",").split(",") if t.strip()]


class _NodalOnlyNode(CalcNode):
    NODAL_ONLY = True
    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 340

    def check_parameters(self):
        """Lève ValueError sur un paramètre invalide (avant le refus général)."""

    def evalOperation(self, input1, input2):
        make_fluid_port(input1)          # amont absent -> UpstreamUnavailable
        self.check_parameters()
        raise ValueError(nodal_only_message(self, self.op_title))

    def _positive(self, key, label):
        v = self.num(key, 0.0)
        if not v > 0:
            raise ValueError("%s : %s doit être > 0 (reçu %g)" % (self.op_title, label, v))
        return v


class _ControlledValveNode(_NodalOnlyNode):
    RESULTS = [
        ("mode", "Régime"),
        ("qv", "Débit (m³/h)"),
        ("dp", "Perte de charge absorbée (Pa)"),
        ("pin", "P entrée (bar)"),
        ("pout", "P sortie (bar)"),
    ]

    def check_parameters(self):
        self._positive("setpoint", "la consigne")
        self._positive("kvmax", "le Kv grand ouvert")
