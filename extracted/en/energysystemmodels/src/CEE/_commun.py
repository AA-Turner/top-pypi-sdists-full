"""Outils communs aux modules de fiches CEE (`fiches_*.py`).

Un module de fiches ne dépend PAS de `CEE.py` : chaque fonction rend un
dict dont `kWh_cumac` est la seule clé obligatoire. `CEE.py` y ajoute le
titre officiel, le prix, les MWh, les euros et la validité à la date
d'engagement.
"""

#: Version transmise par `CEE.py` quand la version en vigueur à la date
#: d'engagement n'est pas codée. La fonction de fiche calcule alors selon sa
#: version codée la plus récente ; `CEE.py` émet `VersionFicheWarning`.
VERSION_ANCIENNE = "antérieure, non vérifiée"

#: Répartition officielle des départements par zone climatique (PDF « La
#: répartition des départements par zone climatique », page « Opérations
#: standardisées » du ministère, relevé le 28/09/2026). Arrêté du 22/12/2014,
#: art. 4 : la France d'outre-mer relève de H3, sauf Saint-Pierre-et-Miquelon
#: (975) qui relève de H1.
ZONES_CLIMATIQUES = {
    "H1": {1, 2, 3, 5, 8, 10, 14, 15, 19, 21, 23, 25, 27, 28, 38, 39, 42, 43,
           45, 51, 52, 54, 55, 57, 58, 59, 60, 61, 62, 63, 67, 68, 69, 70, 71,
           73, 74, 75, 76, 77, 78, 80, 87, 88, 89, 90, 91, 92, 93, 94, 95,
           975},
    "H2": {4, 7, 9, 12, 16, 17, 18, 22, 24, 26, 29, 31, 32, 33, 35, 36, 37,
           40, 41, 44, 46, 47, 48, 49, 50, 53, 56, 64, 65, 72, 79, 81, 82, 84,
           85, 86},
    "H3": {6, 11, 13, 20, 30, 34, 66, 83, 971, 972, 973, 974, 976},
}


def _departement(departement):
    texte = str(departement).strip().upper()
    if texte in ("2A", "2B"):
        return 20
    try:
        return int(texte)
    except ValueError:
        raise ValueError("département %r illisible (attendu un numéro, "
                         "'2A' ou '2B')." % (departement,)) from None


def zone_climatique(zone=None, departement=None):
    """'H1' / 'H2' / 'H3' depuis une zone explicite ou un département."""
    if zone is not None:
        z = str(zone).strip().upper()
        if z in ZONES_CLIMATIQUES:
            return z
        raise ValueError("zone climatique %r inconnue (attendu H1, H2 ou "
                         "H3)." % (zone,))
    if departement is None:
        raise ValueError("fournir la zone climatique (H1/H2/H3) ou le "
                         "département.")
    d = _departement(departement)
    for z, departements in ZONES_CLIMATIQUES.items():
        if d in departements:
            return z
    raise ValueError("département %r rattaché à aucune zone climatique."
                     % (departement,))


def choisir(table, cle, nom, fiche):
    """`table[cle]`, ou une erreur qui nomme la fiche, le paramètre et les
    valeurs admises (jamais de retombée silencieuse sur une valeur)."""
    try:
        return table[cle]
    except (KeyError, TypeError):
        raise ValueError("%s : %s = %r inconnu. Valeurs admises : %s."
                         % (fiche, nom, cle,
                            ", ".join(repr(k) for k in table))) from None


def tranche(valeur, bornes, nom, fiche):
    """Valeur associée à la tranche contenant `valeur`.

    `bornes` : suite de (bas, haut, valeur, inclusion) où inclusion vaut
    '[)' (bas inclus, haut exclu, défaut), '(]', '[]' ou '()'. `None` pour
    une borne ouverte. Hors de toutes les tranches : ValueError."""
    x = float(valeur)
    for b in bornes:
        bas, haut, v = b[:3]
        incl = b[3] if len(b) > 3 else "[)"
        ok_bas = bas is None or (x >= bas if incl[0] == "[" else x > bas)
        ok_haut = haut is None or (x <= haut if incl[1] == "]" else x < haut)
        if ok_bas and ok_haut:
            return v
    raise ValueError("%s : %s = %r hors des tranches de la fiche."
                     % (fiche, nom, valeur))


def positif(valeur, nom, fiche, strict=True):
    x = float(valeur)
    if x < 0 or (strict and x == 0):
        raise ValueError("%s : %s = %r doit être %s." % (
            fiche, nom, valeur, "> 0" if strict else ">= 0"))
    return x


def fraction(valeur, nom, fiche, exemple="0.05 pour 5 %"):
    """Rapport entre 0 et 1 (bornes incluses). Un pourcentage saisi tel quel
    (30 pour 30 %) multiplierait le volume par 100 : ValueError."""
    x = float(valeur)
    if not 0 <= x <= 1:
        raise ValueError("%s : %s = %r est une fraction entre 0 et 1 (%s)."
                         % (fiche, nom, valeur, exemple))
    return x


def booleen(valeur, nom, fiche):
    """True ou False. Les booléens numpy, 0, 1 et None (= False) sont admis.
    Un texte (« non ») ou un autre nombre lève ValueError : toute chaîne non
    vide vaudrait True."""
    if valeur is None:
        return False
    if isinstance(valeur, str) or valeur not in (0, 1):
        raise ValueError("%s : %s = %r doit valoir True ou False."
                         % (fiche, nom, valeur))
    return bool(valeur)
