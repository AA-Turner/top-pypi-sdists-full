# -*- coding: utf-8 -*-
"""Nœud Effet de système ventilateur (ASHRAE 2001 SI, ch.34, familles 7).

Modèle : ``ThermodynamicCycles.Aeraulic.FanSystemEffect``.

⚠️ CE NŒUD EST AUTONOME, ET CE N'EST PAS UN OUBLI DE CÂBLAGE. Un effet de
système dégrade la performance du VENTILATEUR ; ce n'est pas une résistance de
réseau et il ne s'additionne pas aux pertes de gaines (2021 SI, ch.21, p.21.12).
Le module ``Aeraulic`` refuse d'ailleurs délibérément de le ré-exporter avec les
composants de réseau, pour qu'un parcours générique ne le compte pas deux fois.
Le brancher entre deux gaines reviendrait exactement à cette erreur : il n'a
donc ni entrée ni sortie fluide, et publie sa valeur comme un résultat à lire,
à retrancher de la courbe constructeur du ventilateur.

Le raccordement est décrit par son code : ``ED7-*`` / ``ER7-*`` à
l'ASPIRATION (« Fan Inlet », ex. ED7-2), ``SR7-*`` au REFOULEMENT (« Fan
Outlet », ex. SR7-5 à SR7-12, diffuseurs SR7-2 et SR7-17) — catalogue ASHRAE
2001 SI, ch.34. (Corrigé le 28/09/2026 : cette docstring disait l'inverse.)
Les axes utiles dépendent du code, d'où plusieurs champs dont seuls certains
servent. Un axe manquant fait lever le modèle, il ne devine pas.

La liste ne propose que les codes que le modèle sait CALCULER
(``FanSystemEffect.calculable_codes()``) : ``ER7-1``, dont la table n'est pas
extraite de façon fiable, n'y figure plus ; ``SR7-17`` y reste et se calcule
désormais (champ « Ao/A1 »).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FAN_SYSTEM_EFFECT
from PyqtSimulator.nodes.esm_node_helpers import CalcNode

from ThermodynamicCycles.Aeraulic import FanSystemEffect

DEFAULT_CODE = "ED7-2"


def system_effect_codes():
    """Codes d'effet de système (familles 7) que le modèle sait calculer."""
    try:
        return FanSystemEffect.calculable_codes() or [DEFAULT_CODE]
    except Exception:
        return [DEFAULT_CODE]


@register_node(OP_NODE_FAN_SYSTEM_EFFECT)
class CalcNode_FanSystemEffect(CalcNode):
    icon = "icons/cta_effet_systeme.svg"
    op_code = OP_NODE_FAN_SYSTEM_EFFECT
    op_title = "Effet de système (ventilateur)"
    content_label_objname = "calc_node_fan_system_effect"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 500

    FIELDS = [
        ("ao", "Section au ventilateur Ao (m²)", 0.25),
        ("vo", "Vitesse au ventilateur Vo (m/s)", 10.0),
        ("rho", "Masse volumique (kg/m³)", 1.2),
        ("lreel", "Longueur réelle du raccordement L (m)", 1.0),
        ("lsurdo", "l/Do (-, 0 = sans longueur droite)", 0.0),
        ("rsurdo", "r/Do (-, 0 = sans objet)", 1.0),
        ("absurao", "ab/Ao (-, 0 = sans objet)", 0.0),
        ("arearatio", "Rapport de sections A1/Ao (SR7-2) (-, 0 = sans objet)", 0.0),
        ("aosura1", "Rapport de sections Ao/A1 (SR7-17) (-, 0 = sans objet)", 0.0),
        ("theta", "Angle (deg, 0 = sans objet)", 0.0),
    ]
    CHOICES = [
        ("code", "Code ASHRAE ch.34 (famille 7)", system_effect_codes(), DEFAULT_CODE),
    ]
    RESULTS = [
        ("le", "Longueur effective Le (m)"),
        ("lsurle", "L/Le (-)"),
        ("co", "Coefficient Co (-)"),
        ("pv", "Pression dynamique pv (Pa)"),
        ("dp", "Effet de système (Pa) — À RETRANCHER AU VENTILATEUR"),
        ("src", "Source du coefficient"),
    ]

    def evalImplementation(self):
        try:
            m = FanSystemEffect.Object()
            m.ashrae_code = self.choice("code", DEFAULT_CODE)
            m.Ao = self.num("ao")
            m.Vo = self.num("vo")
            m.rho = self.num("rho")
            m.L = self.num("lreel")
            for champ, attribut in (("lsurdo", "l_over_Do"), ("rsurdo", "r_over_Do"),
                                    ("absurao", "ab_over_Ao"), ("arearatio", "area_ratio"),
                                    ("aosura1", "ao_over_A1"),
                                    ("theta", "theta_deg")):
                valeur = self.num(champ)
                if valeur > 0 or champ == "lsurdo":       # l/Do = 0 : raccord posé au ventilateur
                    setattr(m, attribut, valeur)
            m.calculate()
            self._model = m

            self.show_result("le", "%.4f" % (m.Le or 0.0))
            self.show_result("lsurle", "%.4f" % (m.l_over_Le or 0.0))
            self.show_result("co", "%.4f" % (m.C_o or 0.0))
            self.show_result("pv", "%.2f" % (m.p_v or 0.0))
            self.show_result("dp", "%.2f" % (m.delta_P_system_effect or 0.0))
            self.show_result("src", str(m.citation or "-"))

            self.markInvalid(False)
            self.markDirty(False)
            self.grNode.setToolTip("")
            self.value = m.delta_P_system_effect
            return self.value
        except Exception as exc:
            self.markInvalid()
            self.grNode.setToolTip(str(exc))
            return None
