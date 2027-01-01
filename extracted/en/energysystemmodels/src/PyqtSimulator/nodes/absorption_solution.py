# -*- coding: utf-8 -*-
"""Pompe, détendeur et bouclage de SOLUTION d'une machine à absorption.

Pourquoi des nœuds à part (10/11/2026) : l'exemple « Absorption à simple effet »
reliait la solution LiBr-H2O à la pompe hydraulique et au détendeur CoolProp,
qui la traitaient comme de l'EAU PURE. Ils rendaient un courant à 4 champs, sans
fraction massique : l'échangeur de solution aval supposait alors w = 0,4
sans le dire. Ces nœuds conservent la composition (liste étendue de
`absorption_helpers`).

Hypothèses déclarées :
  * pompe : liquide incompressible, travail w = v·ΔP/η (intégrale de v dP à
    v constant). Le volume massique de la SOLUTION n'est pas fourni par les
    couples de travail. Le calcul prend celui de l'EAU pure (CoolProp) à la même
    température : la solution LiBr est plus dense que l'eau, donc ce travail est
    un MAJORANT. Ordre de grandeur sur l'exemple : 0,4 W pour 22 kW au générateur.
  * détendeur : isenthalpique. h_sol ne dépend que de (T, w), donc T est
    conservée. La VAPORISATION PARTIELLE (flash) d'une solution arrivant
    au-dessus de sa température d'équilibre à la pression aval n'est PAS
    modélisée. Le nœud MESURE et affiche cet écart au lieu de le taire.
"""
from CoolProp.CoolProp import PropsSI

from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_SOLUTION_PUMP, OP_NODE_SOLUTION_VALVE,
    OP_NODE_SOLUTION_RECYCLE)
from PyqtSimulator.nodes.esm_node_helpers import CalcNode
from PyqtSimulator.nodes.recycle_tear import CalcNode_Recycle
from PyqtSimulator.nodes.absorption_helpers import (
    make_solution_port, solution_stream, pair_of, PAIR_CHOICES)


def _T_from_h(pair, h_target, T_K, w):
    """Température (K) telle que pair.h_sol(T, w) = h_target (Newton sur cp_sol)."""
    for _ in range(20):
        dh = h_target - pair.h_sol(T_K - 273.15, w)
        if abs(dh) < 1e-9:
            break
        T_K += dh / pair.cp_sol(T_K - 273.15, w)
    return T_K


def equilibrium_temperature_degC(pair_name, P_kPa, w):
    """Température d'équilibre de la solution à P (°C), ou None si le couple ne
    la fournit pas (seul LiBr-H2O l'expose : équations ASHRAE de LiBrH2O)."""
    if pair_name != "LiBr-H2O":
        return None
    from ThermodynamicCycles.AbsorptionChiller import LiBrH2O
    return LiBrH2O.solution_temp(P_kPa, (1.0 - w) * 100.0)


@register_node(OP_NODE_SOLUTION_PUMP)
class CalcNode_SolutionPump(CalcNode):
    LAYOUT_ROLE = "monte"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_pompe_solution.svg"
    op_code = OP_NODE_SOLUTION_PUMP
    op_title = "Pompe de solution"
    content_label_objname = "calc_node_solution_pump"

    INPUTS = [2]
    OUTPUTS = [2]
    HEIGHT = 260
    WIDTH = 250
    FIELDS = [
        ("pdis", "Pression de refoulement (kPa)", 5.63),
        ("eta", "Rendement (-) -- 1 = pompe réversible", 1.0),
    ]
    RESULTS = [
        ("w", "Puissance (kW, majorant)"),
        ("dt", "Échauffement (K)"),
    ]

    def evalOperation(self, input1, input2):
        pair, name = pair_of(input1)
        a = make_solution_port(input1)
        P_in, P_out = a.P_solution_kPa, self.num("pdis")
        eta = self.num("eta")
        if not 0.0 < eta <= 1.0:
            raise ValueError("Pompe de solution : rendement %r hors de ]0, 1]." % eta)
        if P_out < P_in:
            raise ValueError("Pompe de solution : refoulement %.3f kPa inférieur à "
                             "l'aspiration %.3f kPa." % (P_out, P_in))
        v_eau = 1.0 / PropsSI("D", "T", a.T, "Q", 0, "water")     # m3/kg
        w_kJkg = v_eau * (P_out - P_in) / eta                        # kPa·m3/kg = kJ/kg
        h_out = a.h_solution_kJ + w_kJkg
        T_out = _T_from_h(pair, h_out, a.T, a.w_refrig)
        self.show_result("w", "%.5f" % (a.F * w_kJkg))
        self.show_result("dt", "%.4f" % (T_out - a.T))
        self.value = solution_stream(name, a.F, P_out, a.w_refrig, T_out, pair)
        return self.value


