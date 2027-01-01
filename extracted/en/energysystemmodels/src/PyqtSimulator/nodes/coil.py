# -*- coding: utf-8 -*-
"""Nœud Serpentin (tube lisse enroulé, R0/D0 ≥ 3).

Le nœud « Coude courbe » s'arrête à R0/D0 = 3 : au-delà, Idel'chik ne publie
plus de coefficient de singularité du tout, mais un coefficient de FROTTEMENT
de tube courbe (Diagramme 6.2, p.426-428). Ce nœud est donc l'autre moitié du
coude, pas une variante : `zeta = lambda_el · L_développée / Dh`.

Le champ « spires » compte les tours (1 spire = 360°) ; laisser 0 pour saisir
un angle quelconque en degrés.

La source publie DEUX lectures de lambda_el sur la même page — trois formules
et une table — qui ne s'accordent pas (jusqu'à 12 % d'écart). Le champ
« source lambda » choisit, et le résultat AFFICHE celle qui a réellement servi.

Le champ « b0/a0 » ne sert qu'en section rectangulaire — il entre dans les
coefficients A_lam et A_turb de Dementiyev et Aronov. Le laisser à 0 en section
rectangulaire fait REFUSER le calcul : la source ne publie aucun rapport par
défaut.
"""

import math

from PyqtSimulator.calc_conf import register_node, OP_NODE_COIL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import Coil
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_COIL)
class CalcNode_Coil(CalcNode):
    icon = "icons/iso_serpentin_helicoidal.svg"
    op_code = OP_NODE_COIL
    op_title = "Serpentin"
    content_label_objname = "calc_node_coil"

    SOCKET_POS_INPUTS = [("center", 50, -2, -15)]
    SOCKET_POS_OUTPUTS = [("center", 50, 15, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 420

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 20.0),
        ("rmm", "Rayon d'enroulement R0 (mm)", 100.0),
        ("turns", "Spires (0 = angle libre)", 1.0),
        ("angle", "Angle total si 0 spire (deg)", 360.0),
        ("rough", "Rugosité (mm)", 0.0015),
        ("ba", "Rapport b0/a0 (section rectangulaire)", 0.0),
    ]
    CHOICES = [
        ("lambda_source", "Source lambda_el", ["auto", "formula", "table", "historique"],
         "auto"),
        ("section", "Section", ["circular", "square", "rectangular"],
         "circular"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("x", "Re.sqrt(D0/2R0) (-)"),
        ("lam", "lambda_el (-)"),
        ("src", "Lue dans"),
        ("ldev", "Longueur développée (m)"),
        ("ksi", "Ksi total (-)"),
        ("note", "Domaine"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = Coil.Object()
        Fluid_connect(m.Inlet, a)

        m.d_hyd = self.num("dmm") / 1000.0
        m.R_0 = self.num("rmm") / 1000.0
        spires = self.num("turns", 0.0)
        if spires > 0:
            m.turns = spires
        else:
            m.delta = math.radians(self.num("angle", 360.0))
        m.K = self.num("rough") * 1e-3
        m.lambda_source = self.choice("lambda_source", "auto")
        m.section = self.choice("section", "circular")
        # b0/a0 n'a de sens qu'en section rectangulaire ; laisse a None sinon,
        # pour que le modele REFUSE plutot que de prendre un rapport par
        # defaut qui n'existe pas dans la source.
        rapport = self.num("ba", 0.0)
        m.aspect_ratio = rapport if rapport > 0 else None
        m.calculate()
        self._model = m

        self.show_result("v", "%.4f" % (m.V or 0.0))
        self.show_result("re", "%.0f" % (m.Re or 0.0))
        self.show_result("x", "%.0f" % (m.X or 0.0))
        self.show_result("lam", "%.5f" % (m.lambda_el or 0.0))
        self.show_result("src", "%s (%s)" % (m.lambda_source_used or "-",
                                             m.lambda_domain or "-"))
        self.show_result("ldev", "%.3f" % (m.L_dev or 0.0))
        self.show_result("ksi", "%.4f" % (m.ksi_total or 0.0))
        self.show_result("note", m.domain_note or "ok")
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
