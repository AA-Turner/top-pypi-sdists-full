# -*- coding: utf-8 -*-
'''Conversions communes aux nœuds CTA composites.'''

from AHU.air_humide import air_humide
from PyqtSimulator.nodes.esm_node_helpers import make_air_port


def air_state(array):
    port = make_air_port(array)
    temperature = port.T
    humidity = port.RH
    density = air_humide.Air_rho_hum(temperature, humidity, port.P)
    volume_flow = port.F / density * 3600.0
    return {
        'port': port,
        'temperature': temperature,
        'humidity': humidity,
        'volume_flow': volume_flow,
    }


def enabled(node, key, default='Non'):
    return node.choice(key, default) == 'Oui'


def ensure_air_flow(port):
    if port.F is None:
        if port.F_dry is not None:
            port.F = port.F_dry * (1.0 + port.w / 1000.0)
    return port


# ---------------------------------------------------------------------------
# Réglages de chaque module, montrés quand le module est activé (23/12/2026)
# ---------------------------------------------------------------------------
_VIDE = "Vide : la consigne de soufflage."
#: choix qui active le module -> (préfixe du modèle, [(champ, libellé, défaut, attribut, aide)])
REGLAGES_MODULES = {
    'preheat': ('PREHC', [
        ('prehc_dp', 'Antigivre : perte de charge (Pa)', 0.0, 'P_drop', '')]),
    'heating': ('HC', [
        ('hc_t', 'Batterie chaude : température de sortie (°C)', '', 'To_target', _VIDE),
        ('hc_dp', 'Batterie chaude : perte de charge (Pa)', 0.0, 'P_drop', '')]),
    'cooling': ('CC', [
        ('cc_t', 'Batterie froide : température de sortie (°C)', '', 'T_target',
         _VIDE + " Utilisée quand l'air n'a pas à être déshumidifié."),
        ('cc_w', "Batterie froide : teneur en eau de sortie (g/kg)", '', 'w_target',
         "Vide : la teneur en eau du point de soufflage. L'air est déshumidifié s'il en contient plus."),
        ('cc_tsat', 'Batterie froide : température de surface (°C)', 7.0, 'T_sat',
         "Point de rosée de la batterie, proche de l'eau glacée ou de l'évaporation. "
         "La teneur en eau demandée doit rester au-dessus de la saturation à cette température."),
        ('cc_rh', 'Batterie froide : humidité de sortie (%)', 90.0, 'Outlet_RH',
         "Humidité relative en sortie quand la batterie déshumidifie."),
        ('cc_dp', 'Batterie froide : perte de charge (Pa)', 0.0, 'P_drop', '')]),
    'humidifier': ('HMD', [
        ('hmd_w', "Humidificateur : teneur en eau de sortie (g/kg)", '', 'wo_target',
         "Vide : la teneur en eau du point de soufflage."),
        ('hmd_tvap', 'Humidificateur : température de la vapeur (°C)', 100.0, 'T_vap', ''),
        ('hmd_dp', 'Humidificateur : perte de charge (Pa)', 0.0, 'P_drop', '')]),
    'postheat': ('POSTHC', [
        ('posthc_t', 'Post-chauffage : température de sortie (°C)', '', 'To_target', _VIDE),
        ('posthc_dp', 'Post-chauffage : perte de charge (Pa)', 0.0, 'P_drop', '')]),
}
CHAMPS_MODULES = [ch[:3] for _, champs in REGLAGES_MODULES.values() for ch in champs]
AIDES_MODULES = {ch[0]: ch[4] for _, champs in REGLAGES_MODULES.values() for ch in champs if ch[4]}
INVITES_MODULES = {ch[0]: 'consigne de soufflage' for _, champs in REGLAGES_MODULES.values() for ch in champs if ch[2] == ''}
VISIBILITE_MODULES = {ch[0]: (choix, 'Oui') for choix, (_, champs) in REGLAGES_MODULES.items() for ch in champs}
VISIBILITE_MODULES['defrost_t'] = ('preheat', 'Oui')
VISIBILITE_MODULES['hmd_tvap'] = [('humidifier', 'Oui'), ('humidifier_type', 'vapeur')]
VISIBILITE_CHOIX = {'humidifier_type': ('humidifier', 'Oui')}
#: ordre du formulaire : chaque module, puis ses réglages, dans le sens de l'air
ORDRE_MODULES = ['preheat', 'defrost_t', 'prehc_dp', 'heating', 'hc_t', 'hc_dp',
                 'cooling', 'cc_t', 'cc_w', 'cc_tsat', 'cc_rh', 'cc_dp',
                 'humidifier', 'humidifier_type', 'hmd_w', 'hmd_tvap', 'hmd_dp',
                 'postheat', 'posthc_t', 'posthc_dp']

#: mêmes clés que les signaux publiés (AHU_SIGNAL_LABELS) : une grandeur n'est montrée qu'une fois
RESULTATS_MODULES = [
    ('Q_preheat_kW', 'Batterie antigivre (kW)'),
    ('Q_heating_kW', 'Batterie chaude (kW)'),
    ('Q_cooling_kW', 'Batterie froide (kW)'),
    ('Q_humidifier_kW', 'Humidificateur (kW)'),
    ('water_humidifier_kg_h', "Eau d'humidification (kg/h)"),
    ('Q_postheat_kW', 'Batterie post-chauffage (kW)'),
]