@register_node(OP_NODE_SOLUTION_VALVE)
class CalcNode_SolutionValve(CalcNode):
    LAYOUT_ROLE = "descend_droite"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_detendeur_solution.svg"
    op_code = OP_NODE_SOLUTION_VALVE
    op_title = "Détendeur de solution"
    content_label_objname = "calc_node_solution_valve"

    INPUTS = [2]
    OUTPUTS = [2]
    HEIGHT = 260
    WIDTH = 250
    FIELDS = [
        ("lp", "Pression aval (kPa)", 0.87),
    ]
    RESULTS = [
        ("t", "T° sortie (°C)"),
        ("flash", "Écart à l'équilibre aval (K)"),
    ]

    def evalOperation(self, input1, input2):
        pair, name = pair_of(input1)
        a = make_solution_port(input1)
        P_out = self.num("lp")
        if P_out > a.P_solution_kPa:
            raise ValueError("Détendeur de solution : pression aval %.3f kPa "
                             "supérieure à l'amont %.3f kPa." % (P_out, a.P_solution_kPa))
        T_eq = equilibrium_temperature_degC(name, P_out, a.w_refrig)
        self.show_result("t", "%.2f" % (a.T - 273.15))
        if T_eq is None:
            self.show_result("flash", "non évalué (couple %s)" % name)
        else:
            ecart = (a.T - 273.15) - T_eq
            self.show_result("flash", "%.2f%s" % (
                ecart, " -- flash NON modélisé" if ecart > 0 else ""))
        self.value = solution_stream(name, a.F, P_out, a.w_refrig, a.T, pair)
        return self.value


@register_node(OP_NODE_SOLUTION_RECYCLE)
class CalcNode_SolutionRecycle(CalcNode_Recycle):
    """Bouclage d'une boucle de SOLUTION : même mécanique que « Bouclage »
    (`CalculatorSubWindow._solveRecycles`), sur un courant étendu. Les champs
    F, P, h, w et T sont itérés et entrent dans le résidu.

    Comme pour tout circuit fermé, le DÉBIT n'est fixé par aucun composant :
    c'est le champ « débit » qui le fixe. La fraction massique et la
    température ne sont que des estimations de départ. Dans une machine à
    absorption, l'absorbeur (sortie saturée) les impose dès le premier tour.
    """
    op_code = OP_NODE_SOLUTION_RECYCLE
    op_title = "Bouclage solution"
    content_label_objname = "calc_node_solution_recycle"

    # Redeclares : `_is_declarative_node_class` les lit dans le __dict__ de la classe.
    SOCKET_POS_INPUTS = CalcNode_Recycle.SOCKET_POS_INPUTS
    SOCKET_POS_OUTPUTS = CalcNode_Recycle.SOCKET_POS_OUTPUTS
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 460

    CHOICES = [
        ("pair", "Couple", PAIR_CHOICES, "LiBr-H2O"),
    ]
    FIELDS = [
        ("f", "débit (kg/s) -- fixe le débit de la boucle", 0.1),
        ("w", "fraction de réfrigérant estimée (-)", 0.4),
        ("t", "température estimée (°C)", 35.0),
        ("p", "pression estimée (kPa)", 0.87),
        ("tol", "tolérance relative (-)", 1e-6),
        ("maxit", "itérations max (-)", 200),
    ]

    #: champs itérés (indices de la liste étendue) : F, P, h, w, T
    TEAR_INDICES = (1, 2, 3, 4, 5)

    def _field_state(self):
        name = self.choice("pair", "LiBr-H2O")
        return solution_stream(name, self.num("f"), self.num("p"), self.num("w"),
                               self.num("t") + 273.15)
