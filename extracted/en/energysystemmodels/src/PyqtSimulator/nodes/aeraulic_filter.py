# -*- coding: utf-8 -*-
"""Nœud Filtre CTA : loi propre (ΔP nominal ou Kv), colmatage, type ASHRAE.

Modèle : ``ThermodynamicCycles.Aeraulic.Filter`` (voir sa docstring pour les
lois et les sources).

* Loi propre « ΔP nominal » (historique) : ``ΔP = ΔP_nominal · (Qv/Qv_nominal)^n``.
* Loi propre « Kv » : ``Qv[m³/h] = Kv · ΔP[Pa]^(1/n)``.
* Colmatage : courbe MESURÉE ``z_d:ΔP`` (kg/m² : Pa) au débit de la courbe,
  saisie « 0:29.4; 0.4:39.2; 2.2:137 ». Hors de la plage saisie, le nœud
  affiche l'erreur : on n'extrapole pas un colmatage.
* Type ASHRAE 2024 Table 2 : contrôle de plausibilité des ΔP initial et final.
* Classe EN 779 (G2-F9), EN 1822 (E10-U17), ISO 16890 ou MERV : efficacité et
  correspondances affichées ; la classe ne fixe AUCUNE perte de charge.

Les paramètres sont des DONNÉES CONSTRUCTEUR : aucune valeur n'est imposée
par type ou par classe. Une scène enregistrée avant ces options retrouve ses
valeurs à l'identique (champs absents = défauts = loi historique).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AERAULIC_FILTER
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, make_fluid_port, fluid_out, air_as_fluid_port, is_air_payload)

from ThermodynamicCycles.Aeraulic import Filter as FilterModel
from ThermodynamicCycles.Aeraulic.Filter import ASHRAE_2024_MEDIA_FILTERS, FILTER_CLASSES
from ThermodynamicCycles.Connect import Fluid_connect

LAW_NOMINAL = "ΔP nominal"
LAW_KV = "Kv"
NO_TYPE = "(aucun)"
NO_CLASS = "(aucune)"
CLASS_TYPED = "ISO 16890 / MERV (saisir)"


def class_summary(info):
    """Résumé lisible d'une fiche de classe (filter_class_info)."""
    if info is None:
        return "-"
    if "iso16890_pct" in info:
        iso = ", ".join("%s %d-%d %%" % (k.replace("coarse", "Grossier"), lo, hi)
                        for k, (lo, hi) in info["iso16890_pct"].items())
        return "EN 779 %s ≈ ISO 16890 %s" % (info["class"], iso)
    if "mpps_integral" in info:
        return "EN 1822 %s (%s) ≥ %s %% MPPS" % (
            info["class"], info["group"], ("%g" % info["mpps_integral"]["efficiency_pct"]))
    if "en779_equivalent" in info:
        return "%s %s ≈ EN 779 %s" % (info["standard"], info["class"],
                                      "/".join(info["en779_equivalent"]) or "aucune")
    return "%s %s" % (info["standard"], info["class"])


def parse_loading_curve(text):
    """« z:dp; z:dp » -> [(z, dp), ...] ; texte vide -> None."""
    text = (text or "").strip()
    if not text:
        return None
    points = []
    for chunk in text.replace("\n", ";").split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        z, dp = chunk.split(":")
        points.append((float(z.replace(",", ".")), float(dp.replace(",", "."))))
    return points


