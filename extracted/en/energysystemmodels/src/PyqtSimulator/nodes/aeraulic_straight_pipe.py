# -*- coding: utf-8 -*-
"""Nœud Conduit aéraulique droit."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AERAULIC_STRAIGHT_PIPE
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, air_as_fluid_port, is_air_payload)

from AHU.air_humide import air_humide
from ThermodynamicCycles.Aeraulic import StraightPipe
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_AERAULIC_STRAIGHT_PIPE)
class CalcNode_AeraulicStraightPipe(CalcNode):
    icon = "icons/cta_conduit_air.svg"
    op_code = OP_NODE_AERAULIC_STRAIGHT_PIPE
    op_title = "Conduit aeraulique"
    content_label_objname = "calc_node_aeraulic_straight_pipe"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 390

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 200.0),
        ("length", "Longueur (m)", 10.0),
        ("eps", "Rugosité absolue (mm)", 0.2),
    ]
    # 06/12/2026 : loi de frottement de la classe (`friction_model`). Haaland
    # reste le défaut (scènes enregistrées inchangées) ; Colebrook est celle
    # d'ASHRAE Fundamentals 2021 ch. 21 et de l'exemple résolu du cours MFA.
    CHOICES = [
        ("friction", "Loi de frottement", ["haaland", "colebrook"], "haaland"),
    ]
    RESULTS = [
        ("u", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("lam", "Lambda (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("t", "Température (°C)"),
        ("rh", "Humidité relative (%)"),
    ]

    def evalOperation(self, input1, input2):
        # Le conduit est aussi bien alimente par la chaine CTA (port d'air
        # humide [w, F, P, h]) que par un reseau fluide (FluidPort) : le port de
        # sortie doit rester du meme type que celui d'entree, sinon le noeud
        # aval lit l'humidite absolue comme un nom de fluide.
        air_mode = is_air_payload(input1)
        a = air_as_fluid_port(input1) if air_mode else make_fluid_port(input1)
        # `Aeraulic/__init__` re-exporte les CLASSES (`from .StraightPipe import
        # Object as StraightPipe`) la ou `Hydraulic/__init__` re-exporte les
        # MODULES : ici `StraightPipe` EST deja la classe. `StraightPipe.Object()`
        # levait `type object 'Object' has no attribute 'Object'` -- le noeud de
        # gaine droite etait inutilisable dans l'application.
        m = StraightPipe()
        Fluid_connect(m.Inlet, a)

        m.d_hyd = self.num("dmm") / 1000.0
        m.L = self.num("length")
        m.epsilon = self.num("eps") / 1000.0
        m.friction_model = self.choice("friction", "haaland")
        m.calculate()

        self.show_result("u", "%.4f" % (m.u if m.u is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("lam", "%.5f" % (m.lambda_ if m.lambda_ is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        if air_mode:
            # Conduit adiabatique : w et h inchanges, seule la pression chute.
            w, f_kgs, _p_in, h = input1[0], input1[1], input1[2], input1[3]
            p_out_bar = (m.Outlet.P or 0.0) / 1e5
            t_db = air_humide.Air_T_db(h=h, w=w)
            rh = air_humide.Air_RH(
                Pv_sat=air_humide.Air_Pv_sat(t_db), w=w, P=p_out_bar * 1e5)
            self.show_result("t", "%.1f °C" % t_db)
            self.show_result("rh", "%.1f %%" % rh)
            self.value = [w, f_kgs, p_out_bar, h]
        else:
            self.show_result("t", "-")
            self.show_result("rh", "-")
            self.value = fluid_out(m.Outlet)
        return self.value
