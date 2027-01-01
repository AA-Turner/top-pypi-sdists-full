# -*- coding: utf-8 -*-
"""Nœud Chaudière gaz naturel (EN12952/EN12953)."""

import json
import math

from PyqtSimulator.calc_conf import register_node, OP_NODE_NG_BOILER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt, humid_gas_out

from ThermodynamicCycles.Combustion import FlueGasAnalysis
from ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X import NG_Boiler_Efficiency
from ThermodynamicCycles.Connect import Fluid_connect


_GAS_PROFILES = {
    "CH4 pur": {"CH4": 1.0},
    "Gaz naturel standard": {"CH4": 0.90, "C2H6": 0.05, "N2": 0.03, "CO2": 0.02},
    "Gaz naturel riche": {"CH4": 0.95, "C2H6": 0.03, "N2": 0.01, "CO2": 0.01},
}
_CUSTOM_PROFILE = "Composition personnalisée"
_SUPPORTED_GAS_COMPONENTS = {
    "CH4", "C2H6", "C3H8", "n-C4H10", "i-C4H10", "n-C5H12",
    "i-C5H12", "neo-C5H12", "n-C6H14", "N2", "CO2", "H2",
}


def parse_gas_composition(text):
    """Parse et normalise une composition volumique personnalisée.

    Formats acceptés : ``CH4=90; C2H6=5; N2=3; CO2=2`` ou un objet JSON.
    Les valeurs peuvent être des fractions ou des pourcentages puisque leur
    somme est normalisée à 1.
    """
    raw = str(text or "").strip()
    if not raw:
        raise ValueError("La composition personnalisée est vide")

    if raw.startswith("{"):
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("La composition JSON doit être un objet")
        items = parsed.items()
    else:
        pairs = []
        for part in raw.replace("\n", ";").split(";"):
            part = part.strip()
            if not part:
                continue
            separator = "=" if "=" in part else ":" if ":" in part else None
            if separator is None:
                raise ValueError(
                    "Format attendu : CH4=90; C2H6=5; N2=3; CO2=2"
                )
            formula, value = part.split(separator, 1)
            pairs.append((formula.strip(), value.strip().replace(",", ".")))
        items = pairs

    composition = {}
    for formula, value in items:
        formula = str(formula).strip()
        if formula not in _SUPPORTED_GAS_COMPONENTS:
            raise ValueError(
                "Composant gaz non pris en charge : %s. Composants disponibles : %s"
                % (formula, ", ".join(sorted(_SUPPORTED_GAS_COMPONENTS)))
            )
        fraction = float(value)
        if fraction < 0:
            raise ValueError("La fraction de %s ne peut pas être négative" % formula)
        if fraction > 0:
            composition[formula] = composition.get(formula, 0.0) + fraction

    total = sum(composition.values())
    if total <= 0:
        raise ValueError("La somme de la composition doit être positive")
    return {formula: value / total for formula, value in composition.items()}


def format_gas_composition(composition):
    return "; ".join(
        "%s=%.3f %%" % (formula, fraction * 100.0)
        for formula, fraction in composition.items()
    )


_ECONOMISER_SIGNALS = (
    ("economiser_sensible_kW", "sensible_kW"),
    ("economiser_latent_kW", "latent_kW"),
    ("economiser_total_kW", "total_kW"),
    ("economiser_condensate_kg_h", "condensate_kg_h"),
    ("economiser_outlet_temperature_C", "T_out_C"),
)