@register_node(OP_NODE_AERAULIC_FILTER)
class CalcNode_AeraulicFilter(CalcNode):
    icon = "icons/cta_filtre.svg"
    op_code = OP_NODE_AERAULIC_FILTER
    op_title = "Filtre (CTA)"
    content_label_objname = "calc_node_aeraulic_filter"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 620

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 400.0),
        ("dpnom", "Perte nominale (Pa)", 120.0),
        ("qvnom", "Débit nominal (m³/h)", 1000.0),
        ("kv", "Kv (m³/h sous 1 Pa)", 100.0),
        ("expo", "Exposant n (-)", 2.0),
        ("curve", "Courbe de colmatage z_d:ΔP (kg/m²:Pa ; …)", ""),
        ("qvref", "Débit de la courbe (m³/h, 0 = débit nominal)", 0.0),
        ("zd", "Poussière retenue z_d (kg/m²)", 0.0),
        ("dpfinal", "ΔP final de remplacement (Pa, 0 = non saisi)", 0.0),
        ("fclasstxt", "Classe saisie (ISO ePM1 70%, MERV 13…)", ""),
    ]
    CHOICES = [
        ("law", "Loi propre", [LAW_NOMINAL, LAW_KV], LAW_NOMINAL),
        ("ftype", "Type (ASHRAE 2024 ch.29 Table 2)",
         [NO_TYPE] + list(ASHRAE_2024_MEDIA_FILTERS), NO_TYPE),
        ("fclass", "Classe (EN 779 / EN 1822 / ISO 16890)",
         [NO_CLASS] + list(FILTER_CLASSES) + [CLASS_TYPED], NO_CLASS),
    ]
    FIELD_VISIBILITY = {
        "dpnom": ("law", LAW_NOMINAL),
        "kv": ("law", LAW_KV),
        "fclasstxt": ("fclass", CLASS_TYPED),
    }
    FIELD_TIPS = {
        "expo": "1 = média fibreux visqueux (Fuks-Stechkina, Idel'chik ch.12) ; "
                "≈ 2 = média grossier turbulent. Donnée constructeur.",
        "curve": "Courbe d'essai de colmatage (ISO 16890-3, ASHRAE 52.2 DHC) au "
                 "débit de la courbe. Ex. Idel'chik Diagram 12.13 : "
                 "0:29.4; 0.4:39.2; 1.2:63.7; 2.2:137",
    }
    RESULTS = [
        ("qv", "Débit (m³/h)"),
        ("u", "Vitesse (m/s)"),
        ("dp", "Perte de charge (Pa)"),
        ("dpclean", "ΔP propre (Pa)"),
        ("colm", "Taux de colmatage ΔP/ΔP final (-)"),
        ("classe", "Classe"),
        ("pout", "Pression sortie (bar)"),
        ("etat", "État"),
    ]

    def evalOperation(self, input1, input2):
        air_mode = is_air_payload(input1)
        a = air_as_fluid_port(input1) if air_mode else make_fluid_port(input1)
        m = FilterModel()
        Fluid_connect(m.Inlet, a)

        m.shape = 'circular'
        m.d_hyd = self.num("dmm") / 1000.0
        m.delta_P_nominal = self.num("dpnom")
        m.qv_nominal_m3_h = self.num("qvnom")
        m.exponent = self.num("expo")
        if self.choice("law", LAW_NOMINAL) == LAW_KV:
            m.kv = self.num("kv")
        qvref = self.num("qvref")
        dpfinal = self.num("dpfinal")
        ftype = self.choice("ftype", NO_TYPE)
        fclass = self.choice("fclass", NO_CLASS)
        if fclass == CLASS_TYPED:
            fclass = self.get_param_text("fclasstxt", "").strip() or NO_CLASS
        try:
            m.loading_curve = parse_loading_curve(self.get_param_text("curve", ""))
            m.loading_curve_qv_m3_h = qvref if qvref > 0 else None
            m.dust_load_kg_m2 = self.num("zd")
            m.delta_P_final = dpfinal if dpfinal > 0 else None
            m.filter_type = None if ftype == NO_TYPE else ftype
            m.filter_class = None if fclass == NO_CLASS else fclass
            m.calculate()
        except Exception as exc:
            for key in ("qv", "u", "dp", "dpclean", "colm", "classe", "pout"):
                self.show_result(key, "-")
            self.show_result("etat", "ERREUR : %s" % str(exc)[:80])
            self.value = input1
            return self.value
        self._model = m

        self.show_result("qv", "%.1f" % ((m.qv_m3_s or 0.0) * 3600.0))
        self.show_result("u", "%.3f" % (m.u or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("dpclean", "-" if m.delta_P_clean is None else "%.2f" % m.delta_P_clean)
        self.show_result("colm", "-" if m.clogging_ratio is None else "%.3f" % m.clogging_ratio)
        self.show_result("classe", class_summary(m.filter_class_data))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        etat = []
        if m.replace_needed:
            etat.append("REMPLACER (ΔP ≥ ΔP final)")
        if m.initial_in_typical_range is False:
            etat.append("ΔP initial hors plage du type")
        if m.final_in_typical_range is False:
            etat.append("ΔP final hors plage du type")
        if m.final_within_2x_initial is False:
            etat.append("ΔP final > 2 × ΔP initial")
        self.show_result("etat", " ; ".join(etat) or "ok")

        if air_mode:
            w, f_kgs, _p_in, h = input1[0], input1[1], input1[2], input1[3]
            self.value = [w, f_kgs, (m.Outlet.P or 0.0) / 1e5, h]
        else:
            self.value = fluid_out(m.Outlet)
        return self.value
