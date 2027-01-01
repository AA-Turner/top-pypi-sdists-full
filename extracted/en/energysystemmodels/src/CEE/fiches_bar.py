"""Fiches CEE standardisées du secteur RÉSIDENTIEL (BAR-*).

Chaque fonction calcule le montant de certificats en kWh cumac d'une fiche,
tel que l'écrit la section 5 « Montant de certificats en kWh cumac » du PDF
officiel de la version codée (seule source admise). Les tableaux ont été
relus sur le rendu image du PDF, pas seulement sur le texte extrait.

Règles communes :

* une entrée hors des tableaux de la fiche, une valeur inconnue ou un
  paramètre manquant lève `ValueError` — jamais de montant nul silencieux ;
* l'éligibilité (conditions de la section 3 : professionnel, preuves,
  performances minimales, non-cumul, date d'engagement) n'est PAS vérifiée,
  sauf lorsqu'une condition conditionne le choix de la ligne du tableau ;
  chaque docstring dit ce qui ne l'est pas ;
* `version_fiche` (« A64-6 » ou « vA64-6 ») : `None` retient la version
  codée la plus récente ; une version non codée lève `ValueError` ;
* les rendements et taux (Etas, ηs, T) s'entrent en POURCENT (ex. 126 pour
  126 %), comme les écrivent les fiches.

Chaque fonction rend un dict dont `kWh_cumac` est la seule clé obligatoire.
"""

import math
import unicodedata

from CEE._commun import (VERSION_ANCIENNE, booleen, choisir, positif, tranche,
                         zone_climatique)


# ---------------------------------------------------------------------------
# Outils locaux
# ---------------------------------------------------------------------------

def _version(fiche, version_fiche, versions):
    """Version codée retenue (dernière de `versions` si `version_fiche` est
    None), ou ValueError si la version demandée n'est pas codée."""
    if version_fiche is None or version_fiche == VERSION_ANCIENNE:
        return versions[-1]
    v = str(version_fiche).strip()
    if v[:1] in ("v", "V"):
        v = v[1:]
    v = v.upper().replace(".", "-")
    if v not in versions:
        raise ValueError("%s : version %r non codée. Versions codées : %s."
                         % (fiche, version_fiche, ", ".join(versions)))
    return v


def _cle(texte):
    """Normalise un libellé : minuscules, sans accents, espaces, tirets et
    apostrophes remplacés par des tirets bas."""
    if texte is None:
        return None
    t = unicodedata.normalize("NFKD", str(texte))
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.strip().lower()
    for c in ("-", " ", "'", "’", "/"):
        t = t.replace(c, "_")
    while "__" in t:
        t = t.replace("__", "_")
    return t


def _libelle(valeur, alias, nom, fiche):
    """Libellé canonique : `alias` associe chaque forme normalisée admise à
    sa forme canonique. Toute autre valeur lève ValueError."""
    return choisir(alias, _cle(valeur), nom, fiche)


def _entier(valeur, nom, fiche, minimum=1):
    """Entier >= minimum (un float de valeur entière est accepté)."""
    if valeur is None:
        raise ValueError("%s : %s manquant." % (fiche, nom))
    x = float(valeur)
    if not math.isfinite(x) or x != int(x):
        raise ValueError("%s : %s = %r doit être un nombre entier."
                         % (fiche, nom, valeur))
    n = int(x)
    if n < minimum:
        raise ValueError("%s : %s = %r doit être >= %d."
                         % (fiche, nom, valeur, minimum))
    return n


def _requis(valeur, nom, fiche):
    if valeur is None:
        raise ValueError("%s : %s manquant." % (fiche, nom))
    return valeur


_MAISON_APPART = {
    "maison": "maison", "maison_individuelle": "maison",
    "appartement": "appartement",
}

_MAISON_COLLECTIF = {
    "maison": "maison", "maison_individuelle": "maison",
    "batiment_collectif": "collectif", "collectif": "collectif",
}

#: Trois types de logement (BAR-TH-110, 116, 117).
_TROIS_LOGEMENTS = {
    "maison": "maison", "maison_individuelle": "maison",
    "appartement_chauffage_individuel": "appartement_chauffage_individuel",
    "appartement_avec_chauffage_individuel":
        "appartement_chauffage_individuel",
    "appartement_chauffage_collectif": "appartement_chauffage_collectif",
    "appartement_avec_chauffage_collectif":
        "appartement_chauffage_collectif",
}

_EXISTANT_NEUF = {"existant": "existant", "logement_existant": "existant",
                  "batiment_existant": "existant",
                  "neuf": "neuf", "logement_neuf": "neuf",
                  "batiment_neuf": "neuf"}

#: Départements d'outre-mer et libellés des fiches DOM (BAR-TH-124, 135).
_DOM_DEPARTEMENTS = {971: "guadeloupe", 972: "martinique", 973: "guyane",
                     974: "reunion", 976: "mayotte"}
_DOM_NOMS = {"guadeloupe": "guadeloupe", "martinique": "martinique",
             "guyane": "guyane", "reunion": "reunion", "la_reunion": "reunion",
             "mayotte": "mayotte"}


def _territoire_dom(territoire, departement, fiche):
    if territoire is not None:
        return _libelle(territoire, _DOM_NOMS, "territoire", fiche)
    if departement is None:
        raise ValueError("%s : fournir le territoire (Guadeloupe, Martinique, "
                         "Guyane, Réunion, Mayotte) ou le département."
                         % fiche)
    try:
        d = int(str(departement).strip())
    except ValueError:
        d = None
    return choisir(_DOM_DEPARTEMENTS, d, "departement", fiche)


#: Facteur correctif « surface habitable » le plus fréquent des fiches BAR
#: (maisons) : 0,3 / 0,5 / 0,6 / 0,7 / 1 / 1,1 / 1,6. Relu, pour chaque fiche
#: qui l'emploie, sur l'image de sa section 5 (bornes identiques partout).
_S_MAISON_7 = ((None, 35, 0.3), (35, 60, 0.5), (60, 70, 0.6), (70, 90, 0.7),
               (90, 110, 1.0), (110, 130, 1.1, "[]"), (130, None, 1.6, "()"))

#: Variante « appartement » : 0,5 / 0,7 / 1 / 1,2 / 1,5 / 1,9 / 2,5
#: (BAR-EQ-115, BAR-TH-129, BAR-TH-159).
_S_APPART_7 = ((None, 35, 0.5), (35, 60, 0.7), (60, 70, 1.0), (70, 90, 1.2),
               (90, 110, 1.5), (110, 130, 1.9, "[]"), (130, None, 2.5, "()"))


def _surface(surface, nom, fiche):
    return positif(_requis(surface, nom, fiche), nom, fiche)


def _pourcent(valeur, nom, fiche):
    """Rendement ou taux en pourcent ; refuse une fraction (< 2) qui
    signalerait une saisie en valeur décimale."""
    x = float(_requis(valeur, nom, fiche))
    if x <= 2:
        raise ValueError("%s : %s = %r semble exprimé en fraction ; la fiche "
                         "l'exprime en %% (ex. 126 pour 126 %%)."
                         % (fiche, nom, valeur))
    return x


def _zone_par_unite(fiche, montants, zone, departement, quantite, nom_q,
                    entier=False):
    """Montant par unité selon la zone climatique x quantité."""
    z = zone_climatique(zone, departement)
    unitaire = montants[z]
    if entier:
        q = _entier(quantite, nom_q, fiche)
    else:
        q = _surface(quantite, nom_q, fiche)
    return {"kWh_cumac": unitaire * q, "zone": z,
            "montant_unitaire_kWh_cumac": unitaire, nom_q: q}


def _par_zone(fiche, montants, zone, departement):
    z = zone_climatique(zone, departement)
    return {"kWh_cumac": float(montants[z]), "zone": z}


# ---------------------------------------------------------------------------
# BAR-EN : enveloppe
# ---------------------------------------------------------------------------

_V_EN_101 = ("A33-3", "A64-6")
#: Montant par m² d'isolant selon la version (H1, H2, H3).
_EN_101 = {"A33-3": {"H1": 1700, "H2": 1400, "H3": 900},
           "A64-6": {"H1": 1700, "H2": 1400, "H3": 920}}


def BAR_EN_101(surface=None, zone=None, departement=None, version_fiche=None):
    """BAR-EN-101 — Isolation de combles ou de toiture.

    Versions codées : vA33-3 et vA64-6. Sources : PDF vA33-3 et PDF vA64-6,
    section 5 (tableaux relus sur l'image).
    Formule : montant par m² d'isolant x S, surface d'isolant (m²).
    vA64-6 : H1 1 700 ; H2 1 400 ; H3 920.
    vA33-3 : H1 1 700 ; H2 1 400 ; H3 900 (seule la zone H3 diffère).
    Non vérifié : résistance thermique minimale (7 m².K/W en comble perdu,
    6 en rampant), professionnel RGE, visite préalable, délai de 7 jours.
    """
    f = "BAR-EN-101"
    v = _version(f, version_fiche, _V_EN_101)
    r = _zone_par_unite(f, _EN_101[v], zone, departement, surface, "surface")
    r["version_fiche"] = v
    return r


_V_EN_102 = ("A65-4",)


def BAR_EN_102(surface=None, zone=None, departement=None, version_fiche=None):
    """BAR-EN-102 — Isolation des murs.

    Version codée : vA65-4 (seule). Source : PDF vA65-4, section 5.
    Formule : montant par m² d'isolant (H1 1 600 ; H2 1 300 ; H3 880)
    x S, surface d'isolant (m²).
    Non vérifié : conditions de la section 3 (résistance thermique,
    professionnel, preuves).
    """
    f = "BAR-EN-102"
    _version(f, version_fiche, _V_EN_102)
    return _zone_par_unite(f, {"H1": 1600, "H2": 1300, "H3": 880},
                           zone, departement, surface, "surface")


_V_EN_103 = ("A29-2", "A36-4", "A64-6")
#: Montant par m² d'isolant selon la version. vA29-2 et vA36-4 portent le
#: même tableau (images relues : « 1600 » en vA29-2, « 1 600 » en vA36-4).
_EN_103 = {"A29-2": {"H1": 1600, "H2": 1300, "H3": 900},
           "A36-4": {"H1": 1600, "H2": 1300, "H3": 900},
           "A64-6": {"H1": 1100, "H2": 890, "H3": 590}}


def BAR_EN_103(surface=None, zone=None, departement=None, version_fiche=None):
    """BAR-EN-103 — Isolation d'un plancher.

    Versions codées : vA29-2, vA36-4 et vA64-6. Sources : PDF de chaque
    version, section 5 (tableaux relus sur l'image).
    Formule : montant par m² d'isolant x S, surface d'isolant (m²).
    vA64-6 : H1 1 100 ; H2 890 ; H3 590.
    vA29-2 et vA36-4 : H1 1 600 ; H2 1 300 ; H3 900.
    Non vérifié : conditions de la section 3.
    """
    f = "BAR-EN-103"
    v = _version(f, version_fiche, _V_EN_103)
    r = _zone_par_unite(f, _EN_103[v], zone, departement, surface, "surface")
    r["version_fiche"] = v
    return r


_V_EN_104 = ("A54-2",)


def BAR_EN_104(surface=None, zone=None, departement=None, version_fiche=None):
    """BAR-EN-104 — Fenêtre ou porte-fenêtre complète avec vitrage isolant.

    Version codée : vA54-2 (seule). Source : PDF vA54-2, section 5.
    Formule : montant par m² de fenêtres, doubles fenêtres ou
    portes-fenêtres posées (H1 3 800 ; H2 3 100 ; H3 2 100) x S (m²).
    Non vérifié : performances Uw/Sw de la section 3.
    """
    f = "BAR-EN-104"
    _version(f, version_fiche, _V_EN_104)
    return _zone_par_unite(f, {"H1": 3800, "H2": 3100, "H3": 2100},
                           zone, departement, surface, "surface")


_V_EN_105 = ("A37-2", "A64-4")
_EN_105 = {"A37-2": {"H1": 1700, "H2": 1300, "H3": 900},
           "A64-4": {"H1": 1200, "H2": 1000, "H3": 670}}


def BAR_EN_105(surface=None, zone=None, departement=None, version_fiche=None):
    """BAR-EN-105 — Isolation des toitures terrasses.

    Versions codées : vA37-2 et vA64-4. Sources : PDF vA37-2 et PDF vA64-4,
    section 5 (tableaux relus sur l'image).
    Formule : montant par m² d'isolant x S (m²).
    vA64-4 : H1 1 200 ; H2 1 000 ; H3 670.
    vA37-2 : H1 1 700 ; H2 1 300 ; H3 900.
    Non vérifié : conditions de la section 3.
    """
    f = "BAR-EN-105"
    v = _version(f, version_fiche, _V_EN_105)
    r = _zone_par_unite(f, _EN_105[v], zone, departement, surface, "surface")
    r["version_fiche"] = v
    return r


_V_EN_106 = ("A64-5",)
_EN_106 = {("maison", "existant"): 320, ("maison", "neuf"): 210,
           ("collectif", "existant"): 380, ("collectif", "neuf"): 250}


def BAR_EN_106(surface=None, type_logement=None, etat_logement=None,
               version_fiche=None):
    """BAR-EN-106 — Isolation de combles ou de toitures (France d'outre-mer).

    Version codée : vA64-5 (seule). Source : PDF vA64-5, section 5.
    Formule : montant par m² d'isolant posé x S (m²), selon le type
    (maison individuelle / bâtiment collectif) et l'état (logement existant
    / neuf) : maison 320 / 210 ; collectif 380 / 250. Pas de zone
    climatique.
    `type_logement` : 'maison' ou 'batiment_collectif' ;
    `etat_logement` : 'existant' ou 'neuf'.
    Non vérifié : exclusion des bâtiments neufs à la Réunion au-dessus de
    600 m, conditions de la section 3.
    """
    f = "BAR-EN-106"
    _version(f, version_fiche, _V_EN_106)
    t = _libelle(type_logement, _MAISON_COLLECTIF, "type_logement", f)
    e = _libelle(etat_logement, _EXISTANT_NEUF, "etat_logement", f)
    unitaire = _EN_106[(t, e)]
    s = _surface(surface, "surface", f)
    return {"kWh_cumac": unitaire * s, "type_logement": t,
            "etat_logement": e, "montant_unitaire_kWh_cumac": unitaire,
            "surface": s}


#: vA20-3 : section 5 reformulée, coefficients identiques (vérifié sur
#: l'image) — même tableau, seul le glyphe « < » des bornes change.
_V_EN_107 = ("A20-3", "A64-4")
_EN_107 = {("maison", "existant"): (200, 240), ("maison", "neuf"): (130, 150),
           ("collectif", "existant"): (240, 280),
           ("collectif", "neuf"): (160, 180)}


