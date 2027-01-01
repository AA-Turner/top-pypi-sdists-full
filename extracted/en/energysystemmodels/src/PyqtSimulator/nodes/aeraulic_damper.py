# -*- coding: utf-8 -*-
"""Nœud Registre aéraulique à lames (catalogue ASHRAE ch.34).

Modèle : ``ThermodynamicCycles.Aeraulic.BladeDamper``. Le coefficient dépend de
l'ANGLE DE FERMETURE (0 = grand ouvert) et de la géométrie de la lame :

* ``CD9-1`` papillon rond, axes D/Do × θ (p.34.32) ;
* ``CR9-1`` papillon rectangulaire, axes H/W × θ ;
* ``CR9-3`` lames parallèles et ``CR9-4`` lames opposées, axes L/R × θ ;
* ``CD9-3`` / ``CR9-6`` clapets coupe-feu à coefficient fixe.

Un registre FERMÉ n'a pas de coefficient : le chapitre imprime 99999 comme
sentinelle, le modèle lève alors et expose ``is_closed``. Le nœud affiche
« FERMÉ (pas de coefficient) » plutôt qu'un nombre d'apparence normale.
La plage utile couvre quatre ordres de grandeur : c'est l'organe le plus non
linéaire d'un réseau.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AERAULIC_DAMPER
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, air_as_fluid_port, is_air_payload)

from ThermodynamicCycles.Aeraulic import BladeDamper as BladeDamperModel
from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.Connect import Fluid_connect

DEFAULT_CODE = "CD9-1"


def damper_codes():
    """Codes de registre du catalogue (CD9-* ronds, CR9-* rectangulaires)."""
    try:
        codes = [c for c in ashrae_fittings.list_codes()
                 if c[:1] == 'C' and c[1:2] in 'DR' and c[2:4] == '9-']
        return sorted(codes, key=lambda c: (c[1], int(c.split('-')[1]))) or [DEFAULT_CODE]
    except Exception:
        return [DEFAULT_CODE]


@register_node(OP_NODE_AERAULIC_DAMPER)
class CalcNode_AeraulicDamper(CalcNode):
    icon = "icons/cta_registre_lames.svg"
    op_code = OP_NODE_AERAULIC_DAMPER
    op_title = "Registre à lames"
    content_label_objname = "calc_node_aeraulic_damper"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 430

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 200.0),
        ("theta", "Angle de fermeture (deg, 0 = grand ouvert)", 0.0),
        ("dratio", "D/Do (CD9-1) ou H/W (CR9-1) ou L/R (CR9-3/4)", 0.5),
    ]
    CHOICES = [
        ("code", "Code ASHRAE ch.34", damper_codes(), DEFAULT_CODE),
    ]
    RESULTS = [
        ("u", "Vitesse (m/s)"),
        ("xi", "Coefficient Co (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("etat", "État"),
    ]

    def evalOperation(self, input1, input2):
        air_mode = is_air_payload(input1)
        a = air_as_fluid_port(input1) if air_mode else make_fluid_port(input1)
        m = BladeDamperModel()
        Fluid_connect(m.Inlet, a)

        code = self.choice("code", DEFAULT_CODE)
        m.shape = 'circular' if code[1:2] == 'D' else 'rectangular'
        ratio = self.num("dratio")
        if m.shape == 'rectangular':
            # section carrée équivalente au diamètre hydraulique saisi
            m.a = m.b = self.num("dmm") / 1000.0
        else:
            m.d_hyd = self.num("dmm") / 1000.0
        m.ashrae_code = code
        m.theta_deg = self.num("theta")
        m.d_ratio = ratio
        m.aspect_ratio = ratio
        m.l_over_r = ratio

        try:
            m.calculate()
        except Exception as exc:
            # Registre fermé : la sentinelle 99999 n'est PAS un coefficient.
            self.show_result("u", "-")
            self.show_result("xi", "-")
            self.show_result("dp", "-")
            self.show_result("pout", "-")
            self.show_result("etat", "FERMÉ / hors table : %s" % str(exc)[:60])
            self.value = input1
            return self.value

        self._model = m
        self.show_result("u", "%.3f" % (m.u or 0.0))
        self.show_result("xi", "%.4f" % (m.C_o if m.C_o is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        etat = "ouvert" if self.num("theta") == 0 else "partiellement fermé"
        if getattr(m, 'clamped', None):
            etat += " — valeur BORNÉE en bout de table, non extrapolée"
        self.show_result("etat", etat)

        if air_mode:
            w, f_kgs, _p_in, h = input1[0], input1[1], input1[2], input1[3]
            self.value = [w, f_kgs, (m.Outlet.P or 0.0) / 1e5, h]
        else:
            self.value = fluid_out(m.Outlet)
        return self.value
