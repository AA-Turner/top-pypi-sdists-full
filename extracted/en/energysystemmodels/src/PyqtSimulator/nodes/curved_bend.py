# -*- coding: utf-8 -*-
"""Nœud Coude courbe hydraulique."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_CURVED_BEND
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import CurvedBend
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_CURVED_BEND)
class CalcNode_CurvedBend(CalcNode):
    icon = "icons/cta_coude_courbe.svg"
    op_code = OP_NODE_CURVED_BEND
    # « Arranger » décale le coude hors de la ligne : ses liaisons font un angle
    LAYOUT_BEND = True
    op_title = "Coude courbe"
    content_label_objname = "calc_node_curved_bend"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -2, -15)]
    SOCKET_POS_OUTPUTS = [("center", 50, 15, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 530

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 40.0),
        ("rmm", "Rayon courbure R0 (mm)", 20.0),
        # Angle de DEVIATION delta (Idel'chik, Diagramme 6.1 et 6.5) : l'angle
        # dont tourne l'ecoulement entre l'entree et la sortie du coude. Ce
        # n'est PAS l'angle de la conduite avec l'horizontale (16/11/2026,
        # question de Zoheir sur les releves).
        ("angle", "Déviation (°)", 90.0),
        ("rough", "Rugosité (mm)", 0.0015),
        ("hbcorr", "Corrections handbook (0 = non, 1 = oui)", 0.0),
        ("hbrough", "Multiplicateur de rugosité (0 = auto)", 0.0),
        ("hbaspect", "Rapport de section a/b (0 = sans objet)", 0.0),
        ("aspect", "Section rectangulaire a0/b0 (0 = circulaire)", 0.0),
    ]
    # Le libelle reste court (formulaire etroit) ; l'explication est en infobulle.
    FIELD_TIPS = {
        "angle": "Angle de déviation : angle dont tourne l'écoulement entre l'entrée et la sortie du coude "
                 "(Idel'chik, diag. 6.1 et 6.5) : 90 = coude à angle droit, "
                 "45 = coude à 45° (angle intérieur de 135°). "
                 "Ce n'est pas l'angle de la conduite avec l'horizontale.",
    }
    # 2026-09 : Idel'chik Diag. 6.1 (A1.B1.C1.k_Re.k_Delta) par defaut ;
    # 'legacy' = formule historique 0.21/(R/d)^2.5 (delta/90).
    CHOICES = [
        ("correlation", "Corrélation", ["idelchik", "legacy"], "idelchik"),
        ("kre", "Facteur de Reynolds k_Re (Re < 2e5)", ["Oui", "Non"], "Oui"),
        ("kdelta", "Facteur de rugosité k_Delta", ["Oui", "Non"], "Oui"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("ksi", "Ksi local (-)"),
        ("kre", "k_Re (-)"),
        ("note", "Domaine"),
        ("lam", "Lambda friction (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = CurvedBend.Object()
        Fluid_connect(m.Inlet, a)

        m.d_hyd = self.num("dmm") / 1000.0
        m.R_0 = self.num("rmm") / 1000.0
        m.delta = self.num("angle") * 3.141592653589793 / 180.0
        m.K = self.num("rough") * 1e-3
        m.correlation = self.choice("correlation", "idelchik")
        # Ajustements optionnels Idel'chik (meme saisie que Grille / Volet)
        m.apply_handbook_corrections = self.num("hbcorr", 0.0) >= 0.5
        hb_rough = self.num("hbrough", 0.0)
        m.handbook_roughness_multiplier = hb_rough if hb_rough > 0 else None
        hb_aspect = self.num("hbaspect", 0.0)
        m.handbook_aspect_ratio = hb_aspect if hb_aspect > 0 else None
        asp = self.num("aspect", 0.0)
        m.aspect_ratio = asp if asp > 0 else None
        m.apply_reynolds_factor = self.choice("kre", "Oui") == "Oui"
        m.apply_roughness_factor = self.choice("kdelta", "Oui") == "Oui"
        m.calculate()
        self._model = m      # expose le modele (courbe de reseau embarquee, menu Resultats)

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("ksi", "%.4f" % (m.ksi_loc if m.ksi_loc is not None else 0.0))
        self.show_result("kre", "%.3f" % (m.kRe if m.kRe is not None else 1.0))
        self.show_result("note", m.domain_note or "ok")
        self.show_result("lam", "%.5f" % (m.lambda_FRI if m.lambda_FRI is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
