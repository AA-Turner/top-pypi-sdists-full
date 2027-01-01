# -*- coding: utf-8 -*-
"""Nœud « Charge thermique » : un circuit vu du réseau (12/11/2026).

Un atelier, une batterie, un émetteur : une résistance hydraulique (Kv) qui
échange de la chaleur avec l'extérieur. Modèle :
``ThermodynamicCycles.Hydraulic.network.HeatExchangeElement``.

    hydraulique : Δp = (Q / Kv)² bar
    thermique   : h_sortie = h_entrée − P_prélevée / ṁ   (premier principe)

Quatre consignes thermiques : puissance prélevée, chute de température,
température de sortie, ou émetteur à UA et température ambiante (ε = 1 − e^−NUT,
Shah & Sekulic 2003, Table 3.3). Les deux premières sont IMPOSÉES quelle que
soit l'eau reçue : dans une boucle qui recircule sur elle-même, elles n'ont
pas de régime permanent — le solveur le signale ; y retenir la consigne UA.

C'est ce nœud qui donne au réseau une température de
RETOUR différente de la température de départ — donc, derrière un bypass ou
une recirculation, la température de mélange aux piquages d'un distributeur.

⚠️ CALCULÉ PAR LE SOLVEUR NODAL SEULEMENT (voir `epanet_equipment.py`).

⚠️ Le réseau reste hydrauliquement ISOTHERME : masse volumique et viscosité
sont celles de la source. Le bilan thermique suit les débits résolus ; l'effet
de la température sur les pertes de charge n'est pas rebouclé.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_THERMAL_LOAD
from PyqtSimulator.nodes.epanet_equipment import _NodalOnlyNode
from ThermodynamicCycles.Hydraulic.network import HeatExchangeElement  # noqa: F401 (modèle enveloppé)
from energysystemmodels.adapters.nodal_network import (
    THERMAL_LOAD_DELTA_T, THERMAL_LOAD_MODES, THERMAL_LOAD_POWER, THERMAL_LOAD_T_OUT,
    THERMAL_LOAD_UA,
)


@register_node(OP_NODE_THERMAL_LOAD)
class CalcNode_ThermalLoad(_NodalOnlyNode):
    icon = "icons/hyd_charge_thermique.svg"
    op_code = OP_NODE_THERMAL_LOAD
    op_title = "Charge thermique (atelier, émetteur)"
    content_label_objname = "calc_node_thermal_load"
    # déclarés ICI (pas hérités) : `_is_declarative_node_class` lit cls.__dict__
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 420
    CHOICES = [
        ("mode", "Consigne thermique", list(THERMAL_LOAD_MODES), THERMAL_LOAD_POWER),
    ]
    # Pas de valeur par défaut pour le Kv : c'est la caractéristique du
    # circuit (débit nominal en m³/h divisé par la racine de sa perte de
    # charge nominale en bar), à renseigner.
    FIELDS = [
        ("kv", "Kv du circuit (m³/h ; Q nominal / √Δp nominal en bar)", 0.0),
        ("power", "Puissance prélevée (kW ; négative = apport)", 0.0),
        ("dt", "Chute de température (K ; négative = échauffement)", 0.0),
        ("tset", "Température de sortie (°C)", 0.0),
        # UA : pas de valeur par défaut (donnée de l'émetteur). Se déduit d'un
        # point nominal : UA = −ṁ·cp·ln(1 − ΔT_eau / (T_entrée − T_ambiante)).
        ("ua", "UA de l'émetteur (kW/K)", 0.0),
        ("tamb", "Température ambiante (°C)", 20.0),
        # Calage sur une branche détaillée (16/11/2026) : chemin de la scène
        # de la branche SIMULÉE. Le nœud PROPOSE alors son Kv et sa puissance
        # équivalents (résultats « … proposé ») ; il ne modifie jamais les
        # champs saisis. Vide = aucun calage.
        ("calage", "Scène de branche pour calage (.json, vide = aucune)", ""),
    ]
    # Signal reçu : la température ambiante de l'émetteur (°C), d'une sonde,
    # d'une station météo ou d'un générateur de signal. Elle remplace le champ
    # « Température ambiante » pour le calcul (signal_bus.nodal_signal_inputs).
    NODAL_SIGNAL_INPUTS = {"tamb": "tamb"}

    # Grandeurs EMISES sur la sortie de signal (16/11/2026), sur le modele de
    # straight_pipe._publish_signal_outputs : celles que le solveur nodal a
    # MESUREES au dernier calcul. Avant tout calcul (ou apres un echec) elles
    # valent None -- jamais une valeur de construction prise pour un resultat.
    SIGNAL_LABELS = {
        "tamb": "Température ambiante (°C)",
        "delta_P": "Perte de charge (Pa)",
        "Qth_kW": "Puissance prélevée (kW ; négative = apport)",
        "flow_m3h": "Débit (m³/h)",
        "T_in_C": "Température d'entrée (°C)",
        "T_out_C": "Température de sortie (°C)",
    }
    SIGNAL_OUTPUT_KEYS = ("delta_P", "Qth_kW", "flow_m3h", "T_in_C", "T_out_C")
    # calc_sub_window : relancer les afficheurs relies une fois le resultat
    # nodal applique (le noeud n'est jamais evalue par le moteur historique).
    NODAL_SIGNAL_OUTPUTS = True

    @property
    def _signal_model(self):
        from types import SimpleNamespace
        emis = dict.fromkeys(self.SIGNAL_OUTPUT_KEYS)
        emis.update(getattr(self, "_nodal_signal_values", None) or {})
        return SimpleNamespace(tamb=self.num("tamb", 20.0), **emis)

    _CALAGE_KEYS = ("eq_kind", "kv_prop", "p_prop", "ua_prop", "q_cal")

    def branch_calibration(self):
        """Conseil de calage : `branch_equivalent` sur la scène désignée par
        le champ « calage ». Rend None si le champ est vide. Ne modifie AUCUN
        champ saisi : c'est à l'utilisateur de recopier les valeurs proposées
        (le Kv n'est exact qu'au point de calage -- voir branch_equivalent).
        Mis en cache par (chemin, date de modification, T ambiante)."""
        import os
        from energysystemmodels.adapters.branch_equivalent import branch_equivalent
        from energysystemmodels.adapters.nodal_network import THERMAL_LOAD_UA
        path = str(self.get_param_text("calage", "") or "").strip().strip('"')
        if not path:
            return None
        ua_mode = self.choice("mode", THERMAL_LOAD_POWER) == THERMAL_LOAD_UA
        tamb = self.num("tamb", 20.0) if ua_mode else None
        key = (os.path.abspath(path), os.path.getmtime(path), tamb)
        cache = getattr(self, "_calibration_cache", None)
        if cache is None or cache[0] != key:
            self._calibration_cache = (key, branch_equivalent(path, t_ambient_C=tamb))
        return self._calibration_cache[1]

    def show_branch_calibration(self):
        """Affiche le conseil de calage dans les résultats (« - » sans calage,
        le motif du refus si la scène ne se réduit pas)."""
        def _f(v, fmt):
            return "-" if v is None else fmt % v
        try:
            eq = self.branch_calibration()
        except Exception as exc:
            eq = None
            shown = dict.fromkeys(self._CALAGE_KEYS, "-")
            shown["eq_kind"] = "calage impossible : %s" % " ".join(str(exc).split())[:200]
        else:
            shown = dict.fromkeys(self._CALAGE_KEYS, "-")
            if eq is not None:
                kind = eq.equivalent_kind
                if eq.pumps:
                    kind += " (pompe : %s)" % ", ".join(eq.pumps)
                shown.update({"eq_kind": kind, "kv_prop": "%.4g" % eq.kv,
                              "p_prop": _f(eq.power_kW, "%.4g"),
                              "ua_prop": _f(eq.ua_kW_K, "%.4g"),
                              "q_cal": "%.4g" % eq.flow_m3h})
        for k, v in shown.items():
            self.show_result(k, v)
        return eq

    def expose_backend_model(self, values, outlet_state=None):
        """Solveur nodal : retient les grandeurs mesurees pour la sortie de
        signal. Une grandeur absente du resultat reste None."""
        def _kelvin_vers_celsius(t):
            return None if t is None else float(t) - 273.15
        dp = values.get("delta_p")
        q = values.get("heat_power")
        qv = values.get("flow_m3h")
        self._nodal_signal_values = {
            "delta_P": None if dp is None else float(dp),
            "Qth_kW": None if q is None else float(q) / 1000.0,
            "flow_m3h": None if qv is None else float(qv),
            "T_in_C": _kelvin_vers_celsius(values.get("temperature_in")),
            "T_out_C": _kelvin_vers_celsius(values.get("temperature_out")),
        }
        self.show_branch_calibration()
        return self._nodal_signal_values

    FIELD_VISIBILITY = {
        "power": ("mode", THERMAL_LOAD_POWER),
        "dt": ("mode", THERMAL_LOAD_DELTA_T),
        "tset": ("mode", THERMAL_LOAD_T_OUT),
        "ua": ("mode", THERMAL_LOAD_UA),
        "tamb": ("mode", THERMAL_LOAD_UA),
    }
    RESULTS = [
        ("qv", "Débit (m³/h)"),
        ("dp", "Perte de charge (Pa)"),
        ("pin", "P entrée (bar)"),
        ("pout", "P sortie (bar)"),
        ("qth", "Puissance prélevée (kW)"),
        ("tin", "Température d'entrée (°C)"),
        ("tout", "Température de sortie (°C)"),
        ("sig_tamb", "Température ambiante reçue par signal (°C)"),
        # Conseil du calage (jamais recopié dans les champs saisis)
        ("eq_kind", "Équivalent de la branche"),
        ("kv_prop", "Kv proposé par le calage (m³/h)"),
        ("p_prop", "Puissance proposée par le calage (kW)"),
        ("ua_prop", "UA proposé par le calage (kW/K)"),
        ("q_cal", "Débit de la branche au calage (m³/h)"),
    ]

    def check_parameters(self):
        self._positive("kv", "le Kv du circuit (à renseigner)")
        if self.choice("mode", THERMAL_LOAD_POWER) == THERMAL_LOAD_UA:
            self._positive("ua", "le UA de l'émetteur (à renseigner)")
