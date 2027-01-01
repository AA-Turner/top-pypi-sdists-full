# -*- coding: utf-8 -*-
"""Nœud Chambre de combustion (Gas Turbine Combustor).

Entrées : **comburant** (air, à gauche) et, facultatif, **combustible** (en bas,
entrée du symbole ISO 14617-11 du brûleur) ; sortie : **fumées** (à droite).

* Sans combustible relié, rien ne change : le débit vient du champ
  « Débit combustible ».
* Combustible relié : son débit remplace le champ (ignoré), et un combustible
  pur CoolProp (méthane, éthane, propane, hydrogène…) donne sa composition.
* « Composition du combustible » (facultatif, ex. ``CH4:0.95, C2H6:0.03,
  N2:0.02``) : air stœchiométrique, facteur d'air λ, excès d'air et
  composition des fumées. Les propriétés de la sortie restent celles de l'air
  (écart documenté du modèle).
* « Fluide de sortie » (24/12/2026) : « Fluide d'entrée (historique) » par
  défaut, rien ne change ; « Fumées (composition calculée) » : la sortie porte
  le mélange Peng-Robinson des fumées et son enthalpie, bilan autour de la
  température de référence du PCI (validé sur six synoptiques de Gicquel,
  voir ``GasTurbine.Combustor``). Demande la composition du combustible.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GT_COMBUSTOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.GasTurbine import Combustor
from ThermodynamicCycles.Connect import Fluid_connect


SORTIE_HISTORIQUE = "Fluide d'entrée (historique)"
SORTIE_FUMEES = "Fumées (composition calculée)"


def _composition(text):
    """« CH4:0.95, C2H6:0.03 » -> {'CH4': 0.95, 'C2H6': 0.03} (vide -> None)."""
    text = str(text or "").strip()
    if not text:
        return None
    out = {}
    for part in text.replace(";", ",").split(","):
        if not part.strip():
            continue
        if ":" not in part:
            raise ValueError("Composition « %s » : écrire espèce:fraction, séparées par des "
                             "virgules (ex. CH4:0.95, N2:0.05)." % part.strip())
        sp, x = part.split(":", 1)
        out[sp.strip()] = float(x.strip().replace(" ", ""))
    return out


@register_node(OP_NODE_GT_COMBUSTOR)
class CalcNode_Combustor(CalcNode):
    icon = "icons/iso_bruleur_flamme.svg"
    op_code = OP_NODE_GT_COMBUSTOR
    op_title = "Combusteur"
    content_label_objname = "calc_node_combustor"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Entrée 0 : comburant (gauche) ; entrée 1 : combustible (bas, port ISO).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11), ("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 600

    CHOICES = [
        ("sortie", "Fluide de sortie", [SORTIE_HISTORIQUE, SORTIE_FUMEES], SORTIE_HISTORIQUE),
    ]
    FIELDS = [
        ("mf", "Débit combustible (kg/s ; ignoré si combustible relié)", 0.01),
        ("lhv", "PCI combustible (MJ/kg)", 43.0),
        ("eta", "Rendement combustion (-)", 1.0),
        ("qcool", "Refroidissement (kW)", 0.0),
        ("comp", "Composition du combustible (facultatif, ex. CH4:0.95, N2:0.05)", ""),
        ("afrs", "Air stœchiométrique saisi (kg/kg, 0 = calculé ou sans garde)", 0.0),
        ("tref", "Sortie fumées : température de référence du PCI (°C)", 25.0),
        ("tfuel", "Sortie fumées : T du combustible non relié (°C, vide = référence)", ""),
    ]
    RESULTS = [
        ("pfuel", "Puissance combustible (kW)"),
        ("ti", "Température entrée (°C)"),
        ("to", "Température sortie (°C)"),
        ("fout", "Débit sortie (kg/s)"),
        ("pout", "Pression sortie (bar)"),
        ("lam", "Facteur d'air λ (-)"),
        ("afrst", "Air stœchiométrique (kg/kg)"),
        ("o2", "O2 fumées, sur sec (%)"),
        ("co2", "CO2 fumées, sur sec (%)"),
    ]
    SIGNAL_LABELS = {
        "P_fuel": "Puissance combustible (W)",
        "To_degC": "Température des fumées (°C)",
        "m_fuel": "Débit combustible (kg/s)",
        "AFR": "Rapport air / combustible (kg/kg)",
        "AFR_stoich_calc": "Air stœchiométrique (kg/kg)",
        "lambda_air": "Facteur d'air λ (-)",
        "excess_air_pct": "Excès d'air (%)",
    }

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = Combustor.Object()
        Fluid_connect(m.Inlet, a)
        # entrée combustible RÉELLEMENT reliée (sinon le nœud de base passe input1)
        fuel_node, _idx = self.getInputWithSocketIndex(1)
        if fuel_node is not None:
            Fluid_connect(m.fuel_Inlet, make_fluid_port(input2))

        # combustible relié : son débit fait foi, le champ est ignoré
        m.m_fuel = 0.0 if (fuel_node is not None and m.fuel_Inlet.F is not None) \
            else self.num("mf")
        m.LHV = self.num("lhv") * 1e6
        m.eta_combustion = self.num("eta")
        m.Q_cooling = self.num("qcool") * 1000.0
        m.fuel_composition = _composition(self.get_param_text("comp", ""))
        # garde de richesse : prioritaire sur l'AFR calculé ; 0 = pas de saisie
        afrs = self.num("afrs", 0.0)
        m.AFR_stoich = afrs if afrs > 0 else None
        # fluide de sortie : celui de l'entrée (défaut, historique) ou les fumées
        if self.choice("sortie", SORTIE_HISTORIQUE) == SORTIE_FUMEES:
            m.outlet_composition = 'flue_gas'
            m.T_ref_LHV_degC = self.num("tref", 25.0)
            tfuel = self.num("tfuel", 0.0)       # relit le champ ; vide = pas de saisie
            m.T_fuel_degC = tfuel if str(self.get_param_text("tfuel", "")).strip() else None
        m.calculate()
        self._model = m

        self.show_result("pfuel", "%.3f" % ((m.P_fuel or 0.0) / 1000.0))
        self.show_result("ti", "%.2f" % (m.Ti_degC if m.Ti_degC is not None else 0.0))
        self.show_result("to", "%.2f" % (m.To_degC if m.To_degC is not None else 0.0))
        self.show_result("fout", "%.4f" % (m.Outlet.F if m.Outlet.F is not None else 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        y = m.flue_gas_composition
        self.show_result("lam", fmt(m.lambda_air, "%.3f"))
        self.show_result("afrst", fmt(m.AFR_stoich_calc, "%.3f"))
        self.show_result("o2", "-" if not y else fmt(y["O2"] / (1 - y["H2O"]), "%.2f", 100.0))
        self.show_result("co2", "-" if not y else fmt(y["CO2"] / (1 - y["H2O"]), "%.2f", 100.0))

        self.value = fluid_out(m.Outlet)
        return self.value
