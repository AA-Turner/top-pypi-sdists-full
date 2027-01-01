# -*- coding: utf-8 -*-
"""Nœud Refroidisseur évaporatif (EvaporativeCooler) : direct ou indirect,
par son efficacité -- ASHRAE HVAC Systems & Equipment 2008, ch.40."""

import math

from PyqtSimulator.calc_conf import register_node, OP_NODE_EVAPORATIVE_COOLER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out

from ThermodynamicCycles.EvaporativeCooler import EvaporativeCooler


@register_node(OP_NODE_EVAPORATIVE_COOLER)
class CalcNode_EvaporativeCooler(CalcNode):
    icon = "icons/cta_refroidisseur_evaporatif.svg"
    op_code = OP_NODE_EVAPORATIVE_COOLER
    op_title = "Refroidisseur évaporatif"
    content_label_objname = "calc_node_evaporative_cooler"

    SOCKET_POS_INPUTS = [("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 300
    CHOICES = [
        ("kind", "Type", ["direct", "indirect"], "direct"),
    ]
    # Pas de valeur par défaut : efficacité et t* secondaire sont des données
    # (catalogue constructeur, conditions de l'air secondaire).
    FIELDS = [
        ("eps", "Efficacité (%)", ""),
        ("twbsec", "T humide air secondaire (°C)", ""),
        ("pdrop", "Perte de charge (Pa)", 0),
    ]
    FIELD_VISIBILITY = {
        "twbsec": ("kind", "indirect"),
    }
    RESULTS = [
        ("tout", "T sortie (°C)"),
        ("twb", "T humide entrée / sortie (°C)"),
        ("rh", "HR sortie (%)"),
        ("mwater", "Eau évaporée (g/s)"),
        ("q", "Puissance sensible (kW)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_air_port(input1)
        model = EvaporativeCooler.Object()
        model.Inlet = a
        model.kind = self.choice("kind", "direct")
        eps = self.num("eps", float("nan"))
        if math.isnan(eps):
            raise ValueError("%s : efficacité à renseigner (donnée constructeur, "
                             "ASHRAE : 70 à 95 %% en direct, 60 à 80 %% en indirect)"
                             % self.op_title)
        model.effectiveness = eps / 100.0
        if model.kind == "indirect":
            twb = self.num("twbsec", float("nan"))
            if math.isnan(twb):
                raise ValueError("%s : température humide de l'air secondaire à "
                                 "renseigner" % self.op_title)
            model.secondary_wet_bulb_degC = twb
        model.P_drop = self.num("pdrop", 0.0)
        model.calculate()
        self._signal_model = model
        self.show_result("tout", "%.2f" % model.T_out)
        self.show_result("twb", "%.2f / %.2f" % (model.T_wb_in, model.T_wb_out))
        self.show_result("rh", "%.1f" % model.Outlet.RH)
        self.show_result("mwater", "%.2f" % (model.F_water * 1000.0))
        self.show_result("q", "%.2f" % (model.Q_sensible / 1000.0))
        self.value = air_out(model.Outlet)
        return self.value
