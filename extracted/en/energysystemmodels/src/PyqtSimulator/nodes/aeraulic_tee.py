# -*- coding: utf-8 -*-
"""Nœud Té aéraulique : UNE voie (dérivation ou passage direct).

Modèle : ``ThermodynamicCycles.Aeraulic.TeeJunction``. ASHRAE ne modélise pas
une jonction comme un objet à trois ports : elle l'inscrit UNE FOIS PAR SECTION,
chacune avec son coefficient et sa propre pression dynamique (2021 SI, ch.21,
p.21.9, éq. 32 et 33). Ce nœud suit la méthode : il porte la voie choisie
(``branch`` ou ``straight``) et n'applique que le coefficient correspondant.
Poser les deux voies revient à poser deux nœuds, comme dans l'Example 8 où le
même SR5-13 apparaît en section 7 (Cs) et en section 8 (Cb).

Deux modèles, le défaut du modèle est conservé (``constant`` : ξ = 1,8 en
dérivation, 0,6 en direct — provenance non établie, le module ne l'attribue à
personne). En ``ashrae``, Cb et Cs viennent des tables du ch.34 interpolées
selon Qb/Qc, Ab/Ac et As/Ac.

⚠️ Les coefficients PEUVENT être négatifs sur une jonction convergente : le jet
lent gagne de l'énergie par mélange. Ce n'est pas une anomalie, et la pression
de sortie peut dépasser celle d'entrée.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AERAULIC_TEE
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, air_as_fluid_port, is_air_payload)

from ThermodynamicCycles.Aeraulic import TeeJunction as TeeJunctionModel
from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.Connect import Fluid_connect

DEFAULT_CODE = "SD5-9"


def tee_codes():
    """Codes de jonction du catalogue (S* divergentes, E* convergentes)."""
    try:
        codes = [c for c in ashrae_fittings.list_codes()
                 if c[:1] in 'SE' and c[1:2] in 'DR' and c[2:4] == '5-']
        return sorted(codes, key=lambda c: (c[0], c[1], int(c.split('-')[1]))) or [DEFAULT_CODE]
    except Exception:
        return [DEFAULT_CODE]


@register_node(OP_NODE_AERAULIC_TEE)
class CalcNode_AeraulicTee(CalcNode):
    icon = "icons/cta_te_aeraulique.svg"
    op_code = OP_NODE_AERAULIC_TEE
    op_title = "Té aéraulique (une voie)"
    content_label_objname = "calc_node_aeraulic_tee"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 490

    FIELDS = [
        ("dmm", "Diamètre hydraulique de la voie (mm)", 200.0),
        ("qb", "Qb/Qc (modèle ASHRAE)", 0.3),
        ("ab", "Ab/Ac (modèle ASHRAE)", 0.25),
        ("asc", "As/Ac (tables à 3 entrées, 0 = sans objet)", 0.0),
    ]
    CHOICES = [
        ("model", "Modèle", ["constant", "ashrae"], "constant"),
        ("mode", "Voie portée par ce nœud", ["branch", "straight"], "branch"),
        ("code", "Code ASHRAE ch.34", tee_codes(), DEFAULT_CODE),
    ]
    RESULTS = [
        ("u", "Vitesse de la voie (m/s)"),
        ("cb", "Cb dérivation (-)"),
        ("cs", "Cs passage direct (-)"),
        ("dp", "Perte de charge de la voie (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("src", "Source du coefficient"),
        ("etat", "Lecture de table"),
    ]

    def evalOperation(self, input1, input2):
        air_mode = is_air_payload(input1)
        a = air_as_fluid_port(input1) if air_mode else make_fluid_port(input1)
        m = TeeJunctionModel()
        Fluid_connect(m.Inlet, a)

        code = self.choice("code", DEFAULT_CODE)
        m.shape = 'circular' if code[1:2] == 'D' else 'rectangular'
        if m.shape == 'rectangular':
            m.a = m.b = self.num("dmm") / 1000.0
        else:
            m.d_hyd = self.num("dmm") / 1000.0
        m.mode = self.choice("mode", "branch")
        m.model = self.choice("model", "constant")
        if m.model == 'ashrae':
            m.ashrae_code = code
            m.q_ratio_branch = self.num("qb")
            m.area_ratio_branch = self.num("ab")
            a_s = self.num("asc")
            if a_s > 0:
                m.area_ratio_straight = a_s
        m.calculate()
        self._model = m

        self.show_result("u", "%.3f" % (m.u or 0.0))
        self.show_result("cb", "%.4f" % m.C_branch if m.C_branch is not None else "%.2f" % m.xi_branch)
        self.show_result("cs", "%.4f" % m.C_straight if m.C_straight is not None else "%.2f" % m.xi_straight)
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.show_result("src", str(getattr(m, 'citation', None)
                                    or "constantes 1,8 / 0,6 — provenance non établie"))
        self.show_result("etat", "valeur BORNÉE en bout de table, non extrapolée"
                         if getattr(m, 'clamped', None) else "dans la table")

        if air_mode:
            w, f_kgs, _p_in, h = input1[0], input1[1], input1[2], input1[3]
            self.value = [w, f_kgs, (m.Outlet.P or 0.0) / 1e5, h]
        else:
            self.value = fluid_out(m.Outlet)
        return self.value
