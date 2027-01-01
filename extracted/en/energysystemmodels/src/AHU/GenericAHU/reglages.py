# -*- coding: utf-8 -*-
"""Réglages propres à chaque module d'une CTA composite (récupération ou recyclage).

    AirRecyclingAHU(config, data, reglages={'HC': {'To_target': 30.0}, 'CC': {'T_sat': 5.0}})

Les clés sont les préfixes des colonnes de ``df`` ; les réglages sont les attributs du
module lui-même (voir l'``INTERFACE`` de sa classe). Un réglage absent ou ``None`` laisse
la valeur habituelle : les consignes de soufflage pour les températures et l'humidité, les
valeurs par défaut du module pour le reste.
"""

#: préfixe -> (nom, clé de ``config`` qui active le module, réglages admis)
MODULES = {
    "EXC": ("récupérateur", "heat_exchanger", ("T_efficiency", "T_target")),
    "PREHC": ("batterie antigivre", "pre_heating_coil", ("To_target", "P_drop")),
    "HC": ("batterie chaude", "heating_coil", ("To_target", "P_drop")),
    "CC": ("batterie froide", "cooling_coil", ("T_target", "w_target", "T_sat", "Outlet_RH", "P_drop")),
    "HMD": ("humidificateur", "humidifier", ("wo_target", "T_vap", "P_drop")),
    "POSTHC": ("batterie de post-chauffage", "post_heating_coil", ("To_target", "P_drop")),
}


def verifier_reglages(reglages, config):
    """Copie nettoyée des réglages ; refuse un module inconnu ou inactif et un réglage inconnu."""
    propres = {}
    for prefixe, valeurs in (reglages or {}).items():
        if prefixe not in MODULES:
            raise ValueError("reglages : module %r inconnu ; admis : %s" % (prefixe, ", ".join(MODULES)))
        nom, cle, admis = MODULES[prefixe]
        inconnus = sorted(set(valeurs) - set(admis))
        if inconnus:
            raise ValueError("reglages : %s inconnu(s) pour la %s (%s) ; admis : %s"
                             % (", ".join(map(repr, inconnus)), nom, prefixe, ", ".join(admis)))
        valeurs = {k: float(v) for k, v in valeurs.items() if v is not None}
        if valeurs and not config.get(cle):
            raise ValueError("reglages : %s (%s) réglé(e) mais non activé(e), mettre config[%r] = True" % (nom, prefixe, cle))
        if valeurs.get("P_drop", 0.0) < 0.0:
            raise ValueError("reglages : perte de charge négative pour %s (%s)" % (nom, prefixe))
        propres[prefixe] = valeurs
    return propres


def regler(module, prefixe, reglages):
    """Pose les réglages du module, après ses consignes habituelles et avant son calcul."""
    for attribut, valeur in reglages.get(prefixe, {}).items():
        setattr(module, attribut, valeur)
