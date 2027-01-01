# -*- coding: utf-8 -*-
"""Nœud « Centrale d'air comprimé (bilan) » (op 718, autonome, sans port).

Frontend de ``Compressor.compressed_air_plant`` (VB98, 19/12/2026) : air libre
aspiré équivalent à un débit normal, condensats, chaleur dégagée dans la salle
et ventilation, chaleur récupérable sur l'eau. Les fractions de chaleur sont
des DONNÉES du constructeur. Pré-rempli : exemple du chapitre 5 d'Atlas Copco,
*Compressed Air Manual* 2015 (vis lubrifiée, 162 kW sur l'arbre, 175 kW au
total, sécheur frigorifique 14,1 kW rejetés ; § 5.4.1 sur 445 l/s).

Compression elle-même (travail, refoulement) : nœud Compresseur ; réservoir :
``FlashTank.receiver_sizing`` ; régulation charge / vide : nœud tout-ou-rien.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COMPRESSED_AIR_PLANT
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.Compressor import compressed_air_plant as CA


class _Bilan:
    """Résultats du bilan, lus par attribut (signaux, tables)."""

    def __init__(self, **valeurs):
        self.__dict__.update(valeurs)


@register_node(OP_NODE_COMPRESSED_AIR_PLANT)
class CalcNode_CompressedAirPlant(CalcNode):
    icon = "icons/COMPRESSOR.svg"
    op_code = OP_NODE_COMPRESSED_AIR_PLANT
    op_title = "Centrale d'air comprimé (bilan)"
    content_label_objname = "calc_node_compressed_air_plant"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 720
    WIDTH = 300
    FIELDS = [
        ("qn", "Débit normal à convertir (Nl/s, 0 = aucun)", 200.0),
        ("t_asp", "Température d'aspiration (°C)", 30.0),
        ("p_asp", "Pression d'aspiration (bar a)", 1.0),
        ("q_fad", "Débit aspiré pour les condensats (l/s)", 445.0),
        ("hr", "Humidité relative à l'aspiration (%)", 60.0),
        ("rapport", "Rapport de pression p service / p aspiration (-)", 8.0),
        ("t_rosee", "Point de rosée sous pression (°C)", 6.0),
        ("p_arbre", "Puissance sur l'arbre (kW)", 162.0),
        ("p_totale", "Puissance totale absorbée (kW)", 175.0),
        ("p_secheur", "Chaleur rejetée par le sécheur (kW)", 14.1),
        ("f_salle", "Part de P arbre rejetée dans la salle (%)", 94.0),
        ("dt_vent", "Échauffement admis de l'air de ventilation (K)", 10.0),
        ("f_recup", "Part de P arbre récupérable sur l'eau (%, 0 = aucune)", 70.0),
        ("t_eau_e", "Eau de récupération, entrée (°C)", 60.0),
        ("t_eau_s", "Eau de récupération, sortie (°C)", 80.0),
    ]
    RESULTS = [
        ("q_fad_n", "Air libre équivalent au débit normal (l/s)"),
        ("f1", "Eau aspirée f1 (g/s)"),
        ("f3", "Condensats f3 (g/s)"),
        ("p_salle", "Chaleur dégagée dans la salle (kW)"),
        ("m_vent", "Ventilation (kg/s)"),
        ("v_vent", "Ventilation (m³/s)"),
        ("p_recup", "Chaleur récupérable (kW)"),
        ("m_eau", "Débit d'eau de récupération (kg/s)"),
    ]
    SIGNAL_LABELS = {
        "P_salle": "Chaleur dégagée dans la salle (kW)",
        "P_recup": "Chaleur récupérable (kW)",
        "f3": "Condensats (g/s)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            T_asp = 273.15 + self.num("t_asp")
            p_asp = self.num("p_asp")
            qn = self.num("qn")
            self.show_result("q_fad_n", "-" if qn <= 0 else
                             fmt(CA.free_air_delivery(qn, T_asp, p_asp), "%.2f"))
            f1, f2, f3 = CA.condensate_flow(self.num("q_fad"), self.num("hr") / 100.0, T_asp,
                                            self.num("rapport"), 273.15 + self.num("t_rosee"))
            self.show_result("f1", fmt(f1, "%.3f"))
            self.show_result("f3", fmt(f3, "%.3f"))
            P, m, V = CA.room_heat_and_ventilation(
                self.num("p_arbre"), self.num("p_totale"), self.num("p_secheur"),
                self.num("f_salle") / 100.0, self.num("dt_vent"))
            self.show_result("p_salle", fmt(P, "%.2f"))
            self.show_result("m_vent", fmt(m, "%.3f"))
            self.show_result("v_vent", fmt(V, "%.3f"))
            f_rec = self.num("f_recup")
            if f_rec > 0:
                P_E, m_E = CA.waterborne_heat_recovery(self.num("p_arbre"), f_rec / 100.0,
                                                       self.num("t_eau_e"), self.num("t_eau_s"))
                self.show_result("p_recup", fmt(P_E, "%.2f"))
                self.show_result("m_eau", fmt(m_E, "%.4f"))
            else:
                P_E = 0.0
                self.show_result("p_recup", "-")
                self.show_result("m_eau", "-")
            self._model = _Bilan(P_salle=P, P_recup=P_E, f3=f3, f1=f1, f2=f2,
                                          m_vent=m, V_vent=V)
            self.P_salle, self.P_recup, self.f3 = P, P_E, f3
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            self.markDescendantsDirty()
            self.evalChildren()
            return self._model
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
