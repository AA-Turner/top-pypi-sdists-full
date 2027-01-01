# -*- coding: utf-8 -*-
"""Nœud Diamètre économique de conduite : diamètre intérieur qui minimise le
coût annuel total (annuité d'investissement + énergie de pompage).

Bloc autonome. Modèle : ``ThermodynamicCycles.Hydraulic.EconomicPipeDiameter``
(Genić et al., éq. 9.1-9.5 d'Al-Malah 2017 ; erreur d'unités de l'éq. 9.4
documentée dans le module). Valeurs pré-remplies = cas du ch. 9 du livre :
eau 36 000 kg/h à 25 °C, 2 000 m d'acier au carbone, coefficients 2015.
"""

from CoolProp.CoolProp import PropsSI

from PyqtSimulator.calc_conf import register_node, OP_NODE_ECONOMIC_PIPE_DIAMETER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

COHERENT = "Unités cohérentes (W → kW)"
EQ_9_4 = "Éq. 9.4 imprimée (comme Aspen)"


@register_node(OP_NODE_ECONOMIC_PIPE_DIAMETER)
class CalcNode_EconomicPipeDiameter(CalcNode):
    icon = "icons/iso_diametre_economique.svg"
    op_code = OP_NODE_ECONOMIC_PIPE_DIAMETER
    op_title = "Diamètre économique de conduite"
    content_label_objname = "calc_node_economic_pipe_diameter"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 620
    WIDTH = 280
    CHOICES = [
        ("fluid", "Fluide (CoolProp)", ["Water", "Ethanol", "Toluene", "Methanol"], "Water"),
        ("conv", "Coût d'exploitation", [COHERENT, EQ_9_4], COHERENT),
    ]
    FIELDS = [
        ("q", "Débit massique (kg/h)", 36000.0),
        ("t", "Température (°C)", 25.0),
        ("p", "Pression pour les propriétés (bar)", 1.01325),
        ("l", "Longueur (m)", 2000.0),
        ("eps", "Rugosité absolue (mm)", 0.04572),
        ("dmin", "Diamètre mini cherché (mm)", 20.0),
        ("dmax", "Diamètre maxi cherché (mm)", 350.0),
        ("X", "X, prix du tube ($/m^(1+x))", 153.2),
        ("x", "x, exposant du prix", 1.472),
        ("F", "F, vannes, raccords, montage (-)", 6.5),
        ("a", "a, annuité (-)", 0.1),
        ("b", "b, maintenance (-)", 0.1),
        ("Y", "Y, heures de marche (h/an)", 8760.0),
        ("C_en", "C_en, prix de l'énergie ($/kWh)", 0.072),
        ("J", "J, pertes singulières / frottement (-)", 0.5),
        ("E", "E, rendement de pompage (-)", 0.5),
        ("M", "M, frottement ξ = M (ε/D)^m", 0.11),
        ("m", "m, exposant du frottement", 0.25),
    ]
    RESULTS = [
        ("d", "Diamètre intérieur optimal (mm)"),
        ("v", "Vitesse à l'optimum (m/s)"),
        ("ct", "Coût annuel total ($/an)"),
        ("cf", "dont investissement ($/an)"),
        ("co", "dont énergie de pompage ($/an)"),
    ]
    SIGNAL_LABELS = {"D_opt_m": "Diamètre optimal (m)", "C_T": "Coût annuel total ($/an)"}

    def evalImplementation(self):
        self._model = None
        try:
            from ThermodynamicCycles.Hydraulic.EconomicPipeDiameter import (
                annual_costs, optimum_diameter)
            T = self.num("t") + 273.15
            P = 1e5 * self.num("p")
            rho = PropsSI("D", "T", T, "P", P, self.choice("fluid", "Water"))
            coef = {k: self.num(k) for k in ("X", "x", "F", "a", "b", "Y", "C_en",
                                              "J", "E", "M", "m")}
            conv = self.choice("conv", COHERENT) == EQ_9_4
            m = self.num("q") / 3600.0
            args = dict(L=self.num("l"), mass_flow=m, rho=rho,
                        roughness=self.num("eps") * 1e-3, coefficients=coef)
            D, ct = optimum_diameter(D_min=self.num("dmin") * 1e-3,
                                     D_max=self.num("dmax") * 1e-3,
                                     convention_eq_9_4=conv, **args)
            cf, co, _ = annual_costs(D, convention_eq_9_4=conv, **args)
            self._model = {"D_opt_m": D, "C_T": ct, "C_F": cf, "C_O": co, "rho": rho}
            self.show_result("d", fmt(D * 1e3, "%.2f"))
            self.show_result("v", fmt(m / rho / (3.141592653589793 * D ** 2 / 4), "%.3f"))
            self.show_result("ct", fmt(ct, "%.0f"))
            self.show_result("cf", fmt(cf, "%.0f"))
            self.show_result("co", fmt(co, "%.0f"))
            self.value = []
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