def saisie(node, cle, defaut=''):
    """Valeur d'un champ ; None si le champ, vide par défaut, n'est pas rempli."""
    if defaut == '' and not str(node.get_param_text(cle, '')).strip():
        return None
    return node.num(cle, 0.0 if defaut == '' else defaut)


def reglages_modules(node):
    """Réglages saisis des modules activés, au format ``reglages`` des classes de CTA."""
    reglages = {}
    for choix, (prefixe, champs) in REGLAGES_MODULES.items():
        if enabled(node, choix, 'Non' if choix == 'preheat' else 'Oui'):
            reglages[prefixe] = {attribut: saisie(node, cle, defaut)
                                 for cle, _, defaut, attribut, _aide in champs}
    return reglages


def montrer_modules(node, signaux):
    """Puissance de chaque module ; « - » s'il est absent."""
    for cle, _ in RESULTATS_MODULES:
        valeur = getattr(signaux, cle, None)
        node.show_result(cle, '-' if valeur is None else '%.2f' % valeur)


def tableau_modules(model):
    """Dernier point de ``model.df``, une grandeur par ligne (état de l'air après chaque module)."""
    ligne = model.df.iloc[-1].dropna()
    return ligne.to_frame(type(model).__module__.rsplit('.', 1)[-1])


# ---------------------------------------------------------------------------
# Signaux publiés par les CTA composites (680, 690) -- item 2j, 2026-11-23
# ---------------------------------------------------------------------------
#: préfixe de composant dans ``model.df`` -> nom du signal de puissance
_AHU_POWER = (("PREHC", "Q_preheat_kW"), ("HC", "Q_heating_kW"), ("CC", "Q_cooling_kW"),
              ("HMD", "Q_humidifier_kW"), ("POSTHC", "Q_postheat_kW"))

AHU_SIGNAL_LABELS = {
    "T_mix_degC": "Température de mélange (°C)",
    "RH_mix_pct": "Humidité de mélange (%)",
    "Q_preheat_kW": "Batterie antigivre (kW)",
    "Q_heating_kW": "Batterie chaude (kW)",
    "Q_cooling_kW": "Batterie froide (kW)",
    "Q_humidifier_kW": "Humidificateur (kW)",
    "water_humidifier_kg_h": "Eau d'humidification (kg/h)",
    "Q_postheat_kW": "Batterie post-chauffage (kW)",
    "T_supply_degC": "Température de soufflage (°C)",
    "RH_supply_pct": "Humidité de soufflage (%)",
    "F_supply_kg_s": "Débit de soufflage (kg/s)",
    "recycling_pct": "Taux de recyclage (%)",
    "T_exhaust_degC": "Température de rejet (°C)",
    "RH_exhaust_pct": "Humidité de rejet (%)",
    "T_recovered_degC": "Air neuf après récupérateur (°C)",
    "T_efficiency_pct": "Efficacité en température du récupérateur (%)",
    "h_efficiency_pct": "Efficacité en enthalpie du récupérateur (%)",
    "Q_recovery_kW": "Puissance récupérée (kW)",
}


def ahu_signals(model, supply, exhaust=None, recycling_pct=None):
    """Grandeurs d'une CTA composite lues dans la DERNIÈRE ligne de ``model.df``
    (colonnes du modèle, aucune recalculée sauf la puissance récupérée, bilan
    débit d'air sec x écart d'enthalpie côté air neuf). Composant absent : None."""
    from types import SimpleNamespace
    df = getattr(model, "df", None)
    row = df.iloc[-1] if df is not None and len(df) else None

    def col(name):
        if row is None or name not in row.index:
            return None
        try:
            v = float(row[name])
        except (TypeError, ValueError):
            return None
        return v if v == v else None

    ns = SimpleNamespace()
    ns.T_mix_degC = col("AMX_Outlet_T[°C]")
    ns.RH_mix_pct = col("AMX_Outlet_RH[%]")
    for prefix, attr in _AHU_POWER:
        setattr(ns, attr, col("%s_Q_th[kW]" % prefix))
    ns.water_humidifier_kg_h = col("HMD_F_water[kg/h]")
    ns.T_supply_degC = getattr(supply, "T", None)
    ns.RH_supply_pct = getattr(supply, "RH", None)
    ns.F_supply_kg_s = getattr(supply, "F", None)
    ns.recycling_pct = recycling_pct
    ns.T_exhaust_degC = getattr(exhaust, "T", None) if exhaust is not None else None
    ns.RH_exhaust_pct = getattr(exhaust, "RH", None) if exhaust is not None else None
    ns.T_recovered_degC = col("EXC_Outlet1_T[°C]")
    ns.T_efficiency_pct = col("EXC_T_efficiency[%]")
    ns.h_efficiency_pct = col("EXC_h_efficiency[%]")
    f_dry, h_in, h_out = (col("EXC_Inlet1_F_dry[kgas/s]"), col("EXC_Inlet1_h[kJ/kgas]"),
                          col("EXC_Outlet1_h[kJ/kgas]"))
    ns.Q_recovery_kW = (f_dry * (h_out - h_in)
                        if None not in (f_dry, h_in, h_out) else None)
    return ns