def BAR_EN_107(surface=None, type_logement=None, etat_logement=None,
               resistance_thermique=None, version_fiche=None):
    """BAR-EN-107 — Isolation des murs (France d'outre-mer).

    Versions codées : vA20-3 et vA64-4. Source : PDF vA64-4, section 5 ;
    le tableau du PDF vA20-3 est identique (relu sur l'image).
    Formule : montant par m² d'isolant posé x S (m²), selon le type de
    logement, l'état (existant / neuf) et la résistance R (m².K/W) :
    colonnes 0,5 <= R < 1,2 et 1,2 <= R.
    Maison : existant 200 / 240, neuf 130 / 150 ; collectif : existant
    240 / 280, neuf 160 / 180. R < 0,5 : hors tableau (ValueError).
    Non vérifié : conditions de la section 3.
    """
    f = "BAR-EN-107"
    _version(f, version_fiche, _V_EN_107)
    t = _libelle(type_logement, _MAISON_COLLECTIF, "type_logement", f)
    e = _libelle(etat_logement, _EXISTANT_NEUF, "etat_logement", f)
    r = float(_requis(resistance_thermique, "resistance_thermique", f))
    col = tranche(r, ((0.5, 1.2, 0), (1.2, None, 1)),
                  "resistance_thermique", f)
    unitaire = _EN_107[(t, e)][col]
    s = _surface(surface, "surface", f)
    return {"kWh_cumac": unitaire * s, "type_logement": t,
            "etat_logement": e, "resistance_thermique": r,
            "montant_unitaire_kWh_cumac": unitaire, "surface": s}


_V_EN_108 = ("A37-2", "A54-3")


def BAR_EN_108(surface=None, zone=None, departement=None, version_fiche=None,
               nombre_fermetures=None):
    """BAR-EN-108 — Fermeture isolante.

    Versions codées : vA37-2 et vA54-3. Sources : PDF vA37-2 et PDF vA54-3,
    section 5 (tableaux relus sur l'image).
    vA54-3 : montant par m² de fermeture isolante posée (H1 510 ; H2 420 ;
    H3 280) x S, surface totale posée (m²) — `surface` requis.
    vA37-2 : montant PAR FERMETURE isolante posée (H1 900 ; H2 730 ;
    H3 490) x N, nombre de fermetures posées — `nombre_fermetures` requis
    (la surface n'intervient pas).
    Non vérifié : conditions de la section 3.
    """
    f = "BAR-EN-108"
    v = _version(f, version_fiche, _V_EN_108)
    if v == "A37-2":
        if nombre_fermetures is None:
            raise ValueError("%s vA37-2 : nombre_fermetures requis (montant "
                             "par fermeture isolante posée)." % f)
        r = _zone_par_unite(f, {"H1": 900, "H2": 730, "H3": 490}, zone,
                            departement, nombre_fermetures,
                            "nombre_fermetures", entier=True)
    else:
        r = _zone_par_unite(f, {"H1": 510, "H2": 420, "H3": 280},
                            zone, departement, surface, "surface")
    r["version_fiche"] = v
    return r


_V_EN_109 = ("A24-1",)


def BAR_EN_109(surface=None, type_logement=None, version_fiche=None):
    """BAR-EN-109 — Réduction des apports solaires par la toiture (France
    d'outre-mer).

    Version codée : vA24-1 (seule). Source : PDF vA24-1, section 5.
    Formule : montant par m² de toiture protégée (maison individuelle 400 ;
    bâtiment collectif 520) x S (m²). Pas de zone climatique.
    Non vérifié : conditions de la section 3.
    """
    f = "BAR-EN-109"
    _version(f, version_fiche, _V_EN_109)
    t = _libelle(type_logement, _MAISON_COLLECTIF, "type_logement", f)
    unitaire = {"maison": 400, "collectif": 520}[t]
    s = _surface(surface, "surface", f)
    return {"kWh_cumac": unitaire * s, "type_logement": t,
            "montant_unitaire_kWh_cumac": unitaire, "surface": s}


_V_EN_110 = ("A35-1",)


