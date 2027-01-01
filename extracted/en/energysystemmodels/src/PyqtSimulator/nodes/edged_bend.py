# -*- coding: utf-8 -*-
"""Nœud Coude vif hydraulique."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_EDGED_BEND
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import EdgedBend
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_EDGED_BEND)
class CalcNode_EdgedBend(CalcNode):
    icon = "icons/iso_coude_vif.svg"
    op_code = OP_NODE_EDGED_BEND
    # « Arranger » décale le coude hors de la ligne : ses liaisons font un angle
    LAYOUT_BEND = True
    op_title = "Coude vif"
    content_label_objname = "calc_node_edged_bend"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 440

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 40.0),
        # Angle de DEVIATION delta (Idel'chik, Diagramme 6.1 et 6.5) : l'angle
        # dont tourne l'ecoulement entre l'entree et la sortie du coude. Ce
        # n'est PAS l'angle de la conduite avec l'horizontale (16/11/2026,
        # question de Zoheir sur les releves).
        ("angle", "Déviation (°)", 90.0),
        ("hbcorr", "Corrections handbook (0 = non, 1 = oui)", 0.0),
        ("hbrough", "Multiplicateur de rugosité (0 = auto)", 0.0),
        ("hbaspect", "Rapport de section a/b (0 = sans objet)", 0.0),
        # Idel'chik Diagr. 6.7 p. 433 : zeta = C1 . A . zeta_loc (08/12/2026).
        ("zmodel", "Facteur A du diagr. 6.7 (1 = oui, défaut ; 0 = historique)", 1.0),
        ("a0b0", "Section a0/b0 pour C1 (0 = ronde ou carrée)", 0.0),
    ]
    # Le libelle reste court (formulaire etroit) ; l'explication est en infobulle.
    FIELD_TIPS = {
        "zmodel": "1 (défaut) : ζ = C1·A·ζloc, Idel'chik 2008, diagramme 6.7 p. 433 "
                  "(A = 1,20 à 90°, 1,87 à 45°). 0 : ζ = ζloc seul, ancien calcul sans A (−16,9 % à 90°).",
        "a0b0": "Rapport des côtés a0/b0 d'une section rectangulaire (0,25 à 8), "
                "utilisé seulement avec le facteur A ; 0 = section ronde ou carrée (C1 = 1).",
        "angle": "Angle de déviation : angle dont tourne l'écoulement entre l'entrée et la sortie du coude "
                 "(Idel'chik, diag. 6.1 et 6.5) : 90 = coude à angle droit, "
                 "45 = coude à 45° (angle intérieur de 135°). "
                 "Ce n'est pas l'angle de la conduite avec l'horizontale.",
    }
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("ksi", "Ksi local (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = EdgedBend.Object()
        Fluid_connect(m.Inlet, a)

        m.d_hyd = self.num("dmm") / 1000.0
        m.delta = self.num("angle") * 3.141592653589793 / 180.0
        # Ajustements optionnels Idel'chik (meme saisie que Grille / Volet)
        m.apply_handbook_corrections = self.num("hbcorr", 0.0) >= 0.5
        hb_rough = self.num("hbrough", 0.0)
        m.handbook_roughness_multiplier = hb_rough if hb_rough > 0 else None
        hb_aspect = self.num("hbaspect", 0.0)
        m.handbook_aspect_ratio = hb_aspect if hb_aspect > 0 else None
        m.zeta_model = 'idelchik_6_7' if self.num("zmodel", 1.0) >= 0.5 else 'historique'
        a0b0 = self.num("a0b0", 0.0)
        m.a0_over_b0 = a0b0 if a0b0 > 0 else None
        m.calculate()
        self._model = m      # expose le modele (courbe de reseau embarquee, menu Resultats)

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("ksi", "%.4f" % (m.ksi_loc if m.ksi_loc is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