def publish_economiser(model, T_out_C):
    """Économiseur sur fumées (option du nœud) : publie ses signaux sur ``model``.

    ``T_out_C`` = ``None`` : pas d'économiseur, signaux à ``None`` (non calculés,
    pas zéro). Sinon délègue à ``NG_Boiler_Efficiency.economiser`` (refroidissement
    segmenté des fumées de ``T_fg`` à ``T_out_C``, condensation sous la rosée).

    Le condensat est publié sous ``economiser_condensate_kg_h`` : ``condensate_kg_h``
    existe déjà sur le modèle et désigne l'eau condensée **dans la chaudière**,
    fumées à ``T_fg`` (``NG_Boiler_Efficiency.calculate``, étapes 10-11) — nulle
    dès que ``T_fg`` dépasse le point de rosée.

    Deux grandeurs dérivées sont publiées avec l'économiseur (item 2l de la loop) :

    * ``efficiency_with_economiser_lhv_pct`` = η1 = (Q_utile + Q_éco) / Q_comb (PCI),
      en comptant toute la chaleur de l'économiseur comme utile ;
    * ``economiser_fuel_saving_pct`` = 1 − η0/η1 = Q_éco / (Q_utile + Q_éco) :
      économie de combustible **à chaleur utile constante**. Ce n'est pas
      Q_éco / Q_utile, qui est la hausse de chaleur utile **à combustible
      constant** (13,7 % au lieu de 12,0 % sur le four 500 kW du handbook).
      η0 et η1 sont pris au même point de fonctionnement : la variation du
      rendement de la chaudière avec la charge réduite n'est pas modélisée.
    """
    result = None if T_out_C is None else model.economiser(T_out_C)
    for alias, key in _ECONOMISER_SIGNALS:
        setattr(model, alias, None if result is None else float(result[key]))
    model.efficiency_with_economiser_lhv_pct = None
    model.economiser_fuel_saving_pct = None
    if result is not None:
        q_useful = float(model.useful_heat_LHV)
        q_fuel = float(model.Q_ng_LHV)
        q_eco = float(result["total_kW"])
        if q_fuel <= 0.0 or q_useful + q_eco <= 0.0:
            raise ValueError(
                "Chaudière GN : puissance combustible ou utile nulle, "
                "économie de combustible de l'économiseur non définie."
            )
        model.efficiency_with_economiser_lhv_pct = 100.0 * (q_useful + q_eco) / q_fuel
        model.economiser_fuel_saving_pct = 100.0 * q_eco / (q_useful + q_eco)
    return result


def publish_signal_aliases(model):
    """Ajoute des alias explicites pour la socket de signal chaudière."""
    alias_map = {
        "boiler_efficiency_lhv_pct": ("efficiency_LHV", 100.0),
        "boiler_efficiency_hhv_pct": ("efficiency_HHV", 100.0),
        "useful_heat_demand_kW": ("Qth", 1.0),
        "useful_heat_lhv_kW": ("useful_heat_LHV", 1.0),
        "useful_heat_hhv_kW": ("useful_heat_HHV", 1.0),
        "fuel_input_lhv_kW": ("Q_ng_LHV", 1.0),
        "fuel_input_hhv_kW": ("Q_ng_HHV", 1.0),
        "fuel_flow_Nm3h": ("ng_flow", 1.0),
        "flue_gas_flow_wet_Nm3h": ("fg_flow_Nm3h", 1.0),
        "flue_gas_flow_dry_Nm3h": ("fg_flow_dry_Nm3h", 1.0),
        "air_fuel_ratio_Nm3_per_Nm3": ("air_fuel_ratio", 1.0),
        "excess_air_pct": ("excess_air_pct", 1.0),
        "flue_gas_loss_kW": ("flue_gas_loss", 1.0),
        "co_loss_kW": ("CO_loss", 1.0),
        "radiation_loss_kW": ("radiation_loss", 1.0),
        "condensation_recovery_kW": ("condensation_recovery", 1.0),
        "total_losses_lhv_kW": ("total_losses_LHV", 1.0),
        "total_losses_hhv_kW": ("total_losses_HHV", 1.0),
        "recoverable_flue_gas_sensible_kW": ("flue_gas_sensible_to_ambient_kW", 1.0),
        "recoverable_flue_gas_latent_kW": ("flue_gas_latent_to_ambient_kW", 1.0),
        "recoverable_flue_gas_total_kW": ("flue_gas_total_to_ambient_kW", 1.0),
        "flue_gas_dew_point_C": ("T_condensation", 1.0),
        "water_inlet_temperature_C": ("water_inlet_temperature_C", 1.0),
        "water_outlet_temperature_C": ("To", 1.0),
        "water_mass_flow_kg_s": ("water_mass_flow_kg_s", 1.0),
    }

    for alias, (attr, factor) in alias_map.items():
        try:
            value = getattr(model, attr)
            setattr(model, alias, None if value is None else float(value) * factor)
        except Exception:
            setattr(model, alias, None)