def BAR_EN_110(nombre_fenetres=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-EN-110 — Fenêtre ou porte-fenêtre complète avec vitrage
    pariétodynamique.

    Version codée : vA35-1 (seule). Source : PDF vA35-1, section 5.
    Formule : montant par fenêtre posée (H1 7 100 ; H2 6 000 ; H3 4 200)
    x N, nombre de fenêtres ou portes-fenêtres posées.
    Non vérifié : conditions de la section 3.
    """
    f = "BAR-EN-110"
    _version(f, version_fiche, _V_EN_110)
    return _zone_par_unite(f, {"H1": 7100, "H2": 6000, "H3": 4200},
                           zone, departement, nombre_fenetres,
                           "nombre_fenetres", entier=True)


# ---------------------------------------------------------------------------
# BAR-EQ : équipements
# ---------------------------------------------------------------------------

_V_EQ_115 = ("A28-1",)
_EQ_115 = {
    "maison": {"montant": {"H1": 4400, "H2": 3700, "H3": 2700},
               "surface": _S_MAISON_7, "fixe": 650},
    "appartement": {"montant": {"H1": 2600, "H2": 2200, "H3": 1700},
                    "surface": _S_APPART_7, "fixe": 410},
}


def BAR_EQ_115(type_logement=None, surface_habitable=None,
               suivi_confort=None, zone=None, departement=None,
               nombre_appartements=1, version_fiche=None):
    """BAR-EQ-115 — Dispositif d'affichage et d'interprétation des
    consommations d'énergie.

    Version codée : vA28-1 (seule). Source : PDF vA28-1, section 5.
    Formule : montant(zone) x coefficient « suivi du confort » (oui 1 ;
    non 0,8) x facteur correctif(surface habitable) + part fixe.
    Maison : H1 4 400 ; H2 3 700 ; H3 2 700 ; facteurs 0,3 / 0,5 / 0,6 /
    0,7 / 1 / 1,1 / 1,6 ; part fixe 650.
    Appartement : H1 2 600 ; H2 2 200 ; H3 1 700 ; facteurs 0,5 / 0,7 / 1 /
    1,2 / 1,5 / 1,9 / 2,5 ; part fixe 410. Tranches : S < 35 ; 35-60 ;
    60-70 ; 70-90 ; 90-110 ; 110 <= S <= 130 ; > 130.
    Personne morale équipant N appartements de même surface à la même
    adresse : le montant calculé pour un appartement (part fixe comprise)
    est multiplié par N (`nombre_appartements`, appartement seulement).
    Non vérifié : conditions de la section 3.
    """
    f = "BAR-EQ-115"
    _version(f, version_fiche, _V_EQ_115)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    d = _EQ_115[t]
    z = zone_climatique(zone, departement)
    if suivi_confort is None or not isinstance(suivi_confort, bool):
        raise ValueError("%s : suivi_confort doit valoir True ou False."
                         % f)
    coef = 1.0 if suivi_confort else 0.8
    s = _surface(surface_habitable, "surface_habitable", f)
    fs = tranche(s, d["surface"], "surface_habitable", f)
    n = _entier(nombre_appartements, "nombre_appartements", f)
    if t == "maison" and n != 1:
        raise ValueError("%s : la multiplication par N ne concerne que les "
                         "appartements." % f)
    par_logement = d["montant"][z] * coef * fs + d["fixe"]
    return {"kWh_cumac": par_logement * n, "zone": z, "type_logement": t,
            "coefficient_suivi_confort": coef, "facteur_surface": fs,
            "part_fixe_kWh_cumac": d["fixe"], "nombre_appartements": n}


# ---------------------------------------------------------------------------
# BAR-SE : services
# ---------------------------------------------------------------------------

_V_SE_104 = ("A19-1",)


def BAR_SE_104(nombre_appartements=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-SE-104 — Réglage des organes d'équilibrage d'une installation de
    chauffage à eau chaude.

    Version codée : vA19-1 (seule). Source : PDF vA19-1, section 5.
    Formule : montant par appartement (H1 9 800 ; H2 8 000 ; H3 5 300)
    x N, nombre d'appartements.
    Non vérifié : écart de température < 2 °C après équilibrage, documents.
    """
    f = "BAR-SE-104"
    _version(f, version_fiche, _V_SE_104)
    return _zone_par_unite(f, {"H1": 9800, "H2": 8000, "H3": 5300},
                           zone, departement, nombre_appartements,
                           "nombre_appartements", entier=True)


_V_SE_105 = ("A28-1",)
#: Durée de la garantie (ans) -> montant par appartement H1 / H2 / H3.
_SE_105 = {2: (2400, 2000, 1500), 3: (3500, 2900, 2200),
           4: (4600, 3800, 2800), 5: (5600, 4700, 3400),
           6: (6600, 5500, 4100), 7: (7600, 6300, 4700),
           8: (8500, 7100, 5200), 9: (9400, 7800, 5800),
           10: (10200, 8500, 6300)}


def BAR_SE_105(duree_garantie=None, nombre_appartements=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-SE-105 — Contrat de Performance Énergétique Services.

    Version codée : vA28-1 (seule). Source : PDF vA28-1, section 5.
    Formule : montant unitaire par appartement (selon la durée de la
    garantie, en années entières 2 à 9 ou « 10 ou plus », et la zone)
    x nombre d'appartements. Une durée non entière ou < 2 ans est hors
    tableau (ValueError) : la fiche n'interpole pas.
    Non vérifié : conditions de la section 3 (garantie de résultat...).
    """
    f = "BAR-SE-105"
    _version(f, version_fiche, _V_SE_105)
    d = _entier(duree_garantie, "duree_garantie", f, minimum=2)
    ligne = _SE_105[min(d, 10)]
    z = zone_climatique(zone, departement)
    unitaire = ligne[("H1", "H2", "H3").index(z)]
    n = _entier(nombre_appartements, "nombre_appartements", f)
    return {"kWh_cumac": unitaire * n, "zone": z, "duree_garantie": d,
            "montant_unitaire_kWh_cumac": unitaire,
            "nombre_appartements": n}


_V_SE_106 = ("A32-1",)
_SE_106 = {
    "maison": {"H1": (400, 620, 90), "H2": (340, 510, 90),
               "H3": (250, 380, 90)},
    "appartement": {"H1": (160, 340, 60), "H2": (140, 290, 60),
                    "H3": (110, 220, 60)},
}
_SE_106_USAGES = {"chauffage_electrique": 0, "chauffage_gaz": 1,
                  "electricite_specifique": 2}
#: Combinaisons admises par le NB de la section 5.
_SE_106_COMBINAISONS = (
    frozenset({"chauffage_electrique", "electricite_specifique"}),
    frozenset({"chauffage_gaz", "electricite_specifique"}),
    frozenset({"electricite_specifique"}),
)


def BAR_SE_106(type_logement=None, usages=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-SE-106 — Service de suivi des consommations d'énergie.

    Version codée : vA32-1 (seule). Source : PDF vA32-1, section 5.
    Formule : somme des montants des usages suivis, selon le type de
    logement et la zone. `usages` : itérable parmi 'chauffage_electrique',
    'chauffage_gaz', 'electricite_specifique'. Le NB de la section 5 admet
    trois combinaisons seulement : chauffage électrique + électricité
    spécifique ; chauffage gaz + électricité spécifique ; électricité
    spécifique seule. Toute autre combinaison lève ValueError (la fiche ne
    l'écrit pas ; ÉCART POSSIBLE : la section 3 admet un service par
    énergie lorsque les fournisseurs diffèrent, sans dire quel montant
    retenir pour un suivi du seul gaz).
    Non vérifié : fonctionnalités du service (section 3).
    """
    f = "BAR-SE-106"
    _version(f, version_fiche, _V_SE_106)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    z = zone_climatique(zone, departement)
    if usages is None or isinstance(usages, str):
        raise ValueError("%s : usages doit être une liste d'usages." % f)
    u = frozenset(_libelle(x, {k: k for k in _SE_106_USAGES}, "usages", f)
                  for x in usages)
    if u not in _SE_106_COMBINAISONS:
        raise ValueError("%s : combinaison d'usages %s non prévue par le NB "
                         "de la section 5." % (f, sorted(u)))
    ligne = _SE_106[t][z]
    total = sum(ligne[_SE_106_USAGES[x]] for x in u)
    return {"kWh_cumac": float(total), "zone": z, "type_logement": t,
            "usages": sorted(u)}


_V_SE_107 = ("A37-1",)


def BAR_SE_107(nombre_logements=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-SE-107 — Abaissement de la température de retour vers un réseau
    de chaleur.

    Version codée : vA37-1 (seule). Source : PDF vA37-1, section 5.
    Formule : montant par appartement (H1 13 000 ; H2 10 900 ; H3 8 500)
    x N, nombre de logements.
    Non vérifié : étude préalable, attestation (section 3).
    """
    f = "BAR-SE-107"
    _version(f, version_fiche, _V_SE_107)
    return _zone_par_unite(f, {"H1": 13000, "H2": 10900, "H3": 8500},
                           zone, departement, nombre_logements,
                           "nombre_logements", entier=True)


_V_SE_108 = ("A65-2", "A71-3")
#: Forfait par logement selon la version.
_SE_108 = {
    "A65-2": {"maison": {"H1": 22300, "H2": 18600, "H3": 13300},
              "appartement": {"H1": 12200, "H2": 10200, "H3": 7300}},
    "A71-3": {"maison": {"H1": 23600, "H2": 19700, "H3": 14100},
              "appartement": {"H1": 12200, "H2": 10200, "H3": 7300}},
}


def BAR_SE_108(type_logement=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-SE-108 — Désembouage d'un réseau hydraulique individuel de
    chauffage en France métropolitaine.

    Versions codées : vA65-2 et vA71-3. Sources : PDF vA65-2 et PDF
    vA71-3, section 5 (tableaux relus sur l'image).
    Formule : forfait par logement.
    vA71-3 : maison H1 23 600 ; H2 19 700 ; H3 14 100 ; appartement
    H1 12 200 ; H2 10 200 ; H3 7 300.
    vA65-2 : maison H1 22 300 ; H2 18 600 ; H3 13 300 ; appartement
    inchangé.
    Non vérifié : puissance <= 70 kW, exclusion des boucles chauffées par
    PAC, étapes du désembouage, qualification.
    """
    f = "BAR-SE-108"
    v = _version(f, version_fiche, _V_SE_108)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    r = _par_zone(f, _SE_108[v][t], zone, departement)
    r.update(type_logement=t, version_fiche=v)
    return r


# ---------------------------------------------------------------------------
# BAR-TH : thermique
# ---------------------------------------------------------------------------

#: vA62-2 : section 5 reformulée, coefficients identiques (vérifié sur
#: l'image) — seule la césure de l'en-tête « Zone climatique » change.
_V_TH_101 = ("A62-2", "A78-3")


def BAR_TH_101(zone=None, departement=None, version_fiche=None):
    """BAR-TH-101 — Chauffe-eau solaire individuel (France métropolitaine).

    Versions codées : vA62-2 et vA78-3. Source : PDF vA78-3, section 5 ;
    tableau identique dans le PDF vA62-2 (relu sur l'image).
    Formule : forfait selon la zone (H1 18 500 ; H2 21 000 ; H3 24 200).
    Non vérifié : surface de capteurs >= 2 m², efficacité pour le chauffage
    de l'eau, classe du ballon, certification, non-cumul.
    """
    f = "BAR-TH-101"
    _version(f, version_fiche, _V_TH_101)
    return _par_zone(f, {"H1": 18500, "H2": 21000, "H3": 24200},
                     zone, departement)


_V_TH_102 = ("A17-1",)


def BAR_TH_102(besoin_annuel=None, taux_couverture=None,
               production_solaire_utile=None, version_fiche=None):
    """BAR-TH-102 — Chauffe-eau solaire collectif (France métropolitaine).

    Version codée : vA17-1 (seule). Source : PDF vA17-1, section 5.
    Formule : B x T x 0,196, avec B besoin annuel d'ECS à produire par
    l'énergie solaire (kWh/an) et T taux de couverture EXPRIMÉ EN %
    (T = PES/B x 100, PES production solaire utile en kWh/an). Le résultat
    vaut donc PES x 19,6.
    Fournir `taux_couverture` (%) ou `production_solaire_utile` (kWh/an) ;
    si les deux sont donnés, ils doivent concorder. Un `taux_couverture` <= 1
    sans PES lève ValueError (0,5 saisi pour 50 %).
    Non vérifié : étude de dimensionnement, certification des capteurs.
    """
    f = "BAR-TH-102"
    _version(f, version_fiche, _V_TH_102)
    b = _surface(besoin_annuel, "besoin_annuel", f)
    t = None
    if production_solaire_utile is not None:
        pes = positif(production_solaire_utile, "production_solaire_utile", f)
        t = pes / b * 100.0
    if taux_couverture is not None:
        tc = positif(taux_couverture, "taux_couverture", f)
        if t is not None and abs(tc - t) > 1e-6 * max(1.0, t):
            raise ValueError("%s : taux_couverture = %r incohérent avec "
                             "PES/B x 100 = %r." % (f, tc, t))
        if t is None and tc <= 1:
            raise ValueError("%s : taux_couverture = %r est attendu en %% (50 "
                             "pour 50 %%), pas en fraction."
                             % (f, taux_couverture))
        t = tc
    if t is None:
        raise ValueError("%s : fournir taux_couverture (%%) ou "
                         "production_solaire_utile (kWh/an)." % f)
    if t > 100:
        raise ValueError("%s : taux de couverture %r %% > 100 %%." % (f, t))
    return {"kWh_cumac": b * t * 0.196, "besoin_annuel": b,
            "taux_couverture": t}


_V_TH_110 = ("A16-1",)
_TH_110 = {"H1": (1700, 1100, 1000), "H2": (1400, 880, 850),
           "H3": (910, 590, 560)}
_COL_3_LOGEMENTS = {"maison": 0, "appartement_chauffage_individuel": 1,
                    "appartement_chauffage_collectif": 2}


def BAR_TH_110(nombre_radiateurs=None, type_logement=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-110 — Radiateur basse température pour un chauffage central.

    Version codée : vA16-1 (seule). Source : PDF vA16-1, section 5.
    Formule : montant par radiateur (zone x type de logement : maison
    individuelle / appartement avec chauffage individuel / appartement avec
    chauffage collectif) x N radiateurs.
    H1 1 700 / 1 100 / 1 000 ; H2 1 400 / 880 / 850 ; H3 910 / 590 / 560.
    Non vérifié : DTnom <= 40 K (EN 442).
    """
    f = "BAR-TH-110"
    _version(f, version_fiche, _V_TH_110)
    t = _libelle(type_logement, _TROIS_LOGEMENTS, "type_logement", f)
    z = zone_climatique(zone, departement)
    unitaire = _TH_110[z][_COL_3_LOGEMENTS[t]]
    n = _entier(nombre_radiateurs, "nombre_radiateurs", f)
    return {"kWh_cumac": unitaire * n, "zone": z, "type_logement": t,
            "montant_unitaire_kWh_cumac": unitaire, "nombre_radiateurs": n}


_V_TH_111 = ("A17-1",)
_ENERGIE_ELEC_COMB = {"electricite": "electricite", "electrique":
                      "electricite", "combustible": "combustible"}


def BAR_TH_111(surface_habitable=None, energie_chauffage=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-111 — Régulation par sonde de température extérieure.

    Version codée : vA17-1 (seule). Source : PDF vA17-1, section 5.
    Formule : montant (zone x énergie de chauffage : électricité /
    combustible ; H1 2 200 / 3 300 ; H2 1 800 / 2 700 ; H3 1 200 / 1 800)
    x facteur correctif de surface habitable (0,3 / 0,5 / 0,6 / 0,7 / 1 /
    1,1 / 1,6).
    Non vérifié : maison individuelle existante, boucle à eau chaude.
    """
    f = "BAR-TH-111"
    _version(f, version_fiche, _V_TH_111)
    e = _libelle(energie_chauffage, _ENERGIE_ELEC_COMB, "energie_chauffage", f)
    z = zone_climatique(zone, departement)
    montant = {"H1": (2200, 3300), "H2": (1800, 2700),
               "H3": (1200, 1800)}[z][0 if e == "electricite" else 1]
    s = _surface(surface_habitable, "surface_habitable", f)
    fs = tranche(s, _S_MAISON_7, "surface_habitable", f)
    return {"kWh_cumac": montant * fs, "zone": z, "energie_chauffage": e,
            "montant_kWh_cumac": montant, "facteur_surface": fs}


_V_TH_112 = ("A35-2", "A46-3")


def BAR_TH_112(etas=None, zone=None, departement=None, version_fiche=None):
    """BAR-TH-112 — Appareil indépendant de chauffage au bois.

    Versions codées : vA35-2 et vA46-3. Sources : PDF vA35-2 et PDF
    vA46-3, section 5 (tableaux relus sur l'image).
    vA46-3 : forfait selon Etas (%) et la zone :
    66 <= Etas < 72 : H1 9 400 ; H2 7 700 ; H3 5 100 ;
    72 <= Etas < 80 : H1 23 500 ; H2 19 300 ; H3 12 800 ;
    Etas >= 80 : H1 35 300 ; H2 28 900 ; H3 19 200. Etas < 66 : hors tableau.
    vA35-2 : forfait selon la zone seule (H1 38 200 ; H2 31 300 ;
    H3 20 900) ; Etas n'intervient pas dans le montant (ignoré s'il est
    fourni).
    Non vérifié : seuil 80 % pour les granulés, émissions de polluants,
    exigences de performance de la section 3 de vA35-2.
    """
    f = "BAR-TH-112"
    v = _version(f, version_fiche, _V_TH_112)
    if v == "A35-2":
        r = _par_zone(f, {"H1": 38200, "H2": 31300, "H3": 20900},
                      zone, departement)
        r["version_fiche"] = v
        return r
    e = _pourcent(etas, "etas", f)
    ligne = tranche(e, ((66, 72, {"H1": 9400, "H2": 7700, "H3": 5100}),
                        (72, 80, {"H1": 23500, "H2": 19300, "H3": 12800}),
                        (80, None, {"H1": 35300, "H2": 28900, "H3": 19200})),
                    "etas", f)
    r = _par_zone(f, ligne, zone, departement)
    r["etas"] = e
    return r


_V_TH_113 = ("A79-4",)


def BAR_TH_113(zone=None, departement=None, version_fiche=None):
    """BAR-TH-113 — Chaudière biomasse individuelle.

    Version codée : vA79-4 (seule). Source : PDF vA79-4, section 5.
    Formule : forfait selon la zone (H1 41 300 ; H2 33 800 ; H3 26 300).
    Non vérifié : puissance <= 70 kW, ηs, émissions, régulateur, silo ou
    ballon tampon, non-cumul avec BAR-TH-143.
    """
    f = "BAR-TH-113"
    _version(f, version_fiche, _V_TH_113)
    return _par_zone(f, {"H1": 41300, "H2": 33800, "H3": 26300},
                     zone, departement)


_V_TH_116 = ("A17-1",)
_TH_116 = {"H1": (300, 210, 280), "H2": (250, 170, 230),
           "H3": (160, 110, 150)}


def BAR_TH_116(surface=None, type_logement=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-116 — Plancher chauffant hydraulique à basse température.

    Version codée : vA17-1 (seule). Source : PDF vA17-1, section 5.
    Formule : montant par m² chauffé par le plancher (zone x type : maison /
    appartement chauffage individuel / appartement chauffage collectif ;
    H1 300 / 210 / 280 ; H2 250 / 170 / 230 ; H3 160 / 110 / 150) x S (m²).
    Non vérifié : eau <= 40 °C, régulation.
    """
    f = "BAR-TH-116"
    _version(f, version_fiche, _V_TH_116)
    t = _libelle(type_logement, _TROIS_LOGEMENTS, "type_logement", f)
    z = zone_climatique(zone, departement)
    unitaire = _TH_116[z][_COL_3_LOGEMENTS[t]]
    s = _surface(surface, "surface", f)
    return {"kWh_cumac": unitaire * s, "zone": z, "type_logement": t,
            "montant_unitaire_kWh_cumac": unitaire, "surface": s}


_V_TH_117 = ("A14-1",)
_TH_117 = {"H1": (1700, 1200, 1600), "H2": (1400, 980, 1300),
           "H3": (930, 650, 890)}


def BAR_TH_117(nombre_robinets=None, type_logement=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-117 — Robinet thermostatique.

    Version codée : vA14-1 (seule). Source : PDF vA14-1, section 5.
    Formule : montant par robinet (zone x type : maison / appartement
    chauffage individuel / appartement chauffage collectif ;
    H1 1 700 / 1 200 / 1 600 ; H2 1 400 / 980 / 1 300 ; H3 930 / 650 / 890)
    x N robinets.
    Non vérifié : radiateurs existants sur chauffage central à combustible.
    """
    f = "BAR-TH-117"
    _version(f, version_fiche, _V_TH_117)
    t = _libelle(type_logement, _TROIS_LOGEMENTS, "type_logement", f)
    z = zone_climatique(zone, departement)
    unitaire = _TH_117[z][_COL_3_LOGEMENTS[t]]
    n = _entier(nombre_robinets, "nombre_robinets", f)
    return {"kWh_cumac": unitaire * n, "zone": z, "type_logement": t,
            "montant_unitaire_kWh_cumac": unitaire, "nombre_robinets": n}


_V_TH_122 = ("A15-1",)


def BAR_TH_122(nombre_appartements=None, puissance_chaudieres_equipees=None,
               puissance_chaufferie=None, avec_bar_th_150=False,
               puissance_pac=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-TH-122 — Récupérateur de chaleur à condensation.

    Version codée : vA15-1 (seule). Source : PDF vA15-1, section 5.
    Formule : montant par appartement (H1 16 300 ; H2 14 000 ; H3 10 200)
    x N x R.
    R, rénovation relevant de BAR-TH-122 seule : si la puissance des
    chaudières nouvellement équipées est strictement inférieure au tiers
    de la puissance de la chaufferie après travaux, R = ce rapport ;
    sinon R = 1.
    R, rénovation relevant de BAR-TH-122 et BAR-TH-150
    (`avec_bar_th_150=True`, `puissance_pac` requis) : si la puissance des
    PAC nouvellement installées est strictement inférieure à 40 % de celle
    de la chaufferie, R = puissance des chaudières / puissance de la
    chaufferie ; sinon la fiche écrit qu'aucun certificat n'est délivré
    (ValueError). La fiche dit « chaudière(s) installée(s) » dans ce cas ;
    on y prend `puissance_chaudieres_equipees`.
    Puissances en kW, hors équipements de secours (nota de la fiche).
    Non vérifié : appartements existants, chauffage collectif à
    combustible.
    """
    f = "BAR-TH-122"
    _version(f, version_fiche, _V_TH_122)
    z = zone_climatique(zone, departement)
    unitaire = {"H1": 16300, "H2": 14000, "H3": 10200}[z]
    n = _entier(nombre_appartements, "nombre_appartements", f)
    pc = positif(_requis(puissance_chaudieres_equipees,
                         "puissance_chaudieres_equipees", f),
                 "puissance_chaudieres_equipees", f)
    pt = positif(_requis(puissance_chaufferie, "puissance_chaufferie", f),
                 "puissance_chaufferie", f)
    if pc > pt:
        raise ValueError("%s : puissance des chaudières (%g kW) supérieure à "
                         "celle de la chaufferie (%g kW)." % (f, pc, pt))
    if not booleen(avec_bar_th_150, "avec_bar_th_150", f):
        r = pc / pt if pc < pt / 3.0 else 1.0
    else:
        pp = positif(_requis(puissance_pac, "puissance_pac", f),
                     "puissance_pac", f)
        if not pp < 0.4 * pt:
            raise ValueError("%s : PAC (BAR-TH-150) >= 40 %% de la chaufferie "
                             ": la fiche n'attribue aucun certificat." % f)
        r = pc / pt
    return {"kWh_cumac": unitaire * n * r, "zone": z,
            "montant_unitaire_kWh_cumac": unitaire,
            "nombre_appartements": n, "facteur_R": r}


_V_TH_123 = ("A54-2",)


def BAR_TH_123(nombre_appartements=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-TH-123 — Optimiseur de relance en chauffage collectif comprenant
    une fonction auto-adaptative.

    Version codée : vA54-2 (seule). Source : PDF vA54-2, section 5.
    Formule : montant par appartement (H1 6 400 ; H2 5 200 ; H3 3 500)
    x N appartements.
    Non vérifié : fonctions NF EN 12098-1, non-cumul avec BAR-TH-118.
    """
    f = "BAR-TH-123"
    _version(f, version_fiche, _V_TH_123)
    return _zone_par_unite(f, {"H1": 6400, "H2": 5200, "H3": 3500},
                           zone, departement, nombre_appartements,
                           "nombre_appartements", entier=True)


_V_TH_124 = ("A78-4",)
_TH_124 = {"guadeloupe": (5300, 2600), "martinique": (5300, 2600),
           "mayotte": (5300, 2600), "reunion": (4300, 2100),
           "guyane": (5400, 3000)}


def BAR_TH_124(surface=None, etat_logement=None, territoire=None,
               departement=None, version_fiche=None):
    """BAR-TH-124 — Chauffe-eau solaire individuel (France d'outre-mer).

    Version codée : vA78-4 (seule). Source : PDF vA78-4, section 5.
    Formule : montant par m² de capteur posé (territoire x logement
    existant / neuf : Guadeloupe, Martinique, Mayotte 5 300 / 2 600 ;
    Réunion 4 300 / 2 100 ; Guyane 5 400 / 3 000) x S, superficie hors
    tout des capteurs (m²).
    `territoire` ou `departement` (971, 972, 973, 974, 976).
    Non vérifié : plafond de 40 m² en collectif, efficacité, certification
    QB, résistance à l'arrachement, corrosion.
    """
    f = "BAR-TH-124"
    _version(f, version_fiche, _V_TH_124)
    t = _territoire_dom(territoire, departement, f)
    e = _libelle(etat_logement, _EXISTANT_NEUF, "etat_logement", f)
    unitaire = _TH_124[t][0 if e == "existant" else 1]
    s = _surface(surface, "surface", f)
    return {"kWh_cumac": unitaire * s, "territoire": t, "etat_logement": e,
            "montant_unitaire_kWh_cumac": unitaire, "surface": s}


_V_TH_125 = ("A54-5",)
_INSTALLATION = {"collective": "collective", "collectif": "collective",
                 "individuelle": "individuelle", "individuel": "individuelle"}


def BAR_TH_125(type_installation=None, type_ventilation="autoreglable",
               nombre_logements=None, surface_habitable=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-125 — Système de ventilation double flux autoréglable ou
    modulé à haute performance (France métropolitaine).

    Version codée : vA54-5 (seule). Source : PDF vA54-5, section 5.
    Formules :
    * autoréglable, installation collective : par logement (H1 23 000 ;
      H2 18 800 ; H3 12 500) x N logements ;
    * autoréglable, installation individuelle : H1 39 700 ; H2 32 500 ;
      H3 21 600, x facteur de surface habitable (0,3 ... 1,6) ;
    * modulée, installation individuelle : H1 42 000 ; H2 34 400 ;
      H3 22 900, x facteur de surface habitable.
    La fiche ne prévoit pas de ventilation modulée collective (ValueError).
    `type_ventilation` : 'autoreglable' ou 'modulee'.
    Non vérifié : classe énergétique, rapport de température, puissance
    absorbée, avis technique.
    """
    f = "BAR-TH-125"
    _version(f, version_fiche, _V_TH_125)
    inst = _libelle(type_installation, _INSTALLATION, "type_installation", f)
    vent = _libelle(type_ventilation, {"autoreglable": "autoreglable",
                                       "modulee": "modulee",
                                       "module": "modulee"},
                    "type_ventilation", f)
    z = zone_climatique(zone, departement)
    if inst == "collective":
        if vent != "autoreglable":
            raise ValueError("%s : la fiche ne prévoit la ventilation modulée "
                             "qu'en installation individuelle." % f)
        r = _zone_par_unite(f, {"H1": 23000, "H2": 18800, "H3": 12500},
                            z, None, nombre_logements, "nombre_logements",
                            entier=True)
    else:
        montant = ({"H1": 39700, "H2": 32500, "H3": 21600} if
                   vent == "autoreglable" else
                   {"H1": 42000, "H2": 34400, "H3": 22900})[z]
        s = _surface(surface_habitable, "surface_habitable", f)
        fs = tranche(s, _S_MAISON_7, "surface_habitable", f)
        r = {"kWh_cumac": montant * fs, "zone": z,
             "montant_kWh_cumac": montant, "facteur_surface": fs}
    r.update(type_installation=inst, type_ventilation=vent)
    return r


_V_TH_127 = ("A58-6",)
_TH_127_R = {
    ("collective", "A", "basse_consommation"): 0.96,
    ("collective", "A", "standard"): 0.91,
    ("collective", "A", "basse_pression"): 0.76,
    ("collective", "B", "basse_consommation"): 1.0,
    ("collective", "B", "standard"): 0.95,
    ("collective", "B", "basse_pression"): 0.78,
    ("individuelle", "A", "basse_consommation"): 0.9,
    ("individuelle", "B", "basse_consommation"): 1.0,
}
_CAISSON = {"basse_consommation": "basse_consommation",
            "standard": "standard", "basse_pression": "basse_pression"}


def BAR_TH_127(type_installation=None, type_systeme=None, caisson=None,
               nombre_logements=None, surface_habitable=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-127 — Ventilation mécanique simple flux hygroréglable
    (France métropolitaine).

    Version codée : vA58-6 (seule). Source : PDF vA58-6, section 5.
    Formules :
    * collective : par logement (H1 21 800 ; H2 17 800 ; H3 11 900) x N x R ;
    * individuelle : H1 31 600 ; H2 25 900 ; H3 17 200, x facteur de
      surface habitable (0,3 ... 1,6) x R.
    R (type A / B ; caisson basse consommation / standard / basse
    pression) : collective A 0,96 / 0,91 / 0,76, B 1 / 0,95 / 0,78 ;
    individuelle A 0,9, B 1, autres caissons « non applicable » (ValueError).
    Non vérifié : puissance absorbée pondérée qui définit la catégorie du
    caisson, avis technique.
    """
    f = "BAR-TH-127"
    _version(f, version_fiche, _V_TH_127)
    inst = _libelle(type_installation, _INSTALLATION, "type_installation", f)
    ts = str(_requis(type_systeme, "type_systeme", f)).strip().upper()
    ts = choisir({"A": "A", "B": "B"}, ts, "type_systeme", f)
    c = _libelle(caisson, _CAISSON, "caisson", f)
    if (inst, ts, c) not in _TH_127_R:
        raise ValueError("%s : caisson %r « non applicable » en installation "
                         "individuelle." % (f, c))
    r_fact = _TH_127_R[(inst, ts, c)]
    z = zone_climatique(zone, departement)
    if inst == "collective":
        unitaire = {"H1": 21800, "H2": 17800, "H3": 11900}[z]
        n = _entier(nombre_logements, "nombre_logements", f)
        res = {"kWh_cumac": unitaire * n * r_fact,
               "montant_unitaire_kWh_cumac": unitaire,
               "nombre_logements": n}
    else:
        montant = {"H1": 31600, "H2": 25900, "H3": 17200}[z]
        s = _surface(surface_habitable, "surface_habitable", f)
        fs = tranche(s, _S_MAISON_7, "surface_habitable", f)
        res = {"kWh_cumac": montant * fs * r_fact, "montant_kWh_cumac": montant,
               "facteur_surface": fs}
    res.update(zone=z, type_installation=inst, type_systeme=ts, caisson=c,
               facteur_R=r_fact)
    return res


_V_TH_129 = ("A27-3",)


def BAR_TH_129(type_logement=None, scop=None, surface_chauffee=None,
               zone=None, departement=None, version_fiche=None):
    """BAR-TH-129 — Pompe à chaleur de type air/air.

    Version codée : vA27-3 (seule). Source : PDF vA27-3, section 5.
    Formules :
    * appartement (3,9 <= SCOP) : H1 21 300 ; H2 17 400 ; H3 11 600, x
      facteur 0,5 / 0,7 / 1 / 1,2 / 1,5 / 1,9 / 2,5 ;
    * maison : 3,9 <= SCOP < 4,3 : H1 77 900 ; H2 63 700 ; H3 42 500 ;
      4,3 <= SCOP : H1 80 200 ; H2 65 600 ; H3 43 700 ; x facteur 0,3 /
      0,5 / 0,6 / 0,7 / 1 / 1,1 / 1,6.
    S : surface exclusivement chauffée par la PAC (m²). SCOP < 3,9 : hors
    tableau.
    Non vérifié : puissance <= 12 kW.
    """
    f = "BAR-TH-129"
    _version(f, version_fiche, _V_TH_129)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    sc = float(_requis(scop, "scop", f))
    z = zone_climatique(zone, departement)
    if t == "appartement":
        tranche(sc, ((3.9, None, 0),), "scop", f)
        montant = {"H1": 21300, "H2": 17400, "H3": 11600}[z]
        bornes = _S_APPART_7
    else:
        ligne = tranche(sc, ((3.9, 4.3, {"H1": 77900, "H2": 63700,
                                         "H3": 42500}),
                             (4.3, None, {"H1": 80200, "H2": 65600,
                                          "H3": 43700})), "scop", f)
        montant = ligne[z]
        bornes = _S_MAISON_7
    s = _surface(surface_chauffee, "surface_chauffee", f)
    fs = tranche(s, bornes, "surface_chauffee", f)
    return {"kWh_cumac": montant * fs, "zone": z, "type_logement": t,
            "scop": sc, "montant_kWh_cumac": montant, "facteur_surface": fs}


_V_TH_130 = ("A58-3",)
_MODE_EC = {"electrique": "electrique", "electricite": "electrique",
            "combustible": "combustible", "hybride": "hybride"}


def BAR_TH_130(cef=None, sref=None, cep_max=None, mode_chauffage=None,
               mode_ecs=None, cef_max=None, version_fiche=None):
    """BAR-TH-130 — Surperformance énergétique pour un bâtiment neuf
    (France métropolitaine).

    Version codée : vA58-3 (seule). Source : PDF vA58-3, section 5.
    Formule : (Cefmax - Cef) x Sref x 17,984 (Cef, Cefmax en kWh/m².an,
    Sref en m²). Cefmax est calculé depuis Cepmax (sans déduction de la
    production d'électricité) :
    * chauffage et ECS électriques : Cepmax / 2,3 ;
    * chauffage et ECS combustibles : Cepmax x 0,90 + Cepmax x 0,1 / 2,3 ;
    * chauffage combustible, ECS électrique :
      Cepmax x 0,65 + Cepmax x 0,25 / 2,3 + Cepmax x 0,1 / 2,3 ;
    * chauffage électrique, ECS combustible :
      Cepmax x 0,3 / 2,3 + Cepmax x 0,6 + Cepmax x 0,1 / 2,3.
    Module hybride : la fiche renvoie à la partie 16.4 de l'annexe III de
    l'arrêté du 4 août 2021 (non reproduite) ; il faut alors fournir
    `cef_max` calculé selon cet arrêté, sinon ValueError. `cef_max` fourni
    remplace toujours le calcul (il est rendu tel quel).
    Cefmax <= Cef : pas de surperformance (ValueError).
    Non vérifié : Bbio < 0,9 Bbiomax, Icénergie < Icénergie_max.
    """
    f = "BAR-TH-130"
    _version(f, version_fiche, _V_TH_130)
    c = float(_requis(cef, "cef", f))
    s = _surface(sref, "sref", f)
    if cef_max is not None:
        cmax = float(cef_max)
        origine = "fourni"
    else:
        mc = _libelle(_requis(mode_chauffage, "mode_chauffage", f), _MODE_EC,
                      "mode_chauffage", f)
        me = _libelle(_requis(mode_ecs, "mode_ecs", f), _MODE_EC,
                      "mode_ecs", f)
        if "hybride" in (mc, me):
            raise ValueError("%s : module hybride — la quote-part se calcule "
                             "selon l'arrêté du 4 août 2021 (annexe III, "
                             "§16.4), non reproduit dans la fiche ; fournir "
                             "cef_max." % f)
        cp = positif(_requis(cep_max, "cep_max", f), "cep_max", f)
        if (mc, me) == ("electrique", "electrique"):
            cmax = cp / 2.3
        elif (mc, me) == ("combustible", "combustible"):
            cmax = cp * 0.90 + cp * 0.1 / 2.3
        elif (mc, me) == ("combustible", "electrique"):
            cmax = cp * 0.65 + cp * 0.25 / 2.3 + cp * 0.1 / 2.3
        else:
            cmax = cp * 0.3 / 2.3 + cp * 0.6 + cp * 0.1 / 2.3
        origine = "calcule_depuis_cep_max"
    if not cmax > c:
        raise ValueError("%s : Cefmax (%g) <= Cef (%g) : aucune "
                         "surperformance." % (f, cmax, c))
    return {"kWh_cumac": (cmax - c) * s * 17.984, "cef_max": cmax,
            "cef_max_origine": origine, "cef": c, "sref": s}


_V_TH_135 = ("A35-2",)
_APPOINT = {"individualise": "individualise", "cesci": "individualise",
            "centralise": "centralise", "cesc": "centralise"}


def BAR_TH_135(besoin_annuel=None, taux_couverture=None, type_appoint=None,
               etat_logement=None, territoire=None, departement=None,
               version_fiche=None):
    """BAR-TH-135 — Chauffe-eau solaire collectif (France d'outre-mer).

    Version codée : vA35-2 (seule). Source : PDF vA35-2, section 5.
    Formules (B besoin annuel d'ECS à produire par le solaire, kWh/an ;
    T taux de couverture en %, 50 < T <= 100, pris égal à 90 dès que
    T >= 90) :
    * logement existant, toutes zones : 0,148 x B x T (appoint
      individualisé) ; 0,086 x B x T (appoint centralisé) ;
    * logement neuf ou partie nouvelle : Guyane 0,148 (ou 0,086) x B x
      (T - 44) ; Réunion, Mayotte, Martinique, Guadeloupe 0,148 (ou 0,086)
      x B x (T - 50).
    Non vérifié : étude de dimensionnement, efficacité, certification QB.
    """
    f = "BAR-TH-135"
    _version(f, version_fiche, _V_TH_135)
    b = _surface(besoin_annuel, "besoin_annuel", f)
    t_brut = float(_requis(taux_couverture, "taux_couverture", f))
    tranche(t_brut, ((50, 100, 0, "(]"),), "taux_couverture", f)
    t = 90.0 if t_brut >= 90 else t_brut
    a = _libelle(type_appoint, _APPOINT, "type_appoint", f)
    k = 0.148 if a == "individualise" else 0.086
    e = _libelle(etat_logement, _EXISTANT_NEUF, "etat_logement", f)
    res = {"besoin_annuel": b, "taux_couverture_retenu": t,
           "type_appoint": a, "etat_logement": e, "coefficient": k}
    if e == "existant":
        res["kWh_cumac"] = k * b * t
    else:
        terr = _territoire_dom(territoire, departement, f)
        deduction = 44 if terr == "guyane" else 50
        res.update(kWh_cumac=k * b * (t - deduction), territoire=terr,
                   deduction_taux=deduction)
    return res


_V_TH_137 = ("A35-2", "A45-3", "A79-4")
#: Facteur correctif « surface habitable » des maisons selon la version.
#: vA35-2 et vA45-3 (tableaux identiques, relus sur l'image) : 5 tranches.
_TH_137_S_ANCIEN = ((None, 70, 0.5), (70, 90, 0.7), (90, 110, 1.0),
                    (110, 130, 1.1, "[]"), (130, None, 1.6, "()"))
_TH_137_S = {"A35-2": _TH_137_S_ANCIEN, "A45-3": _TH_137_S_ANCIEN,
             "A79-4": ((None, 70, 0.5), (70, 90, 0.7), (90, None, 1.0))}


def BAR_TH_137(type_logement=None, nombre_appartements=None,
               surface_habitable=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-TH-137 — Raccordement d'un bâtiment résidentiel à un réseau de
    chaleur.

    Versions codées : vA35-2, vA45-3 et vA79-4. Sources : PDF de chaque
    version, section 5 (tableaux relus sur l'image).
    Formules :
    * logement collectif : par appartement (H1 47 700 ; H2 39 500 ;
      H3 30 800) x N appartements raccordés (identique partout) ;
    * maison individuelle : H1 48 300 ; H2 40 200 ; H3 29 600, x facteur
      vA79-4 : 0,5 (S < 70) ; 0,7 (70 <= S < 90) ; 1 (90 <= S) ;
      vA35-2 et vA45-3 : 0,5 (S < 70) ; 0,7 (70 <= S < 90) ;
      1 (90 <= S < 110) ; 1,1 (110 <= S <= 130) ; 1,6 (S > 130).
    Non vérifié : absence de raccordement dans les cinq ans précédents.
    """
    f = "BAR-TH-137"
    v = _version(f, version_fiche, _V_TH_137)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    z = zone_climatique(zone, departement)
    if t == "appartement":
        r = _zone_par_unite(f, {"H1": 47700, "H2": 39500, "H3": 30800},
                            z, None, nombre_appartements,
                            "nombre_appartements", entier=True)
    else:
        montant = {"H1": 48300, "H2": 40200, "H3": 29600}[z]
        s = _surface(surface_habitable, "surface_habitable", f)
        fs = tranche(s, _TH_137_S[v], "surface_habitable", f)
        r = {"kWh_cumac": montant * fs, "zone": z,
             "montant_kWh_cumac": montant, "facteur_surface": fs}
    r.update(type_logement=t, version_fiche=v)
    return r


_V_TH_139 = ("A23-2",)


def BAR_TH_139(puissance_nominale=None, version_fiche=None):
    """BAR-TH-139 — Système de variation électronique de vitesse sur une
    pompe.

    Version codée : vA23-2 (seule). Source : PDF vA23-2, section 5.
    Formule : 14 600 kWh cumac/kW x P, puissance nominale du moteur de la
    pompe (kW ; somme des moteurs équipés s'il y en a plusieurs).
    Non vérifié : P <= 630 kW, exclusion des moteurs IE2 et des circulateurs
    à rotor noyé.
    """
    f = "BAR-TH-139"
    _version(f, version_fiche, _V_TH_139)
    p = _surface(puissance_nominale, "puissance_nominale", f)
    return {"kWh_cumac": 14600 * p, "puissance_nominale": p}


_V_TH_141 = ("A71-2",)
#: Puissance frigorifique (kW) -> montants classe A / A+ / A++ / A+++.
_TH_141 = {2.05: (1300, 2500, 3400, 6300), 2.64: (1600, 2900, 4000, 7400)}
_TH_141_BTU = {7000: 2.05, 9000: 2.64}
_CLASSES_141 = ("A", "A+", "A++", "A+++")


def BAR_TH_141(puissance_frigorifique=None, puissance_btu=None, seer=None,
               classe=None, nombre_climatiseurs=1, version_fiche=None):
    """BAR-TH-141 — Climatiseur performant (France d'outre-mer).

    Version codée : vA71-2 (seule). Source : PDF vA71-2, section 5.
    Formule : montant par climatiseur (appartement) selon la puissance
    frigorifique et la classe, x nombre de climatiseurs identiques :
    2,05 kW (7 000 BTU/h) : A 1 300 ; A+ 2 500 ; A++ 3 400 ; A+++ 6 300 ;
    2,64 kW (9 000 BTU/h) : A 1 600 ; A+ 2 900 ; A++ 4 000 ; A+++ 7 400.
    Classes par SEER : A 5,1-5,6 ; A+ 5,6-6,1 ; A++ 6,1-8,5 ; A+++ >= 8,5.
    La fiche ne donne que ces DEUX puissances : toute autre valeur lève
    ValueError (aucune interpolation ni rattachement n'est écrit).
    `puissance_frigorifique` (kW) et `puissance_btu` (BTU/h) donnés ensemble
    doivent désigner la même ligne, au centième de kW près : sinon ValueError.
    Non vérifié : appartement, dépose de l'ancien climatiseur.
    """
    f = "BAR-TH-141"
    _version(f, version_fiche, _V_TH_141)
    if puissance_btu is not None:
        pb = float(puissance_btu)
        p = choisir(_TH_141_BTU, int(pb) if pb == int(pb) else pb,
                    "puissance_btu", f)
        if (puissance_frigorifique is not None
                and abs(float(puissance_frigorifique) - p) > 0.01):
            raise ValueError(
                "%s : puissance_frigorifique = %r kW incohérente avec "
                "puissance_btu = %r BTU/h (%s kW)."
                % (f, puissance_frigorifique, puissance_btu, p))
    else:
        pf = float(_requis(puissance_frigorifique, "puissance_frigorifique",
                           f))
        p = next((k for k in _TH_141 if abs(k - pf) < 1e-9), pf)
        choisir(_TH_141, p, "puissance_frigorifique", f)
    c_seer = None
    if seer is not None:
        c_seer = tranche(float(seer), ((5.1, 5.6, "A"), (5.6, 6.1, "A+"),
                                       (6.1, 8.5, "A++"),
                                       (8.5, None, "A+++")), "seer", f)
    if classe is not None:
        c = choisir({k: k for k in _CLASSES_141},
                    str(classe).strip().upper(), "classe", f)
        if c_seer is not None and c_seer != c:
            raise ValueError("%s : classe %r incohérente avec SEER %r (%s)."
                             % (f, classe, seer, c_seer))
    elif c_seer is not None:
        c = c_seer
    else:
        raise ValueError("%s : fournir seer ou classe." % f)
    unitaire = _TH_141[p][_CLASSES_141.index(c)]
    n = _entier(nombre_climatiseurs, "nombre_climatiseurs", f)
    return {"kWh_cumac": unitaire * n, "puissance_frigorifique": p,
            "classe": c, "montant_unitaire_kWh_cumac": unitaire,
            "nombre_climatiseurs": n}


_V_TH_143 = ("A79-6",)


def BAR_TH_143(zone=None, departement=None, version_fiche=None):
    """BAR-TH-143 — Système solaire combiné (France métropolitaine).

    Version codée : vA79-6 (seule). Source : PDF vA79-6, section 5.
    Formule : forfait selon la zone (H1 134 800 ; H2 121 000 ; H3 100 500).
    Non vérifié : capteurs >= 8 m², productivité >= 600 W/m², stockage
    > 400 L, émetteurs basse température, non-cumul.
    """
    f = "BAR-TH-143"
    _version(f, version_fiche, _V_TH_143)
    return _par_zone(f, {"H1": 134800, "H2": 121000, "H3": 100500},
                     zone, departement)


_V_TH_148 = ("A15-2", "A78-4")


def BAR_TH_148(type_logement=None, version_fiche=None,
               engagement_avant_26_09_2017=None):
    """BAR-TH-148 — Chauffe-eau thermodynamique à accumulation.

    Versions codées : vA15-2 et vA78-4. Sources : PDF vA15-2 et PDF vA78-4,
    section 5 (tableaux relus sur l'image). Pas de zone climatique.
    vA78-4 : montant unitaire maison individuelle 14 700 ; appartement
    11 800.
    vA15-2 : DEUX tableaux selon la date d'engagement de l'opération :
    du 01/01/2015 au 25/09/2017 inclus : maison 21 100 ; appartement
    16 200 ; à partir du 26/09/2017 : maison 15 600 ; appartement 11 900.
    La date d'engagement n'étant pas transmise à la fonction par
    `calcul_CEE`, `engagement_avant_26_09_2017` (booléen : True si
    l'opération est engagée au plus tard le 25/09/2017) est REQUIS en
    vA15-2 ; il est ignoré en vA78-4.
    Non vérifié : efficacité pour le chauffage de l'eau (profils M, L, XL),
    non-cumul avec BAR-TH-171 / 172.
    """
    f = "BAR-TH-148"
    v = _version(f, version_fiche, _V_TH_148)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    if v == "A15-2":
        if engagement_avant_26_09_2017 is None:
            raise ValueError(
                "%s vA15-2 : engagement_avant_26_09_2017 requis (la fiche "
                "donne un tableau jusqu'au 25/09/2017 inclus et un autre à "
                "partir du 26/09/2017)." % f)
        if booleen(engagement_avant_26_09_2017,
                   "engagement_avant_26_09_2017", f):
            table = {"maison": 21100, "appartement": 16200}
        else:
            table = {"maison": 15600, "appartement": 11900}
    else:
        table = {"maison": 14700, "appartement": 11800}
    return {"kWh_cumac": float(table[t]), "type_logement": t,
            "version_fiche": v}


#: vA36-3 : section 5 reformulée, coefficients identiques (vérifié sur
#: l'image, PDF vA36-3 p. 2 : 17 700 / 14 500 / 9 700 ; R 0,98 / 0,93 /
#: 1 / 0,95) — seule la mise en page du tableau change.
_V_TH_155 = ("A36-3", "A40-4")
_TH_155_R = {("A", "basse_consommation"): 0.98, ("A", "standard"): 0.93,
             ("B", "basse_consommation"): 1.0, ("B", "standard"): 0.95}


def BAR_TH_155(nombre_appartements=None, type_systeme=None, extracteur=None,
               zone=None, departement=None, version_fiche=None):
    """BAR-TH-155 — Ventilation hybride hygroréglable (France
    métropolitaine).

    Versions codées : vA36-3 et vA40-4, section 5 aux coefficients
    identiques (PDF vA36-3 et vA40-4, relus sur l'image).
    Formule : par appartement (H1 17 700 ; H2 14 500 ; H3 9 700) x N x R ;
    R : type A extracteur basse consommation 0,98 / standard 0,93 ; type B
    1 / 0,95. `extracteur` : 'basse_consommation' ou 'standard'.
    Non vérifié : puissance spécifique qui classe l'extracteur, avis
    technique.
    """
    f = "BAR-TH-155"
    _version(f, version_fiche, _V_TH_155)
    ts = choisir({"A": "A", "B": "B"},
                 str(_requis(type_systeme, "type_systeme", f)).strip().upper(),
                 "type_systeme", f)
    ex = _libelle(extracteur, {"basse_consommation": "basse_consommation",
                               "standard": "standard"}, "extracteur", f)
    r_fact = _TH_155_R[(ts, ex)]
    res = _zone_par_unite(f, {"H1": 17700, "H2": 14500, "H3": 9700},
                          zone, departement, nombre_appartements,
                          "nombre_appartements", entier=True)
    res["kWh_cumac"] *= r_fact
    res.update(type_systeme=ts, extracteur=ex, facteur_R=r_fact)
    return res


_V_TH_158 = ("A35-2", "A73-3")
#: Version -> type de logement -> zone -> kWh cumac par émetteur.
_TH_158 = {
    # PDF vA35-2, p. 2, section 5 (relu sur l'image).
    "A35-2": {"maison": {"H1": 2100, "H2": 1700, "H3": 1100},
              "appartement": {"H1": 1100, "H2": 900, "H3": 600}},
    # PDF vA73-3, section 5.
    "A73-3": {"maison": {"H1": 1800, "H2": 1500, "H3": 1100},
              "appartement": {"H1": 1500, "H2": 1200, "H3": 900}},
}


def BAR_TH_158(nombre_emetteurs=None, type_logement=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-158 — Émetteur électrique à régulation électronique à
    fonctions avancées.

    Versions codées : vA35-2 et vA73-3 (sources : PDF de chaque version,
    section 5). Formule commune : montant par émetteur selon la zone et le
    type de logement x N émetteurs.
    * vA73-3 : maison / appartement H1 1 800 / 1 500 ; H2 1 500 / 1 200 ;
      H3 1 100 / 900 ;
    * vA35-2 (24/07/2020 - 31/10/2025) : maison / appartement H1 2 100 /
      1 100 ; H2 1 700 / 900 ; H3 1 100 / 600.
    Non vérifié : fonctions avancées, non-cumul avec BAR-TH-173.
    """
    f = "BAR-TH-158"
    v = _version(f, version_fiche, _V_TH_158)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    table = _TH_158[v][t]
    r = _zone_par_unite(f, table, zone, departement, nombre_emetteurs,
                        "nombre_emetteurs", entier=True)
    r.update(type_logement=t, version_fiche=v)
    return r


_V_TH_159 = ("A50-4",)
_ETAS_159 = ((111, 120, 0), (120, 130, 1), (130, 140, 2), (140, 150, 3),
             (150, 160, 4), (160, None, 5))
_TH_159 = {
    "appartement": {"H1": (39600, 48200, 55900, 62600, 68400, 73400),
                    "H2": (33900, 41300, 47900, 53600, 58600, 62900),
                    "H3": (25600, 31200, 36200, 40500, 44200, 47500)},
    "maison": {"H1": (74100, 90300, 104800, 117200, 128000, 137500),
               "H2": (62800, 76500, 88800, 99400, 108500, 116600),
               "H3": (45600, 55400, 64400, 72000, 78700, 84500)},
}
_S_TH_159_MAISON = ((None, 70, 0.5), (70, 90, 0.7), (90, 110, 1.0),
                    (110, 130, 1.1, "[]"), (130, None, 1.6, "()"))


def BAR_TH_159(type_logement=None, etas=None, surface_chauffee=None,
               zone=None, departement=None, version_fiche=None):
    """BAR-TH-159 — Pompe à chaleur hybride individuelle.

    Version codée : vA50-4 (seule). Source : PDF vA50-4, section 5.
    Formule : montant unitaire (logement x classe de ηs en % : 111-120,
    120-130, 130-140, 140-150, 150-160, >= 160 x zone) x facteur de surface
    chauffée par la PAC hybride.
    Appartement : facteurs 0,5 / 0,7 / 1 / 1,2 / 1,5 / 1,9 / 2,5 (S < 35 ...
    130 < S). Maison : 0,5 (S < 70) ; 0,7 (70-90) ; 1 (90-110) ;
    1,1 (110 <= S <= 130) ; 1,6 (130 < S).
    Non vérifié : taux de couverture >= 70 %, régulateur, note de
    dimensionnement.
    """
    f = "BAR-TH-159"
    _version(f, version_fiche, _V_TH_159)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    e = _pourcent(etas, "etas", f)
    col = tranche(e, _ETAS_159, "etas", f)
    z = zone_climatique(zone, departement)
    montant = _TH_159[t][z][col]
    s = _surface(surface_chauffee, "surface_chauffee", f)
    fs = tranche(s, _S_APPART_7 if t == "appartement" else _S_TH_159_MAISON,
                 "surface_chauffee", f)
    return {"kWh_cumac": montant * fs, "zone": z, "type_logement": t,
            "etas": e, "montant_kWh_cumac": montant, "facteur_surface": fs}


_V_TH_161 = ("A54-2", "A71-3")
#: vA54-2 seulement (PDF vA54-2 p. 3, relu sur l'image) : échangeur à
#: plaques isolé, zone -> (50 <= T <= 120 °C, T > 120 °C).
_TH_161_ECHANGEUR = {"H1": (77200, 88000), "H2": (73500, 83900),
                     "H3": (66900, 76300)}
#: Tableau des housses hors échangeur : IDENTIQUE en vA54-2 et vA71-3.
#: Classe de DN -> zone -> (50 <= T <= 120 °C, T > 120 °C).
_TH_161 = (
    {"H1": (11700, 12900), "H2": (10500, 11600), "H3": (8800, 9700)},
    {"H1": (25100, 27800), "H2": (22700, 25100), "H3": (18900, 20900)},
    {"H1": (40900, 45400), "H2": (37000, 41000), "H3": (30800, 34100)},
)


def BAR_TH_161(nombre_housses=None, diametre_nominal=None,
               temperature_fluide=None, zone=None, departement=None,
               type_point="housse", version_fiche=None):
    """BAR-TH-161 — Isolation de points singuliers d'un réseau.

    Versions codées : vA54-2 et vA71-3 (PDF de chaque version, section 5).
    `type_point` : 'housse' (point singulier hors échangeur, défaut) ou
    'echangeur_plaques'.
    * vA54-2 (01/10/2023 - 31/07/2025) : deux tableaux. Hors échangeur :
      celui de vA71-3 ci-dessous (identique). Échangeur à plaques : par
      échangeur isolé (zone ; 50 <= T <= 120 °C / T > 120 °C) H1 77 200 /
      88 000 ; H2 73 500 / 83 900 ; H3 66 900 / 76 300, x N échangeurs ;
      `diametre_nominal` n'y intervient pas.
    * vA71-3 : le tableau des échangeurs à plaques n'existe plus
      (`type_point='echangeur_plaques'` lève ValueError).
    Formule hors échangeur : montant par housse (classe de DN en mm : 20 <= DN <= 65 ;
    65 < DN <= 100 ; 100 < DN ; zone ; température du fluide :
    50 <= T <= 120 °C ou T > 120 °C) x N housses. DN < 20 ou T < 50 °C :
    hors tableau. Pour des housses de DN ou de températures différents,
    appeler la fonction par groupe homogène et sommer.
    Non vérifié : résistance thermique de l'isolant, contrôle par organisme
    d'inspection.
    """
    f = "BAR-TH-161"
    v = _version(f, version_fiche, _V_TH_161)
    tp = choisir({"housse": "housse", "echangeur_plaques":
                  "echangeur_plaques"}, _cle(type_point), "type_point", f)
    if tp == "echangeur_plaques":
        if v != "A54-2":
            raise ValueError("%s : l'échangeur à plaques n'est valorisé "
                             "que par la version A54-2 (version retenue : "
                             "%s)." % (f, v))
        tf = float(_requis(temperature_fluide, "temperature_fluide", f))
        j = tranche(tf, ((50, 120, 0, "[]"), (120, None, 1, "()")),
                    "temperature_fluide", f)
        r = _zone_par_unite(f, {z: m[j] for z, m in
                                _TH_161_ECHANGEUR.items()},
                            zone, departement, nombre_housses,
                            "nombre_housses", entier=True)
        r.update(type_point=tp, temperature_fluide=tf, version_fiche=v)
        return r
    dn = float(_requis(diametre_nominal, "diametre_nominal", f))
    i = tranche(dn, ((20, 65, 0, "[]"), (65, 100, 1, "(]"),
                     (100, None, 2, "()")), "diametre_nominal", f)
    tf = float(_requis(temperature_fluide, "temperature_fluide", f))
    j = tranche(tf, ((50, 120, 0, "[]"), (120, None, 1, "()")),
                "temperature_fluide", f)
    r = _zone_par_unite(f, {z: v[j] for z, v in _TH_161[i].items()},
                        zone, departement, nombre_housses, "nombre_housses",
                        entier=True)
    r.update(diametre_nominal=dn, temperature_fluide=tf, type_point=tp,
             version_fiche=v)
    return r


_V_TH_162 = ("A28-1",)


def BAR_TH_162(version_fiche=None):
    """BAR-TH-162 — Système énergétique comportant des capteurs solaires
    photovoltaïques et thermiques à circulation d'eau (France
    métropolitaine).

    Version codée : vA28-1 (seule). Source : PDF vA28-1, section 5.
    Formule : forfait de 20 900 kWh cumac (ni zone ni surface).
    Non vérifié : surface >= 6 m², productivité >= 500 W/m², certification.
    """
    f = "BAR-TH-162"
    _version(f, version_fiche, _V_TH_162)
    return {"kWh_cumac": 20900.0}


_V_TH_165 = ("A34-1",)


def BAR_TH_165(chaleur_nette_utile=None, puissance_nominale=None,
               version_fiche=None):
    """BAR-TH-165 — Chaudière biomasse collective.

    Version codée : vA34-1 (seule). Source : PDF vA34-1, section 5.
    Formule : Q x 4,8 si la puissance de la chaudière est <= 500 kW ;
    Q x 3,4 au-delà. Q : chaleur nette utile produite par la chaudière
    (kWh/an), issue de l'étude de dimensionnement. La section 3 plafonne la
    chaleur produite par l'ensemble des chaudières à < 12 GWh/an : Q >= 12
    GWh/an lève ValueError.
    Non vérifié : ηs, rendement, émissions, régulateur, silo / ballon.
    """
    f = "BAR-TH-165"
    _version(f, version_fiche, _V_TH_165)
    q = _surface(chaleur_nette_utile, "chaleur_nette_utile", f)
    if not q < 12e6:
        raise ValueError("%s : Q = %g kWh/an >= 12 GWh/an (plafond de la "
                         "section 3)." % (f, q))
    p = _surface(puissance_nominale, "puissance_nominale", f)
    k = 4.8 if p <= 500 else 3.4
    return {"kWh_cumac": q * k, "chaleur_nette_utile": q,
            "puissance_nominale": p, "coefficient": k}


_V_TH_168 = ("A78-3",)
_USAGE_ECS = {"ecs": "ecs", "ecs_chauffage": "ecs_chauffage",
              "chauffage_ecs": "ecs_chauffage",
              "ecs_et_chauffage": "ecs_chauffage"}


def BAR_TH_168(surface=None, usage=None, zone=None, departement=None,
               version_fiche=None):
    """BAR-TH-168 — Dispositif solaire thermique (France métropolitaine).

    Version codée : vA78-3 (seule). Source : PDF vA78-3, section 5.
    Formule : montant par m² de capteur (zone x usage ECS / ECS et
    chauffage : H1 6 000 / 14 000 ; H2 7 200 / 12 700 ; H3 9 600 / 10 300)
    x S, surface hors-tout de capteurs (m²).
    `usage` : 'ecs' ou 'ecs_chauffage'.
    Non vérifié : surfaces minimales (2 ou 8 m²), puissance de sortie,
    efficacités, stockage.
    """
    f = "BAR-TH-168"
    _version(f, version_fiche, _V_TH_168)
    u = _libelle(usage, _USAGE_ECS, "usage", f)
    table = {"H1": (6000, 14000), "H2": (7200, 12700), "H3": (9600, 10300)}
    z = zone_climatique(zone, departement)
    unitaire = table[z][0 if u == "ecs" else 1]
    s = _surface(surface, "surface", f)
    return {"kWh_cumac": unitaire * s, "zone": z, "usage": u,
            "montant_unitaire_kWh_cumac": unitaire, "surface": s}


_V_TH_169 = ("A46-1", "A65-2")
#: vA46-1 (PDF vA46-1 p. 4, relu sur l'image) : mêmes classes de COP,
#: montants différents.
_TH_169_A46_1 = (
    (2.8, 3.2, {"H1": 33800, "H2": 32500, "H3": 29600}),
    (3.2, 3.6, {"H1": 38900, "H2": 37400, "H3": 34000}),
    (3.6, 4.0, {"H1": 42800, "H2": 41200, "H3": 37500}),
    (4.0, 4.4, {"H1": 46000, "H2": 44200, "H3": 40300}),
    (4.4, 4.8, {"H1": 48600, "H2": 46700, "H3": 42500}),
    (4.8, None, {"H1": 50700, "H2": 48800, "H3": 44400}),
)
_TH_169 = (
    (2.8, 3.2, {"H1": 49200, "H2": 46800, "H3": 44000}),
    (3.2, 3.6, {"H1": 51000, "H2": 48500, "H3": 45500}),
    (3.6, 4.0, {"H1": 52400, "H2": 49800, "H3": 46800}),
    (4.0, 4.4, {"H1": 53500, "H2": 50900, "H3": 47800}),
    (4.4, 4.8, {"H1": 54400, "H2": 51800, "H3": 48600}),
    (4.8, None, {"H1": 55000, "H2": 52300, "H3": 49200}),
)


def BAR_TH_169(nombre_appartements=None, pacs=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-169 — Pompe à chaleur collective de type air/eau ou eau/eau
    pour l'eau chaude sanitaire.

    Versions codées : vA46-1 et vA65-2 (PDF de chaque version, section 5).
    Formule : somme sur les PAC de [montant par appartement (classe de COP :
    2,8-3,2 ; 3,2-3,6 ; 3,6-4 ; 4-4,4 ; 4,4-4,8 ; >= 4,8 x zone) x N x R].
    Montants vA65-2 : H1 49 200 ... 55 000 ; vA46-1 (05/08/2022 -
    31/03/2025) : H1 33 800 / 38 900 / 42 800 / 46 000 / 48 600 / 50 700,
    H2 32 500 ... 48 800, H3 29 600 ... 44 400 (`_TH_169_A46_1`). Même
    structure et même règle de somme des R dans les deux versions.
    `pacs` : liste de couples (COP, facteur R) ; R défini en section 3
    (énergie produite par la PAC sans appoint / (besoins de puisage +
    pertes de distribution)). La somme des R doit être <= 1 (NB de la
    fiche), sinon ValueError. COP < 2,8 : hors tableau.
    Non vérifié : efficacités (ηwh, ηs), puissance <= 400 kW.
    """
    f = "BAR-TH-169"
    v = _version(f, version_fiche, _V_TH_169)
    bareme = _TH_169_A46_1 if v == "A46-1" else _TH_169
    n = _entier(nombre_appartements, "nombre_appartements", f)
    z = zone_climatique(zone, departement)
    if not pacs:
        raise ValueError("%s : pacs doit lister au moins un couple "
                         "(COP, R)." % f)
    total, somme_r, detail = 0.0, 0.0, []
    for cop, r in pacs:
        montant = tranche(float(cop), bareme, "COP", f)[z]
        r = positif(r, "facteur R", f)
        somme_r += r
        total += montant * n * r
        detail.append({"cop": float(cop), "facteur_R": r,
                       "montant_unitaire_kWh_cumac": montant})
    if somme_r > 1 + 1e-12:
        raise ValueError("%s : somme des facteurs R = %g > 1." % (f, somme_r))
    return {"kWh_cumac": total, "zone": z, "nombre_appartements": n,
            "pacs": detail, "somme_facteurs_R": somme_r, "version_fiche": v}


_V_TH_170 = ("A54-1",)


def BAR_TH_170(puissance_electrique=None, version_fiche=None):
    """BAR-TH-170 — Récupération de chaleur fatale issue de serveurs
    informatiques pour l'eau chaude sanitaire collective.

    Version codée : vA54-1 (seule). Source : PDF vA54-1, section 5.
    Formule : 82 300 kWh cumac/kW x Pélec, puissance électrique plaquée
    des serveurs (kW).
    Non vérifié : PUE <= 1,15, ERE <= 0,20, 55 °C, contrat de 4 ans.
    """
    f = "BAR-TH-170"
    _version(f, version_fiche, _V_TH_170)
    p = _surface(puissance_electrique, "puissance_electrique", f)
    return {"kWh_cumac": 82300 * p, "puissance_electrique": p}


#: Facteur correctif selon la zone géographique (BAR-TH-171 et 172, les deux
#: versions codées : identique).
_ZONE_171 = {"H1": 1.2, "H2": 1.0, "H3": 0.7}

_V_TH_171 = ("A55-1", "A62-2", "A74-3", "A78-4", "A82-5")
_TH_171 = {
    "appartement": {"montants": ((111, 140, 48700), (140, None, 58900)),
                    "surface": ((None, 35, 0.5), (35, 60, 0.7),
                                (60, None, 1.0))},
    "maison": {"montants": ((111, 140, 90900), (140, None, 109200)),
               "surface": ((None, 70, 0.5), (70, 90, 0.7), (90, None, 1.0))},
}

#: Barèmes antérieurs à vA78-4 (BAR-TH-171 et BAR-TH-172) : montant selon
#: la classe d'Etas ET l'usage ('chauffage' ou 'chauffage_ecs'), puis
#: facteur de surface à 7 ou 5 classes, puis facteur de zone (_ZONE_171,
#: inchangé). Classe d'Etas -> (chauffage, chauffage et ECS).
_ETAS_171_ANCIEN = ((111, 140, 0), (140, 170, 1), (170, 200, 2),
                    (200, None, 3))
_ETAS_172_ANCIEN = ((111, 140, 0), (140, 170, 1), (170, 200, 2),
                    (200, 230, 3), (230, None, 4))
#: Facteur de surface « maison » des versions anciennes de 171 et 172 :
#: 0,5 S < 70 ; 0,7 70-90 ; 1 90-110 ; 1,1 110 <= S < 130 ; 1,6 130 <= S
#: (bornes relues sur l'image, différentes de `_S_TH_159_MAISON`).
_S_171_MAISON_ANCIEN = ((None, 70, 0.5), (70, 90, 0.7), (90, 110, 1.0),
                        (110, 130, 1.1), (130, None, 1.6))
_TH_171_ANCIEN = {
    # PDF vA55-1 p. 3 et PDF vA62-2 p. 3 : tableaux IDENTIQUES (relus sur
    # les deux images).
    "A55-1": {"appartement": ((16600, 26000), (26900, 42000),
                              (33700, 52700), (36800, 57600)),
              "maison": ((37600, 47800), (60800, 77300), (76300, 97100),
                         (83300, 106000))},
    # PDF vA74-3 p. 3 (relu sur l'image).
    "A74-3": {"appartement": ((38400, 54000), (44300, 62300),
                              (48200, 67800), (50000, 70300)),
              "maison": ((79500, 96700), (91600, 111500), (99700, 121400),
                         (103400, 125800))},
}
_TH_171_ANCIEN["A62-2"] = _TH_171_ANCIEN["A55-1"]
_TH_172_ANCIEN = {
    # PDF vA55-1 p. 3 et PDF vA62-2 p. 3 : tableaux IDENTIQUES.
    "A55-1": ((42000, 53400), (67900, 86400), (85200, 108400),
              (97600, 124200), (103500, 131600)),
    # PDF vA74-3 p. 3.
    "A74-3": ((88800, 108100), (102300, 124600), (111400, 135600),
              (117900, 143500), (120900, 147200)),
}
_TH_172_ANCIEN["A62-2"] = _TH_172_ANCIEN["A55-1"]


def _pac_individuelle_ancienne(f, montants, classes_etas, surfaces, etas,
                               usage, surface_chauffee, zone, departement):
    """Barème des versions de BAR-TH-171/172 antérieures à vA78-4."""
    if usage is None:
        raise ValueError("%s : usage ('chauffage' ou 'chauffage_ecs') requis "
                         "pour cette version de la fiche." % f)
    u = _libelle(usage, _USAGE_CH, "usage", f)
    e = _pourcent(etas, "etas", f)
    montant = montants[tranche(e, classes_etas, "etas", f)][
        0 if u == "chauffage" else 1]
    s = _surface(surface_chauffee, "surface_chauffee", f)
    fs = tranche(s, surfaces, "surface_chauffee", f)
    z = zone_climatique(zone, departement)
    fz = _ZONE_171[z]
    return {"kWh_cumac": montant * fs * fz, "zone": z, "usage": u,
            "etas": e, "montant_kWh_cumac": montant, "facteur_surface": fs,
            "facteur_zone": fz}


def BAR_TH_171(type_logement=None, etas=None, surface_chauffee=None,
               zone=None, departement=None, usage=None, version_fiche=None):
    """BAR-TH-171 — Pompe à chaleur de type air/eau.

    Versions codées : vA55-1, vA62-2, vA74-3, vA78-4 et vA82-5.
    Sources : PDF de chaque version, section 5 (tableaux relus sur l'image).
    * vA78-4 et vA82-5 (section 5 IDENTIQUE ; vA82-5 retire l'annexe
      d'attestation sur l'honneur) : montant (Etas en % : 111 <= Etas <
      140 ; 140 <= Etas) x facteur de surface chauffée x facteur de zone
      (H1 1,2 ; H2 1 ; H3 0,7). Appartement : 48 700 / 58 900 ; facteurs
      0,5 (S < 35), 0,7 (35-60), 1 (60 <= S). Maison : 90 900 / 109 200 ;
      facteurs 0,5 (S < 70), 0,7 (70-90), 1 (90 <= S). `usage` ignoré.
    * vA55-1 (01/01/2024 - 31/12/2024) et vA62-2 (01/01/2025 -
      30/09/2025), tableaux identiques, et vA74-3 (01/10/2025 -
      31/12/2025) : montant selon 4 classes d'Etas (111-140 ; 140-170 ;
      170-200 ; >= 200 %) ET l'usage (`usage` : 'chauffage' ou
      'chauffage_ecs', REQUIS), x facteur de surface (appartement :
      0,5 / 0,7 / 1 / 1,2 / 1,5 / 1,9 / 2,5, `_S_APPART_7` ; maison :
      0,5 / 0,7 / 1 / 1,1 / 1,6, `_S_171_MAISON_ANCIEN`) x facteur de zone
      (inchangé). Montants : `_TH_171_ANCIEN`.
    Non vérifié : seuil Etas >= 126 % en basse température, régulateur,
    note de dimensionnement, non-cumul.
    """
    f = "BAR-TH-171"
    v = _version(f, version_fiche, _V_TH_171)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    if v in _TH_171_ANCIEN:
        surfaces = _S_APPART_7 if t == "appartement" else _S_171_MAISON_ANCIEN
        r = _pac_individuelle_ancienne(
            f, _TH_171_ANCIEN[v][t], _ETAS_171_ANCIEN, surfaces, etas, usage,
            surface_chauffee, zone, departement)
        r.update(version_fiche=v, type_logement=t)
        return r
    d = _TH_171[t]
    e = _pourcent(etas, "etas", f)
    montant = tranche(e, d["montants"], "etas", f)
    s = _surface(surface_chauffee, "surface_chauffee", f)
    fs = tranche(s, d["surface"], "surface_chauffee", f)
    z = zone_climatique(zone, departement)
    fz = _ZONE_171[z]
    return {"kWh_cumac": montant * fs * fz, "version_fiche": v, "zone": z,
            "type_logement": t, "etas": e, "montant_kWh_cumac": montant,
            "facteur_surface": fs, "facteur_zone": fz}


_V_TH_172 = ("A55-1", "A62-2", "A74-3", "A78-4", "A82-5")


def BAR_TH_172(etas=None, surface_chauffee=None, zone=None,
               departement=None, usage=None, version_fiche=None):
    """BAR-TH-172 — Pompe à chaleur de type eau/eau ou eau glycolée/eau.

    Versions codées : vA55-1, vA62-2, vA74-3, vA78-4 et vA82-5.
    Sources : PDF de chaque version, section 5 (relus sur l'image).
    Secteur : maisons individuelles existantes (un seul tableau).
    * vA78-4 et vA82-5 (IDENTIQUES ; vA82-5 retire l'annexe d'attestation) :
      montant (111 <= Etas < 170 % : 101 400 ; 170 % <= Etas : 119 400) x
      facteur de surface chauffée (0,5 S < 70 ; 0,7 70-90 ; 1 90 <= S) x
      facteur de zone (H1 1,2 ; H2 1 ; H3 0,7). `usage` ignoré.
    * vA55-1 (01/01/2024 - 31/12/2024) et vA62-2 (01/01/2025 -
      30/09/2025), tableaux identiques, et vA74-3 (01/10/2025 -
      31/12/2025) : montant selon 5 classes d'Etas (111-140 ; 140-170 ;
      170-200 ; 200-230 ; >= 230 %) ET l'usage (`usage` : 'chauffage' ou
      'chauffage_ecs', REQUIS) x facteur de surface 0,5 / 0,7 / 1 / 1,1 /
      1,6 (S < 70 ; 70-90 ; 90-110 ; 110-130 ; >= 130) x facteur de zone
      (inchangé). Montants : `_TH_172_ANCIEN`.
    Non vérifié : seuil Etas >= 126 % en basse température, régulateur,
    note de dimensionnement, non-cumul.
    """
    f = "BAR-TH-172"
    v = _version(f, version_fiche, _V_TH_172)
    if v in _TH_172_ANCIEN:
        r = _pac_individuelle_ancienne(
            f, _TH_172_ANCIEN[v], _ETAS_172_ANCIEN, _S_171_MAISON_ANCIEN,
            etas, usage, surface_chauffee, zone, departement)
        r["version_fiche"] = v
        return r
    e = _pourcent(etas, "etas", f)
    montant = tranche(e, ((111, 170, 101400), (170, None, 119400)),
                      "etas", f)
    s = _surface(surface_chauffee, "surface_chauffee", f)
    fs = tranche(s, ((None, 70, 0.5), (70, 90, 0.7), (90, None, 1.0)),
                 "surface_chauffee", f)
    z = zone_climatique(zone, departement)
    fz = _ZONE_171[z]
    return {"kWh_cumac": montant * fs * fz, "version_fiche": v, "zone": z,
            "etas": e, "montant_kWh_cumac": montant, "facteur_surface": fs,
            "facteur_zone": fz}


_V_TH_173 = ("A56-1", "A69-2")
#: vA56-1 (PDF vA56-1 p. 2-3, relu sur l'image) : montant par LOGEMENT,
#: classe de régulation -> type de logement -> zone.
_TH_173_A56_1 = {
    "A": {"maison": {"H1": 32800, "H2": 26900, "H3": 17900},
          "appartement": {"H1": 14200, "H2": 11500, "H3": 7700}},
    "B": {"maison": {"H1": 22800, "H2": 18700, "H3": 12500},
          "appartement": {"H1": 9900, "H2": 8000, "H3": 5400}},
}


def BAR_TH_173(nombre_emetteurs=None, type_logement=None, zone=None,
               departement=None, classe_regulation=None,
               surface_chauffee=None, version_fiche=None):
    """BAR-TH-173 — Système de régulation par programmation horaire pièce
    par pièce.

    Versions codées : vA56-1 et vA69-2 (PDF de chaque version, section 5).
    * vA56-1 (30/11/2023 - 30/06/2025) : montant par LOGEMENT selon la
      classe de régulation (`classe_regulation` : 'A' ou 'B', NF EN ISO
      52120-1, REQUIS) x zone x type de logement (maison / appartement avec
      chauffage individuel), x facteur correctif de surface chauffée
      (`surface_chauffee`, m², REQUIS ; maison `_S_MAISON_7` : 0,3 / 0,5 /
      0,6 / 0,7 / 1 / 1,1 / 1,6 ; appartement `_S_APPART_7` : 0,5 / 0,7 /
      1 / 1,2 / 1,5 / 1,9 / 2,5). Classe A : maison H1 32 800, H2 26 900,
      H3 17 900 ; appartement 14 200 / 11 500 / 7 700. Classe B : maison
      22 800 / 18 700 / 12 500 ; appartement 9 900 / 8 000 / 5 400.
      `nombre_emetteurs` n'intervient pas.
    * vA69-2 : forfait par émetteur équipé (maison / appartement : H1 3 200 /
    2 500 ; H2 2 600 / 2 100 ; H3 1 900 / 1 500) x N.
    La fiche écrit que N « valorisable » est >= 2 et strictement < 10 ; un N
    hors de cet intervalle lève ValueError (la fiche ne dit pas
    explicitement si un logement de 10 émetteurs ou plus est valorisé à
    N = 9 : non tranché ici).
    Non vérifié : classe A/B NF EN ISO 52120-1, appareil central, non-cumul.
    """
    f = "BAR-TH-173"
    v = _version(f, version_fiche, _V_TH_173)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    if v == "A56-1":
        if classe_regulation is None or surface_chauffee is None:
            raise ValueError("%s vA56-1 : classe_regulation ('A' ou 'B') et "
                             "surface_chauffee (m²) requis." % f)
        c = choisir({"A": "A", "B": "B"},
                    str(classe_regulation).strip().upper(),
                    "classe_regulation", f)
        z = zone_climatique(zone, departement)
        montant = _TH_173_A56_1[c][t][z]
        s = _surface(surface_chauffee, "surface_chauffee", f)
        fs = tranche(s, _S_MAISON_7 if t == "maison" else _S_APPART_7,
                     "surface_chauffee", f)
        return {"kWh_cumac": montant * fs, "zone": z, "type_logement": t,
                "classe_regulation": c, "montant_kWh_cumac": montant,
                "surface_chauffee": s, "facteur_surface": fs,
                "version_fiche": v}
    n = _entier(nombre_emetteurs, "nombre_emetteurs", f, minimum=2)
    if n >= 10:
        raise ValueError("%s : nombre_emetteurs = %d ; la fiche exige "
                         "2 <= N < 10." % (f, n))
    table = {"maison": {"H1": 3200, "H2": 2600, "H3": 1900},
             "appartement": {"H1": 2500, "H2": 2100, "H3": 1500}}[t]
    r = _zone_par_unite(f, table, zone, departement, n, "nombre_emetteurs",
                        entier=True)
    r["type_logement"] = t
    return r


#: BAR-TH-174 / 175 (vA80-3 et vA86-4) : montant selon le nombre de sauts de classe.
_SAUTS_174 = {2: 360200, 3: 447900, 4: 568600}
_S_174 = ((None, 35, 0.4), (35, 60, 0.5), (60, 90, 0.8), (90, 110, 1.0),
          (110, 130, 1.2, "[]"), (130, None, 1.3, "()"))


def _renovation_ampleur(f, sauts_classe, surface_habitable,
                        sauts_classe_etape1, max_etape1):
    s = _surface(surface_habitable, "surface_habitable", f)
    fs = tranche(s, _S_174, "surface_habitable", f)

    def montant(n):
        return _SAUTS_174[min(n, 4)]

    n = _entier(sauts_classe, "sauts_classe", f, minimum=1)
    if sauts_classe_etape1 is None:
        if n < 2:
            raise ValueError("%s : sauts_classe = %d ; le tableau commence à "
                             "2 sauts." % (f, n))
        return {"kWh_cumac": montant(n) * fs, "sauts_classe": n,
                "montant_unitaire_kWh_cumac": montant(n),
                "facteur_surface": fs, "etape": "unique_ou_premiere"}
    n1 = _entier(sauts_classe_etape1, "sauts_classe_etape1", f, minimum=2)
    if max_etape1 is not None and n1 > max_etape1:
        raise ValueError("%s : les travaux en deux étapes exigent une "
                         "première étape d'au plus %d sauts." % (f, max_etape1))
    if n1 >= 4:
        raise ValueError("%s : première étape de %d sauts : la formule de la "
                         "seconde étape donne 0 (plafond « 4 ou plus »)."
                         % (f, n1))
    total = n1 + n
    diff = montant(total) - montant(n1)
    return {"kWh_cumac": diff * fs, "sauts_classe": n,
            "sauts_classe_etape1": n1, "sauts_classe_cumules": total,
            "montant_unitaire_kWh_cumac": diff, "facteur_surface": fs,
            "etape": "seconde"}


_V_TH_174 = ("A80-3", "A86-4")

#: Section « conditions » de la vA86-4 (arrêté du 17/08/2026, JO du 23/08/2026, texte 10).
CONDITION_CLASSE_A86_4 = (
    "logement de classe E, F ou G avant la première étape de travaux (arrêté du "
    "17/08/2026, vA86-4) : le montant suppose cette condition remplie")


def _condition_classe_avant(resultat, version):
    """vA86-4 : condition de la fiche que le calcul ne peut pas vérifier (VB131)."""
    if version == "A86-4":
        resultat["conditions_a_verifier"] = [CONDITION_CLASSE_A86_4]
    return resultat


def BAR_TH_174(sauts_classe=None, surface_habitable=None,
               sauts_classe_etape1=None, version_fiche=None):
    """BAR-TH-174 — Rénovation d'ampleur d'une maison individuelle (France
    métropolitaine).

    Versions codées : vA80-3 et vA86-4 (engagements à compter du
    01/09/2026), mêmes montants et mêmes facteurs. Sources : PDF vA80-3,
    section 5 ; arrêté du 17/08/2026, JO du 23/08/2026, texte 10, section 5
    relue sur l'image.
    Formule : montant unitaire (2 sauts de classe 360 200 ; 3 sauts
    447 900 ; 4 ou plus 568 600) x facteur de surface habitable Shab
    (avant travaux) : 0,4 (< 35) ; 0,5 (35-60) ; 0,8 (60-90) ; 1 (90-110) ;
    1,2 (110 <= S <= 130) ; 1,3 (> 130).
    Seconde étape (`sauts_classe_etape1` donné, `sauts_classe` = sauts de
    la seconde étape) : montant(sauts cumulés) - montant(sauts de la
    première étape), x le même facteur. La fiche limite la première étape
    à 3 sauts en cas de travaux en deux étapes.
    CONDITION NOUVELLE de la vA86-4, non vérifiée : « La présente fiche ne
    s'applique qu'aux logements de classe E, F ou G [...] avant la première
    étape de travaux ». Le montant rendu suppose cette condition remplie.
    Non vérifié : audit, postes de travaux, performances, émissions de GES,
    classes atteintes.
    """
    f = "BAR-TH-174"
    v = _version(f, version_fiche, _V_TH_174)
    r = _renovation_ampleur(f, sauts_classe, surface_habitable,
                            sauts_classe_etape1, max_etape1=3)
    return _condition_classe_avant(r, v)


_V_TH_175 = ("A80-3", "A86-4")


def BAR_TH_175(sauts_classe=None, surface_habitable=None,
               sauts_classe_etape1=None, version_fiche=None):
    """BAR-TH-175 — Rénovation d'ampleur d'un appartement (France
    métropolitaine).

    Versions codées : vA80-3 et vA86-4 (engagements à compter du
    01/09/2026), mêmes montants et mêmes facteurs. Sources : PDF vA80-3,
    section 5 ; arrêté du 17/08/2026, JO du 23/08/2026, texte 10, section 5
    relue sur l'image.
    Formule identique à BAR-TH-174 (mêmes montants et mêmes
    facteurs de surface, relus sur l'image). Contrairement à BAR-TH-174,
    la fiche n'écrit pas de plafond de 3 sauts pour la première étape ;
    une première étape de 4 sauts ou plus rendrait une seconde étape nulle
    et lève ValueError.
    CONDITION NOUVELLE de la vA86-4, non vérifiée : « La présente fiche ne
    s'applique qu'aux logements de classe E, F ou G [...] avant la première
    étape de travaux ». Le montant rendu suppose cette condition remplie.
    Non vérifié : audit, postes de travaux, performances, émissions.
    """
    f = "BAR-TH-175"
    v = _version(f, version_fiche, _V_TH_175)
    r = _renovation_ampleur(f, sauts_classe, surface_habitable,
                            sauts_classe_etape1, max_etape1=None)
    return _condition_classe_avant(r, v)


_V_TH_176 = ("A58-1",)


def BAR_TH_176(type_logement=None, volume_chauffe_eau=None, zone=None,
               departement=None, version_fiche=None):
    """BAR-TH-176 — Système de régulation de la consommation d'un chauffe-eau
    électrique à effet Joule.

    Version codée : vA58-1 (seule). Source : PDF vA58-1, section 5.
    Formule : montant par logement (maison / appartement : H1 9 000 /
    7 100 ; H2 8 600 / 7 100 ; H3 8 000 / 6 500) x facteur selon le volume
    du chauffe-eau (10 L <= V <= 150 L : 0,96 ; V > 150 L : 1,04).
    V < 10 L : hors tableau.
    Non vérifié : classe A NF EN ISO 52120-1, composition du dispositif.
    """
    f = "BAR-TH-176"
    _version(f, version_fiche, _V_TH_176)
    t = _libelle(type_logement, _MAISON_APPART, "type_logement", f)
    z = zone_climatique(zone, departement)
    montant = {"maison": {"H1": 9000, "H2": 8600, "H3": 8000},
               "appartement": {"H1": 7100, "H2": 7100, "H3": 6500}}[t][z]
    v = float(_requis(volume_chauffe_eau, "volume_chauffe_eau", f))
    fv = tranche(v, ((10, 150, 0.96, "[]"), (150, None, 1.04, "()")),
                 "volume_chauffe_eau", f)
    return {"kWh_cumac": montant * fv, "zone": z, "type_logement": t,
            "montant_kWh_cumac": montant, "facteur_volume": fv}


_V_TH_177 = ("A80-2",)


def BAR_TH_177(surface_habitable=None, version_fiche=None):
    """BAR-TH-177 — Rénovation globale d'un bâtiment résidentiel collectif
    (France métropolitaine).

    Version codée : vA80-2 (seule). Source : PDF vA80-2, section 5.
    Formule : 2 100 kWh cumac/m² x Shab, surface habitable du bâtiment
    APRÈS rénovation (m²).
    Non vérifié : audit énergétique, performance globale minimale.
    """
    f = "BAR-TH-177"
    _version(f, version_fiche, _V_TH_177)
    s = _surface(surface_habitable, "surface_habitable", f)
    return {"kWh_cumac": 2100 * s, "surface_habitable": s}


_USAGE_CH = {"chauffage": "chauffage", "chauffage_ecs": "chauffage_ecs",
             "chauffage_et_ecs": "chauffage_ecs"}
_ETAS_COLLECTIF = ((111, 126, 0), (126, 150, 1), (150, 175, 2),
                   (175, 190, 3), (190, None, 4))


def _facteur_r_pac(f, puissances, puissance_chaufferie):
    """R des fiches BAR-TH-178/179/180 : somme des puissances des PAC /
    puissance utile de la chaufferie après travaux si ce rapport est
    strictement inférieur à 40 %, sinon 1."""
    pt = positif(_requis(puissance_chaufferie, "puissance_chaufferie", f),
                 "puissance_chaufferie", f)
    somme = sum(puissances)
    if somme > pt * (1 + 1e-12):
        raise ValueError("%s : puissance des PAC (%g kW) supérieure à la "
                         "puissance utile de la chaufferie (%g kW), qui les "
                         "inclut." % (f, somme, pt))
    return (somme / pt if somme < 0.4 * pt else 1.0), somme, pt


def _pac_collectives(f, pacs, usage, zone, departement, nombre_appartements,
                     puissance_chaufferie, montant_pac):
    u = _libelle(usage, _USAGE_CH, "usage", f)
    z = zone_climatique(zone, departement)
    n = _entier(nombre_appartements, "nombre_appartements", f)
    if not pacs:
        raise ValueError("%s : pacs doit décrire au moins une PAC." % f)
    detail, puissances = [], []
    for pac in pacs:
        p = positif(_requis(pac.get("puissance"), "puissance", f),
                    "puissance", f)
        m = montant_pac(pac, p, u, z)
        puissances.append(p)
        detail.append(dict(pac, puissance=p, montant_unitaire_kWh_cumac=m))
    r, somme, pt = _facteur_r_pac(f, puissances, puissance_chaufferie)
    unitaire = min(d["montant_unitaire_kWh_cumac"] for d in detail)
    return {"kWh_cumac": unitaire * n * r, "zone": z, "usage": u,
            "nombre_appartements": n, "montant_unitaire_kWh_cumac": unitaire,
            "facteur_R": r, "puissance_pac_totale": somme,
            "puissance_chaufferie": pt, "pacs": detail}


#: vA75-1 (01/01/2026 - 29/04/2026) : section 5 reformulée, coefficients
#: identiques (vérifié sur l'image, PDF vA75-1 p. 4-5) ; vA81-2 précise
#: seulement N (appartements chauffés par la PAC) et la « puissance
#: thermique nominale » du facteur R.
_V_TH_178 = ("A75-1", "A81-2")
_TH_178_ETAS = {
    "chauffage": {"H1": (108700, 115000, 120300, 123900, 126200),
                  "H2": (90600, 95900, 100300, 103300, 105100),
                  "H3": (64700, 68500, 71600, 73800, 75100)},
    "chauffage_ecs": {"H1": (157900, 167100, 174800, 180000, 183200),
                      "H2": (137400, 145300, 152000, 156600, 159400),
                      "H3": (108600, 115000, 120200, 123900, 126100)},
}
_COP_178 = ((4.0, 4.5, 0), (4.5, 5.0, 1), (5.0, 5.5, 2), (5.5, None, 3))
_TH_178_COP = {
    "chauffage": {"H1": (118500, 122300, 125400, 127800),
                  "H2": (98800, 101900, 104500, 106500),
                  "H3": (70600, 72800, 74600, 76100)},
    "chauffage_ecs": {"H1": (172200, 177700, 182100, 185700),
                      "H2": (149800, 154600, 158400, 161500),
                      "H3": (118500, 122200, 125300, 127800)},
}


def BAR_TH_178(nombre_appartements=None, pacs=None, puissance_chaufferie=None,
               usage=None, zone=None, departement=None, version_fiche=None):
    """BAR-TH-178 — Système géothermique.

    Versions codées : vA75-1 et vA81-2, coefficients identiques
    (PDF vA75-1 et vA81-2, section 5, relus sur l'image).
    Formule : montant par appartement x N appartements chauffés x R.
    * PAC de puissance thermique nominale <= 400 kW : classe d'Etas (%)
      111-126 ; 126-150 ; 150-175 ; 175-190 ; >= 190 ;
    * PAC > 400 kW : classe de COP (EN 14511-2) 4-4,5 ; 4,5-5 ; 5-5,5 ;
      >= 5,5 ;
    chacune x zone x usage ('chauffage' ou 'chauffage_ecs').
    `pacs` : liste de dicts {"puissance": kW, "etas": % (<= 400 kW) ou
    "cop": (> 400 kW)}. PAC différentes : on retient le montant par
    appartement le PLUS FAIBLE (section 5).
    R : somme des puissances des PAC / puissance utile de la chaufferie
    après travaux (`puissance_chaufferie`, kW, PAC incluses, secours
    exclus) si ce rapport est < 40 %, sinon 1.
    Non vérifié : Etas minimal selon l'application, EER/SEER du
    rafraîchissement, études, qualifications RGE.
    """
    f = "BAR-TH-178"
    _version(f, version_fiche, _V_TH_178)

    def montant_pac(pac, p, u, z):
        if p <= 400:
            e = _pourcent(pac.get("etas"), "etas", f)
            return _TH_178_ETAS[u][z][tranche(e, _ETAS_COLLECTIF, "etas", f)]
        cop = float(_requis(pac.get("cop"), "cop (PAC > 400 kW)", f))
        return _TH_178_COP[u][z][tranche(cop, _COP_178, "cop", f)]

    return _pac_collectives(f, pacs, usage, zone, departement,
                            nombre_appartements, puissance_chaufferie,
                            montant_pac)


#: BAR-TH-179 et BAR-TH-180 (vA81-2) : tableaux IDENTIQUES (relus sur les
#: deux images).
_TH_179 = {
    "chauffage": {"H1": (100000, 107000, 112000, 115000, 117000),
                  "H2": (84000, 89000, 93000, 96000, 97000),
                  "H3": (60000, 64000, 67000, 69000, 70000)},
    "chauffage_ecs": {"H1": (146000, 155000, 163000, 167000, 170000),
                      "H2": (127000, 135000, 142000, 146000, 148000),
                      "H3": (100000, 107000, 112000, 115000, 117000)},
}


def _pac_collective_etas(f, pacs, usage, zone, departement,
                         nombre_appartements, puissance_chaufferie):
    def montant_pac(pac, p, u, z):
        if p > 400:
            raise ValueError("%s : PAC de %g kW > 400 kW, hors du champ de "
                             "la fiche." % (f, p))
        e = _pourcent(pac.get("etas"), "etas", f)
        return _TH_179[u][z][tranche(e, _ETAS_COLLECTIF, "etas", f)]

    return _pac_collectives(f, pacs, usage, zone, departement,
                            nombre_appartements, puissance_chaufferie,
                            montant_pac)


#: vA75-1 (01/01/2026 - 29/04/2026) : section 5 reformulée, coefficients
#: identiques (vérifié sur l'image, PDF vA75-1 p. 2-3) ; vA81-2 précise
#: seulement N (appartements chauffés par la PAC) et la « puissance
#: thermique nominale » du facteur R.
_V_TH_179 = ("A75-1", "A81-2")


def BAR_TH_179(nombre_appartements=None, pacs=None, puissance_chaufferie=None,
               usage=None, zone=None, departement=None, version_fiche=None):
    """BAR-TH-179 — Pompe à chaleur collective de type air/eau.

    Versions codées : vA75-1 et vA81-2, coefficients identiques
    (PDF vA75-1 et vA81-2, section 5, relus sur l'image).
    Formule : montant par appartement (classe d'Etas en % : 111-126 ;
    126-150 ; 150-175 ; 175-190 ; >= 190 x usage 'chauffage' /
    'chauffage_ecs' x zone) x N appartements chauffés x R.
    `pacs` : liste de dicts {"puissance": kW (<= 400), "etas": %}. PAC
    différentes : montant par appartement le plus faible. R : somme des
    puissances / puissance utile de la chaufferie après travaux si < 40 %,
    sinon 1.
    Non vérifié : Etas minimal selon l'application (126 % en basse
    température), étude de dimensionnement.
    """
    f = "BAR-TH-179"
    _version(f, version_fiche, _V_TH_179)
    return _pac_collective_etas(f, pacs, usage, zone, departement,
                                nombre_appartements, puissance_chaufferie)


#: vA75-1 (01/01/2026 - 29/04/2026) : section 5 reformulée, coefficients
#: identiques (vérifié sur l'image, PDF vA75-1 p. 2-3) ; vA81-2 précise
#: seulement N (appartements chauffés par la PAC) et la « puissance
#: thermique nominale » du facteur R.
_V_TH_180 = ("A75-1", "A81-2")


def BAR_TH_180(nombre_appartements=None, pacs=None, puissance_chaufferie=None,
               usage=None, zone=None, departement=None, version_fiche=None):
    """BAR-TH-180 — Pompe à chaleur collective de type eau/eau ou eau
    glycolée/eau.

    Versions codées : vA75-1 et vA81-2, coefficients identiques
    (PDF vA75-1 et vA81-2, section 5, relus sur l'image).
    Formule et tableau IDENTIQUES à BAR-TH-179 vA81-2 (relu sur les deux
    images) : montant par appartement (classe d'Etas x usage x zone) x N x
    R, PAC <= 400 kW, montant le plus faible si PAC différentes.
    Non vérifié : Etas minimal selon l'application, non-cumul avec
    BAR-TH-178 pour la même PAC.
    """
    f = "BAR-TH-180"
    _version(f, version_fiche, _V_TH_180)
    return _pac_collective_etas(f, pacs, usage, zone, departement,
                                nombre_appartements, puissance_chaufferie)


# ---------------------------------------------------------------------------
# Registre
# ---------------------------------------------------------------------------

FICHES = {
    "BAR-EN-101": {"fonction": BAR_EN_101, "versions": _V_EN_101},
    "BAR-EN-102": {"fonction": BAR_EN_102, "versions": _V_EN_102},
    "BAR-EN-103": {"fonction": BAR_EN_103, "versions": _V_EN_103},
    "BAR-EN-104": {"fonction": BAR_EN_104, "versions": _V_EN_104},
    "BAR-EN-105": {"fonction": BAR_EN_105, "versions": _V_EN_105},
    "BAR-EN-106": {"fonction": BAR_EN_106, "versions": _V_EN_106},
    "BAR-EN-107": {"fonction": BAR_EN_107, "versions": _V_EN_107},
    "BAR-EN-108": {"fonction": BAR_EN_108, "versions": _V_EN_108},
    "BAR-EN-109": {"fonction": BAR_EN_109, "versions": _V_EN_109},
    "BAR-EN-110": {"fonction": BAR_EN_110, "versions": _V_EN_110},
    "BAR-EQ-115": {"fonction": BAR_EQ_115, "versions": _V_EQ_115},
    "BAR-SE-104": {"fonction": BAR_SE_104, "versions": _V_SE_104},
    "BAR-SE-105": {"fonction": BAR_SE_105, "versions": _V_SE_105},
    "BAR-SE-106": {"fonction": BAR_SE_106, "versions": _V_SE_106},
    "BAR-SE-107": {"fonction": BAR_SE_107, "versions": _V_SE_107},
    "BAR-SE-108": {"fonction": BAR_SE_108, "versions": _V_SE_108},
    "BAR-TH-101": {"fonction": BAR_TH_101, "versions": _V_TH_101},
    "BAR-TH-102": {"fonction": BAR_TH_102, "versions": _V_TH_102},
    "BAR-TH-110": {"fonction": BAR_TH_110, "versions": _V_TH_110},
    "BAR-TH-111": {"fonction": BAR_TH_111, "versions": _V_TH_111},
    "BAR-TH-112": {"fonction": BAR_TH_112, "versions": _V_TH_112},
    "BAR-TH-113": {"fonction": BAR_TH_113, "versions": _V_TH_113},
    "BAR-TH-116": {"fonction": BAR_TH_116, "versions": _V_TH_116},
    "BAR-TH-117": {"fonction": BAR_TH_117, "versions": _V_TH_117},
    "BAR-TH-122": {"fonction": BAR_TH_122, "versions": _V_TH_122},
    "BAR-TH-123": {"fonction": BAR_TH_123, "versions": _V_TH_123},
    "BAR-TH-124": {"fonction": BAR_TH_124, "versions": _V_TH_124},
    "BAR-TH-125": {"fonction": BAR_TH_125, "versions": _V_TH_125},
    "BAR-TH-127": {"fonction": BAR_TH_127, "versions": _V_TH_127},
    "BAR-TH-129": {"fonction": BAR_TH_129, "versions": _V_TH_129},
    "BAR-TH-130": {"fonction": BAR_TH_130, "versions": _V_TH_130},
    "BAR-TH-135": {"fonction": BAR_TH_135, "versions": _V_TH_135},
    "BAR-TH-137": {"fonction": BAR_TH_137, "versions": _V_TH_137},
    "BAR-TH-139": {"fonction": BAR_TH_139, "versions": _V_TH_139},
    "BAR-TH-141": {"fonction": BAR_TH_141, "versions": _V_TH_141},
    "BAR-TH-143": {"fonction": BAR_TH_143, "versions": _V_TH_143},
    "BAR-TH-148": {"fonction": BAR_TH_148, "versions": _V_TH_148},
    "BAR-TH-155": {"fonction": BAR_TH_155, "versions": _V_TH_155},
    "BAR-TH-158": {"fonction": BAR_TH_158, "versions": _V_TH_158},
    "BAR-TH-159": {"fonction": BAR_TH_159, "versions": _V_TH_159},
    "BAR-TH-161": {"fonction": BAR_TH_161, "versions": _V_TH_161},
    "BAR-TH-162": {"fonction": BAR_TH_162, "versions": _V_TH_162},
    "BAR-TH-165": {"fonction": BAR_TH_165, "versions": _V_TH_165},
    "BAR-TH-168": {"fonction": BAR_TH_168, "versions": _V_TH_168},
    "BAR-TH-169": {"fonction": BAR_TH_169, "versions": _V_TH_169},
    "BAR-TH-170": {"fonction": BAR_TH_170, "versions": _V_TH_170},
    "BAR-TH-171": {"fonction": BAR_TH_171, "versions": _V_TH_171},
    "BAR-TH-172": {"fonction": BAR_TH_172, "versions": _V_TH_172},
    "BAR-TH-173": {"fonction": BAR_TH_173, "versions": _V_TH_173},
    "BAR-TH-174": {"fonction": BAR_TH_174, "versions": _V_TH_174},
    "BAR-TH-175": {"fonction": BAR_TH_175, "versions": _V_TH_175},
    "BAR-TH-176": {"fonction": BAR_TH_176, "versions": _V_TH_176},
    "BAR-TH-177": {"fonction": BAR_TH_177, "versions": _V_TH_177},
    "BAR-TH-178": {"fonction": BAR_TH_178, "versions": _V_TH_178},
    "BAR-TH-179": {"fonction": BAR_TH_179, "versions": _V_TH_179},
    "BAR-TH-180": {"fonction": BAR_TH_180, "versions": _V_TH_180},
}

#: Fiches du périmètre non codées, avec la raison. Toutes les fiches BAR du
#: périmètre ont pu être codées depuis leur PDF ; les cas partiels (module
#: hybride de BAR-TH-130, puissances de BAR-TH-141 hors des deux lignes du
#: tableau) lèvent ValueError au lieu de deviner.
NON_CODEES = {}
