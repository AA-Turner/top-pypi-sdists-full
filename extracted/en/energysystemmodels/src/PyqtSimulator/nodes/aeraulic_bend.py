# -*- coding: utf-8 -*-
"""Nœud Coude aéraulique (Idel'chik ou catalogue ASHRAE ch.34).

Modèle : ``ThermodynamicCycles.Aeraulic.EdgedBend``. Trois modèles au choix :

* ``idelchik_6_7`` (défaut depuis le 09/12/2026) — ξ = C1·A·ζloc, Idel'chik
  2008, diagramme 6.7 p. 433, tables imprimées (1,188 à 90°) ;
* ``idelchik`` (ancien défaut, conservé) — ξ = 0,95·sin(θ/2)² + 2,05·sin(θ/2)⁴,
  sans le facteur A (−16,9 % à 90°) ;
* ``ashrae`` — coefficient du catalogue de singularités du ch.34 de l'ASHRAE
  Handbook-Fundamentals 2001 (SI), désigné par son code de construction
  (``CD3-1`` embouti r/D = 1,5, ``CD3-9`` à 5 gorges, ``CR3-1`` rectangulaire).

L'écart entre les deux est de premier ordre : sur un coude à 90°, Idel'chik rend
0,9875 quel que soit le conduit, là où ``CD3-1`` va de 0,30 (75 mm) à 0,11
(200 mm et au-delà). Le nœud affiche le modèle retenu et la citation.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AERAULIC_BEND
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, air_as_fluid_port, is_air_payload)

from ThermodynamicCycles.Aeraulic import EdgedBend as EdgedBendModel
from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.Connect import Fluid_connect

DEFAULT_CODE = "CD3-1"


def bend_codes():
    """Codes de coude du catalogue (CD3-* ronds, CR3-* rectangulaires)."""
    try:
        codes = [c for c in ashrae_fittings.list_codes()
                 if c[:1] == 'C' and c[1:2] in 'DR' and c[2:4] == '3-']
        return sorted(codes, key=lambda c: (c[1], int(c.split('-')[1]))) or [DEFAULT_CODE]
    except Exception:
        return [DEFAULT_CODE]


@register_node(OP_NODE_AERAULIC_BEND)
class CalcNode_AeraulicBend(CalcNode):
    icon = "icons/cta_coude_vif.svg"
    op_code = OP_NODE_AERAULIC_BEND
    op_title = "Coude aéraulique"
    content_label_objname = "calc_node_aeraulic_bend"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 460

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 200.0),
        ("angle", "Angle (deg, modèle Idel'chik)", 90.0),
        ("rsurd", "r/D ou r/W (modèle ASHRAE, 0 = sans objet)", 0.0),
        ("hsurw", "H/W (coude rectangulaire ASHRAE, 0 = sans objet)", 0.0),
    ]
    CHOICES = [
        ("model", "Modèle", ["idelchik_6_7", "idelchik", "ashrae"], "idelchik_6_7"),
        ("code", "Code ASHRAE ch.34", bend_codes(), DEFAULT_CODE),
    ]
    RESULTS = [
        ("u", "Vitesse (m/s)"),
        ("xi", "Coefficient Co (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("src", "Source du coefficient"),
        ("etat", "Lecture de table"),
    ]

    def evalOperation(self, input1, input2):
        air_mode = is_air_payload(input1)
        a = air_as_fluid_port(input1) if air_mode else make_fluid_port(input1)
        m = EdgedBendModel()
        Fluid_connect(m.Inlet, a)

        m.shape = 'circular'
        m.d_hyd = self.num("dmm") / 1000.0
        m.angle_deg = self.num("angle")
        m.model = self.choice("model", "idelchik_6_7")
        if m.model == 'ashrae':
            m.ashrae_code = self.choice("code", DEFAULT_CODE)
            r = self.num("rsurd")
            if r > 0:
                m.r_over_D = r
                m.r_over_W = r
            hw = self.num("hsurw")
            if hw > 0:
                m.aspect_ratio = hw
        m.calculate()
        self._model = m

        self.show_result("u", "%.3f" % (m.u or 0.0))
        xi = m.C_o if getattr(m, 'C_o', None) is not None else None
        self.show_result("xi", "%.4f" % xi if xi is not None else "-")
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.show_result("src", str(getattr(m, 'citation', None) or "Idel'chik (corrélation d'angle)"))
        self.show_result("etat", "valeur BORNÉE en bout de table, non extrapolée"
                         if getattr(m, 'clamped', None) else "dans la table")

        if air_mode:
            w, f_kgs, _p_in, h = input1[0], input1[1], input1[2], input1[3]
            self.value = [w, f_kgs, (m.Outlet.P or 0.0) / 1e5, h]
        else:
            self.value = fluid_out(m.Outlet)
        return self.value