#: résultats de l'analyse des fumées : attribut du modèle, libellé (résultat et signal)
_ANALYSE = (
    ("efficiency_fuel_lhv_pct", "Rendement sur le PCI du gaz seul (%)"),
    ("efficiency_fuel_hhv_pct", "Rendement sur le PCS du gaz seul (%)"),
    ("CO2_dry_pct", "CO2 des fumées sèches, calculé (%)"),
    ("CO2_max_pct", "CO2 maximal du combustible (%)"),
    ("excess_air_from_CO2_pct", "Excès d'air d'après le CO2 mesuré (%)"),
    ("siegert_c", "Coefficient de Siegert"),
    ("siegert_loss_pct", "Pertes par les fumées selon Siegert (% du PCI)"),
    ("siegert_efficiency_pct", "Rendement de combustion selon Siegert (%)"),
)


@register_node(OP_NODE_NG_BOILER)
class CalcNode_NGBoiler(CalcNode):
    icon = "icons/iso_chaudiere.svg"
    op_code = OP_NODE_NG_BOILER
    op_title = "Chaudière GN"
    content_label_objname = "calc_node_ng_boiler"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -5)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -5), ("center", 50, 0, -33)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 4]
    HEIGHT = 520
    WIDTH = 250

    FIELDS = [
        ("to", "T° sortie eau (°C)", 80.0),
        ("tfg", "T° fumées (°C)", 180.0),
        ("o2", "O2 mesuré sec (%)", 3.5),
        ("co", "CO fumées (ppm)", 0.0),
        ("ng_flow", "Débit GN (Nm3/h, 0=auto)", 0.0),
        ("tamb", "T° ambiante (°C)", 25.0),
        ("rh", "Humidité relative (%)", 50.0),
        ("patm", "Pression atm (mbar)", 1013.25),
        ("qdesign", "Charge design (kW)", 1000.0),
        ("teco", "T° fumées sortie économiseur (°C)", 50.0),
        (
            "custom_composition",
            "Composition personnalisée (vol.; ex. CH4=90; C2H6=5; N2=3; CO2=2)",
            "CH4=90; C2H6=5; N2=3; CO2=2",
        ),
        # Analyse des fumées, en option : vide = sans effet, scènes antérieures inchangées
        ("tair", "T° air comburant (°C, vide = ambiante)", ""),
        ("co2", "CO2 mesuré sec (%, vide = non mesuré)", ""),
        ("co2_tol", "Écart de CO2 signalé (points de %)", 0.5),
        ("ea_releve", "Excès d'air relevé par ailleurs, à contrôler (%)", ""),
        ("siegert_coef", "Coefficient de Siegert saisi", ""),
    ]

    CHOICES = [
        (
            "profile", "Composition gaz",
            list(_GAS_PROFILES.keys()) + [_CUSTOM_PROFILE],
            "Gaz naturel standard",
        ),
        ("boiler_type", "Type chaudière", ["water_tube", "fire_tube"], "water_tube"),
        # Économiseur sur fumées : « Sans » par défaut, aucun effet sur le calcul
        # de la chaudière ni sur les scènes enregistrées.
        ("economiser", "Économiseur sur fumées", ["Sans", "Avec"], "Sans"),
        ("ea_source", "Excès d'air calculé avec", ["O2 mesuré", "CO2 mesuré"], "O2 mesuré"),
        ("co_ea", "Excès d'air tenant compte du CO", ["Non", "Oui"], "Non"),
        ("siegert", "Pertes de Siegert", [FlueGasAnalysis.AUCUN, FlueGasAnalysis.GAZ_HAUT, FlueGasAnalysis.GAZ_BAS,
                                          FlueGasAnalysis.SAISI], FlueGasAnalysis.AUCUN),
    ]

    RESULTS = [
        ("gas_composition", "Composition volumique utilisée (%)"),
        ("eta_lhv", "Rendement sur PCI (%)"),
        ("eta_hhv", "Rendement sur PCS (%)"),
        ("q_demand", "Puissance demandée par l'eau (kW)"),
        ("q_useful_lhv", "Puissance utile calculée, bilan PCI (kW)"),
        ("q_useful_hhv", "Puissance utile calculée, bilan PCS (kW)"),
        ("q_input_lhv", "Puissance combustible PCI (kW)"),
        ("q_input_hhv", "Puissance combustible PCS (kW)"),
        ("lhv", "PCI du gaz (kWh/Nm³)"),
        ("hhv", "PCS du gaz (kWh/Nm³)"),
        ("ng_used", "Débit GN normalisé (Nm³/h à 0 °C, 1,01325 bar)"),
        ("fg_flow", "Débit fumées humides normalisé (Nm³/h)"),
        ("fg_flow_dry", "Débit fumées sèches normalisé (Nm³/h)"),
        ("air_fuel", "Rapport air/gaz (Nm³/Nm³)"),
        ("excess_air", "Excès d'air (%)"),
        ("loss_fg", "Pertes sensibles fumées (kW)"),
        ("loss_co", "Pertes par CO (kW)"),
        ("loss_rad", "Pertes rayonnement (kW)"),
        ("cond_recovery", "Récupération condensation (kW)"),
        ("loss_total_lhv", "Pertes totales sur PCI (kW)"),
        ("loss_total_hhv", "Pertes totales sur PCS (kW)"),
        ("fg_cooling_sensible", "Fumées récupérables sensibles vers ambiance (kW)"),
        ("fg_cooling_latent", "Fumées récupérables latentes vers ambiance (kW)"),
        ("fg_cooling_total", "Fumées récupérables totales vers ambiance (kW)"),
        ("t_cond", "Point de rosée des fumées (°C)"),
        ("water_in", "Température entrée eau (°C)"),
        ("water_out", "Température sortie eau (°C)"),
        ("water_flow", "Débit massique d'eau (kg/s)"),
        ("eco_sensible", "Économiseur : chaleur sensible récupérée (kW)"),
        ("eco_latent", "Économiseur : chaleur latente récupérée (kW)"),
        ("eco_total", "Économiseur : chaleur totale récupérée (kW)"),
        ("eco_condensate", "Économiseur : condensat (kg/h)"),
        ("eco_eta_lhv", "Rendement avec économiseur sur PCI (%)"),
        ("eco_fuel_saving", "Économiseur : économie de combustible à chaleur utile constante (%)"),
        *_ANALYSE,
        ("message", "À retenir"),
    ]

    SIGNAL_LABELS = {
        "boiler_efficiency_lhv_pct": "Rendement chaudière sur PCI (%)",
        "boiler_efficiency_hhv_pct": "Rendement chaudière sur PCS (%)",
        "useful_heat_demand_kW": "Puissance demandée par l'eau (kW)",
        "useful_heat_lhv_kW": "Puissance utile bilan PCI (kW)",
        "useful_heat_hhv_kW": "Puissance utile bilan PCS (kW)",
        "fuel_input_lhv_kW": "Puissance combustible PCI (kW)",
        "fuel_input_hhv_kW": "Puissance combustible PCS (kW)",
        "fuel_flow_Nm3h": "Débit gaz naturel (Nm3/h)",
        "flue_gas_flow_wet_Nm3h": "Débit fumées humides (Nm3/h)",
        "flue_gas_flow_dry_Nm3h": "Débit fumées sèches (Nm3/h)",
        "air_fuel_ratio_Nm3_per_Nm3": "Rapport air/gaz (Nm3/Nm3)",
        "excess_air_pct": "Excès d'air (%)",
        "flue_gas_loss_kW": "Pertes fumées (kW)",
        "co_loss_kW": "Pertes CO (kW)",
        "radiation_loss_kW": "Pertes rayonnement (kW)",
        "condensation_recovery_kW": "Récupération condensation (kW)",
        "total_losses_lhv_kW": "Pertes totales sur PCI (kW)",
        "total_losses_hhv_kW": "Pertes totales sur PCS (kW)",
        "recoverable_flue_gas_sensible_kW": "Fumées récupérables sensibles (kW)",
        "recoverable_flue_gas_latent_kW": "Fumées récupérables latentes (kW)",
        "recoverable_flue_gas_total_kW": "Fumées récupérables totales (kW)",
        "flue_gas_dew_point_C": "Point de rosée fumées (°C)",
        "water_inlet_temperature_C": "Température entrée eau (°C)",
        "water_outlet_temperature_C": "Température sortie eau (°C)",
        "water_mass_flow_kg_s": "Débit massique eau (kg/s)",
        "economiser_sensible_kW": "Économiseur : chaleur sensible (kW)",
        "economiser_latent_kW": "Économiseur : chaleur latente (kW)",
        "economiser_total_kW": "Économiseur : chaleur totale (kW)",
        "economiser_condensate_kg_h": "Économiseur : condensat (kg/h)",
        "economiser_outlet_temperature_C": "Économiseur : T° fumées en sortie (°C)",
        "efficiency_with_economiser_lhv_pct": "Rendement avec économiseur sur PCI (%)",
        "economiser_fuel_saving_pct": "Économiseur : économie de combustible (%)",
        **dict(_ANALYSE),
    }

    def initSettings(self):
        super().initSettings()
        # Expose un modele des l'initialisation pour que la boite de mapping
        # de signal puisse proposer des variables emettrices avant le 1er calcul.
        self._model = NG_Boiler_Efficiency(gas_composition=dict(_GAS_PROFILES["Gaz naturel standard"]))
        publish_economiser(self._model, None)

    @staticmethod
    def _is_finite_number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

    def _facultatif(self, key, facteur=1.0):
        """Nombre saisi × facteur, ou None si le champ est vide."""
        v = self.num(key)                              # recopie aussi le texte du champ affiché
        return v * facteur if str(self.get_param_text(key, "")).strip() else None

    def evalOperation(self, input1, input2):
        inlet = make_fluid_port(input1)

        gas_profile = self.choice("profile", "Gaz naturel standard")
        if gas_profile == _CUSTOM_PROFILE:
            gas_composition = parse_gas_composition(
                self.get_param_text("custom_composition", "")
            )
        else:
            gas_composition = dict(
                _GAS_PROFILES.get(gas_profile, _GAS_PROFILES["Gaz naturel standard"])
            )

        ng_flow = self.num("ng_flow")
        ng_flow_value = None if ng_flow <= 0 else ng_flow

        par_CO2 = self.choice("ea_source", "O2 mesuré") == "CO2 mesuré"
        if par_CO2 and self._facultatif("co2") is None:
            raise ValueError("Chaudière GN : excès d'air demandé avec le CO2, mais CO2 mesuré vide.")

        model = NG_Boiler_Efficiency(
            gas_composition=gas_composition,
            ng_flow_Nm3h=ng_flow_value,
            flue_gas_temperature_C=self.num("tfg"),
            O2_measured=None if par_CO2 else self.num("o2") / 100.0,
            O2_basis="dry",
            CO_ppm=self.num("co"),
            ambient_temperature_C=self.num("tamb"),
            ambient_RH=self.num("rh") / 100.0,
            ambient_pressure_mbar=self.num("patm"),
            boiler_type=self.choice("boiler_type", "water_tube"),
            design_useful_heat_kW=self.num("qdesign"),
            air_temperature_C=self._facultatif("tair"),
            CO2_measured=self._facultatif("co2", 0.01),
            CO2_tolerance=self.num("co2_tol", 0.5) / 100.0,
            excess_air_entered_pct=self._facultatif("ea_releve"),
            CO_in_excess_air=self.choice("co_ea", "Non") == "Oui",
            siegert_fuel=self.choice("siegert", FlueGasAnalysis.AUCUN),
            siegert_coefficient=self._facultatif("siegert_coef"),
        )
        self._model = model

        Fluid_connect(model.Inlet, inlet)
        model.To = self.num("to")
        model.calculate()

        # Validation stricte: si le backend ne produit pas de sortie exploitable,
        # lever une erreur explicite (node invalide visible dans l'UI).
        if not self._is_finite_number(getattr(model.Outlet, "P", None)):
            raise ValueError("Chaudière GN: pression de sortie eau invalide.")
        if not self._is_finite_number(getattr(model.Outlet, "h", None)):
            raise ValueError("Chaudière GN: enthalpie de sortie eau invalide.")
        if not self._is_finite_number(getattr(model.Outlet, "F", None)):
            raise ValueError("Chaudière GN: debit de sortie eau invalide.")
        if not self._is_finite_number(getattr(model, "Qth", None)):
            raise ValueError("Chaudière GN: puissance Qth non calculee.")
        fg = getattr(model, "FG_Outlet", None)
        if fg is None:
            raise ValueError("Chaudière GN: port fumées absent.")
        if not self._is_finite_number(getattr(fg, "P", None)):
            raise ValueError("Chaudière GN: pression fumées invalide.")
        if not self._is_finite_number(getattr(fg, "h", None)):
            raise ValueError("Chaudière GN: enthalpie fumées invalide.")
        if not self._is_finite_number(getattr(fg, "F", None)):
            raise ValueError("Chaudière GN: debit fumées invalide.")

        self.show_result("gas_composition", format_gas_composition(gas_composition))
        self.show_result("eta_lhv", fmt(model.efficiency_LHV, "%.2f", 100.0))
        self.show_result("eta_hhv", fmt(model.efficiency_HHV, "%.2f", 100.0))
        self.show_result("q_demand", fmt(model.Qth, "%.2f"))
        self.show_result("q_useful_lhv", fmt(model.useful_heat_LHV, "%.2f"))
        self.show_result("q_useful_hhv", fmt(model.useful_heat_HHV, "%.2f"))
        self.show_result("q_input_lhv", fmt(model.Q_ng_LHV, "%.2f"))
        self.show_result("q_input_hhv", fmt(model.Q_ng_HHV, "%.2f"))
        self.show_result("lhv", fmt(model.LHV_kWh_Nm3, "%.4f"))
        self.show_result("hhv", fmt(model.HHV_kWh_Nm3, "%.4f"))
        self.show_result("ng_used", fmt(model.ng_flow, "%.3f"))
        self.show_result("fg_flow", fmt(model.fg_flow_Nm3h, "%.2f"))
        self.show_result("fg_flow_dry", fmt(model.fg_flow_dry_Nm3h, "%.2f"))
        self.show_result("air_fuel", fmt(model.air_fuel_ratio, "%.3f"))
        self.show_result("excess_air", fmt(model.excess_air_pct, "%.2f"))
        self.show_result("loss_fg", fmt(model.flue_gas_loss, "%.2f"))
        self.show_result("loss_co", fmt(model.CO_loss, "%.2f"))
        self.show_result("loss_rad", fmt(model.radiation_loss, "%.2f"))
        self.show_result("cond_recovery", fmt(model.condensation_recovery, "%.2f"))
        self.show_result("loss_total_lhv", fmt(model.total_losses_LHV, "%.2f"))
        self.show_result("loss_total_hhv", fmt(model.total_losses_HHV, "%.2f"))
        self.show_result("fg_cooling_sensible", fmt(model.flue_gas_sensible_to_ambient_kW, "%.2f"))
        self.show_result("fg_cooling_latent", fmt(model.flue_gas_latent_to_ambient_kW, "%.2f"))
        self.show_result("fg_cooling_total", fmt(model.flue_gas_total_to_ambient_kW, "%.2f"))
        self.show_result("t_cond", fmt(model.T_condensation, "%.2f"))
        water_in_C = model.Inlet.propriete('T', 'P', model.Inlet.P, 'H', model.Inlet.h) - 273.15
        model.water_inlet_temperature_C = water_in_C
        model.water_mass_flow_kg_s = model.Inlet.F
        publish_signal_aliases(model)
        # Le port fumées reste celui de la chaudière (avant économiseur) : seule la
        # chaleur récupérable est publiée, l'économiseur n'est pas un échangeur relié.
        with_eco = self.choice("economiser", "Sans") == "Avec"
        publish_economiser(model, self.num("teco") if with_eco else None)
        for key, alias in (("eco_sensible", "economiser_sensible_kW"),
                           ("eco_latent", "economiser_latent_kW"),
                           ("eco_total", "economiser_total_kW"),
                           ("eco_condensate", "economiser_condensate_kg_h")):
            self.show_result(key, fmt(getattr(model, alias), "%.1f"))
        self.show_result("eco_eta_lhv", fmt(model.efficiency_with_economiser_lhv_pct, "%.2f"))
        self.show_result("eco_fuel_saving", fmt(model.economiser_fuel_saving_pct, "%.2f"))
        for source in ("LHV", "HHV"):
            v = getattr(model, "efficiency_fuel_" + source)
            setattr(model, "efficiency_fuel_%s_pct" % source.lower(), None if v is None else 100.0 * v)
        for key, _ in _ANALYSE:
            self.show_result(key, fmt(getattr(model, key), "%.4f" if key == "siegert_c" else "%.2f"))
        if par_CO2:
            model.message = ("O2 saisi non lu : l'excès d'air vient du CO2. " + model.message).strip()
        self.show_result("message", model.message or "-")
        self.show_result("water_in", fmt(water_in_C, "%.2f"))
        self.show_result("water_out", fmt(model.To, "%.2f"))
        self.show_result("water_flow", fmt(model.Inlet.F, "%.4f"))

        self.value = [fluid_out(model.Outlet), humid_gas_out(model.FG_Outlet)]
        return self.value
