# -*- coding: utf-8 -*-
"""Nœud Récupérateur à plaques (Heat_plate_exchanger) - air humide, sensible.

Entrée 1 = air neuf, Entrée 2 = air extrait.
Sortie 1 = air neuf préchauffé, Sortie 2 = air extrait refroidi."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_HEAT_PLATE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out, fmt

from AHU.HeatRecovery import Heat_plate_exchanger
from AHU.Connect import Air_connect


def _with_dry(arr):
    """AirPort avec F_dry renseigné (requis par les récupérateurs)."""
    a = make_air_port(arr)
    try:
        a.F_dry = a.F / (1.0 + a.w / 1000.0)
    except (TypeError, ZeroDivisionError):
        a.F_dry = a.F
    return a


def _fix_air_F(port, fallback_F):
    """Le modèle ne renseigne pas toujours Outlet.F : on le reconstruit à partir
    de l'air sec et de l'humidité (conservation de masse)."""
    if port.F is None:
        try:
            port.F = port.F_dry * (1.0 + port.w / 1000.0)
        except (TypeError, ZeroDivisionError):
            port.F = fallback_F
    return port


@register_node(OP_NODE_HEAT_PLATE)
class CalcNode_HeatPlate(CalcNode):
    icon = "icons/cta_echangeur_plaques.svg"
    op_code = OP_NODE_HEAT_PLATE
    op_title = "Récupérateur à plaques"
    content_label_objname = "calc_node_heat_plate"
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 320
    FIELDS = [
        ("eff", "Efficacité température (%)", 80.0),
        ("ttarget", "T° cible air soufflé (°C)", 16.0),
    ]
    RESULTS = [
        ("q", "Récupération (kW)"),
        ("t1o", "T° sortie air neuf (°C)"),
        ("effr", "Efficacité effective (%)"),
    ]
    SIGNAL_LABELS = {
        "heat_transfer": "Puissance récupérée (kW)",
        "T1o": "Air neuf en sortie (°C)",
        "T2o": "Air extrait en sortie (°C)",
        "w2o": "Humidité absolue air extrait en sortie (g/kg air sec)",
        "RH2o": "Humidité relative air extrait en sortie (%)",
        "condensate_kg_h": "Condensats côté air extrait (kg/h)",
        "T_efficiency": "Efficacité en température (%)",
        "h_efficiency": "Efficacité en enthalpie (%)",
    }

    def evalOperation(self, input1, input2):
        self._model = None        # pas de modèle périmé publié si le calcul échoue
        a = _with_dry(input1)
        b = _with_dry(input2)
        M = Heat_plate_exchanger.Object()
        Air_connect(M.Inlet1, a)
        Air_connect(M.Inlet2, b)
        M.T_efficiency = self.num("eff")
        M.T_target = self.num("ttarget")
        M.calculate()
        M.T_efficiency = M.T_efficiency_applied   # résultat et signal : efficacité appliquée, pas la consigne
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        _fix_air_F(M.Outlet1, input1[1])
        _fix_air_F(M.Outlet2, input2[1])
        # sortie air extrait (item 2j) : lue sur le port calculé ; condensats =
        # air sec x baisse d'humidité absolue (g/kg -> kg/h)
        M.T2o = getattr(M.Outlet2, "T", None)
        M.w2o = getattr(M.Outlet2, "w", None)
        M.RH2o = getattr(M.Outlet2, "RH", None)
        try:
            M.condensate_kg_h = max(0.0, (float(M.Inlet2.w) - float(M.Outlet2.w)) / 1000.0
                                    * float(M.Inlet2.F_dry) * 3600.0)
        except (TypeError, ValueError):
            M.condensate_kg_h = None
        self.show_result("q", fmt(M.heat_transfer, "%.3f"))
        self.show_result("t1o", fmt(M.T1o, "%.2f"))
        self.show_result("effr", fmt(M.T_efficiency, "%.1f"))
        self.value = [air_out(M.Outlet1), air_out(M.Outlet2)]
        return self.value


