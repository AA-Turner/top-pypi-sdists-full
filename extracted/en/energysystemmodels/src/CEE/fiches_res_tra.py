"""Fiches CEE des secteurs RÉSEAUX (RES) et TRANSPORT (TRA) : volume de
certificats en kWh cumac, HORS bonification.

Source unique : le PDF officiel de chaque fiche, dans la version indiquée
(section 5 « Montant de certificats en kWh cumac » et définitions des
variables). Chaque tableau à double entrée a été relu sur le rendu image du
PDF, pas seulement sur le texte extrait.

Règles communes à toutes les fonctions :

* elles rendent un dict dont `kWh_cumac` est la seule clé obligatoire ;
* une entrée hors des tableaux de la fiche, une valeur inconnue, une case
  « - » ou un paramètre manquant lèvent une `ValueError` explicite, jamais un
  0 silencieux (un 0 n'est rendu que lorsque la fiche l'écrit en toutes
  lettres, cf. TRA-EQ-118) ;
* aucune interpolation que la fiche n'écrit pas ;
* les conditions d'ÉLIGIBILITÉ (section 3 : professionnel, preuves,
  performances minimales, cumul, dates...) ne sont PAS vérifiées, sauf
  mention contraire dans la docstring ;
* les bonifications (définies dans d'autres arrêtés) sont hors périmètre ;
* `version_fiche` (facultatif) : si fourni, il doit désigner une version
  codée ici (« A14-1 », « vA14-1 » ou « A14.1 » sont admis), sinon
  `ValueError`.
"""

import math

from ._commun import (VERSION_ANCIENNE, choisir, positif, tranche,
                      zone_climatique)

# Versions codées et vérifiées sur le PDF, par fiche.
_VERSIONS = {
    "RES-CH-103": ("A36-3",), "RES-CH-104": ("A36-3",),
    "RES-CH-105": ("A36-3",), "RES-CH-106": ("A60-4",),
    "RES-CH-108": ("A53-4",), "RES-EC-104": ("A77-3",),
    "TRA-EQ-103": ("A14-1",), "TRA-EQ-104": ("A14-1",),
    "TRA-EQ-106": ("A14-1",), "TRA-EQ-109": ("A17-1",),
    "TRA-EQ-110": ("A19-1",), "TRA-EQ-111": ("A24-1",),
    "TRA-EQ-113": ("A14-1",),
    # A76-4 : section 5 reformulée, coefficients identiques à A68-3
    # (vérifié sur l'image).
    "TRA-EQ-114": ("A16-1", "A65-2", "A68-3", "A76-4", "A83-5"),
    "TRA-EQ-115": ("A14-1",),
    # A72-4 et A76-5 : section 5 reformulée (catégories M1 / N1 / N2
    # nommées), coefficients identiques à A65-2 (vérifié sur l'image).
    "TRA-EQ-117": ("A16-1", "A65-2", "A72-4", "A76-5", "A83-6"),
    "TRA-EQ-118": ("A15-1",), "TRA-EQ-119": ("A17-2",),
    "TRA-EQ-120": ("A27-1",), "TRA-EQ-121": ("A54-2",),
    "TRA-EQ-122": ("A32-1",), "TRA-EQ-123": ("A38-2",),
    "TRA-EQ-124": ("A35-1",),
    # A38-1 : section 5 reformulée (mise en page du tableau), coefficients
    # identiques (vérifié sur l'image).
    "TRA-EQ-125": ("A38-1", "A40-2"),
    "TRA-EQ-126": ("A43-1",), "TRA-EQ-127": ("A54-1",),
    "TRA-EQ-128": ("A58-1", "A83-4"), "TRA-EQ-129": ("A65-1", "A83-4"),
    "TRA-EQ-130": ("A65-1", "A73-3"), "TRA-EQ-132": ("A65-1",),
    "TRA-SE-101": ("A14-1",), "TRA-SE-102": ("A14-1",),
    "TRA-SE-105": ("A14-1",), "TRA-SE-106": ("A19-2",),
    "TRA-SE-107": ("A19-1",), "TRA-SE-108": ("A14-1",),
    "TRA-SE-109": ("A14-1",), "TRA-SE-110": ("A14-1",),
    "TRA-SE-111": ("A14-1",), "TRA-SE-112": ("A15-1",),
    "TRA-SE-113": ("A14-1",), "TRA-SE-116": ("A49-1", "A54-2", "A65-2"),
    "TRA-SE-117": ("A65-1",),
}


# ---------------------------------------------------------------------------
# Outils locaux
# ---------------------------------------------------------------------------

def _version(fiche, version_fiche):
    """Version codée retenue ; `ValueError` si `version_fiche` n'est pas
    une version codée de la fiche."""
    codees = _VERSIONS[fiche]
    if version_fiche is None or version_fiche == VERSION_ANCIENNE:
        return codees[-1]
    v = str(version_fiche).strip().upper().replace(".", "-")
    if v.startswith("V"):
        v = v[1:]
    if v not in codees:
        raise ValueError("%s : version %r non codée (versions codées : %s)."
                         % (fiche, version_fiche, ", ".join(codees)))
    return v


def _resultat(fiche, version, kwh, **details):
    d = {"kWh_cumac": float(kwh), "fiche": fiche, "version": version}
    d.update(details)
    return d


def _cle(table, cle, nom, fiche):
    """`choisir` insensible à la casse et aux espaces de bord."""
    if isinstance(cle, str):
        c = cle.strip()
        for k in table:
            if isinstance(k, str) and k.casefold() == c.casefold():
                return table[k]
    return choisir(table, cle, nom, fiche)


def _case(valeur, description, fiche):
    """Refuse une case « - » (None) d'un tableau de la fiche."""
    if valeur is None:
        raise ValueError("%s : la fiche ne donne aucune valeur (case « - ») "
                         "pour %s." % (fiche, description))
    return valeur


def _requis(valeur, nom, fiche):
    if valeur is None:
        raise ValueError("%s : paramètre %s manquant." % (fiche, nom))
    return valeur


def _entier(valeur, nom, fiche, strict=True):
    """Entier >= 1 (strict) ou >= 0 ; refuse bool, fractions et négatifs."""
    _requis(valeur, nom, fiche)
    if isinstance(valeur, bool):
        raise ValueError("%s : %s = %r, attendu un entier." % (fiche, nom,
                                                              valeur))
    try:
        x = float(valeur)
    except (TypeError, ValueError):
        raise ValueError("%s : %s = %r, attendu un entier." % (
            fiche, nom, valeur)) from None
    if not x.is_integer() or x < (1 if strict else 0):
        raise ValueError("%s : %s = %r, attendu un entier %s." % (
            fiche, nom, valeur, ">= 1" if strict else ">= 0"))
    return int(x)


def _somme_positive(total, noms, fiche):
    if total <= 0:
        raise ValueError("%s : au moins un des paramètres %s doit être "
                         "> 0." % (fiche, ", ".join(noms)))


def _nb_mois(valeur, nom, fiche):
    return _entier(valeur, nom, fiche, strict=True)


# Facteur correctif selon la durée annuelle d'utilisation du réseau :
# identique dans RES-CH-105 vA36-3 et RES-CH-106 vA60-4 (section 5), de
# 6 mois (0,50) à 12 mois (1,00), par mois entiers uniquement.
_FACTEUR_DUREE_RESEAU = {12: 1.00, 11: 0.92, 10: 0.83, 9: 0.75, 8: 0.67,
                         7: 0.58, 6: 0.50}

# Bassins de navigation des fiches fluviales (TRA-EQ-109, 110, 120,
# TRA-SE-106, 107).
_BASSINS = ("seine", "rhone", "nord_pas_de_calais", "rhin_moselle",
            "interbassin")


def _ligne_bassins(valeurs):
    return dict(zip(_BASSINS, valeurs))


# ---------------------------------------------------------------------------
# RÉSEAUX
# ---------------------------------------------------------------------------

_RES_CH_103_SECTEUR = {"bureaux": 210, "enseignement": 140, "sante": 200,
                       "commerces": 170, "hotellerie_restauration": 260,
                       "autres": 140}
_RES_CH_103_ZONE = {"H1": 1.1, "H2": 0.9, "H3": 0.6}


def RES_CH_103(secteur_activite, surface_chauffee, zone=None,
               departement=None, *, version_fiche=None):
    """RES-CH-103 — Réhabilitation d'un poste de livraison de chaleur d'un
    bâtiment tertiaire.

    Version codée : vA36-3. Source : PDF vA36-3, section 5.

    Formule : kWh cumac = montant(secteur) × coefficient(zone) × S

    * `secteur_activite` : 'bureaux' (210), 'enseignement' (140),
      'sante' (200), 'commerces' (170), 'hotellerie_restauration' (260),
      'autres' (140) — kWh cumac/m² ;
    * zone climatique : `zone` ('H1' 1,1 ; 'H2' 0,9 ; 'H3' 0,6) ou
      `departement` ;
    * `surface_chauffee` S (m²) : surface chauffée des bâtiments raccordés
      au poste réhabilité (prorata de puissance si plusieurs postes : à
      appliquer par l'appelant, cf. fiche).

    Non vérifié : éligibilité (pincement < 5 °C, remplacement de la totalité
    du primaire, professionnel).
    """
    f = "RES-CH-103"
    v = _version(f, version_fiche)
    m = _cle(_RES_CH_103_SECTEUR, secteur_activite, "secteur_activite", f)
    z = zone_climatique(zone, departement)
    s = positif(surface_chauffee, "surface_chauffee", f)
    return _resultat(f, v, m * _RES_CH_103_ZONE[z] * s, zone=z,
                     montant_m2=m, coefficient_zone=_RES_CH_103_ZONE[z])


_RES_CH_104_ZONE = {"H1": 18_300, "H2": 15_200, "H3": 11_200}


def RES_CH_104(nb_appartements, zone=None, departement=None, *,
               version_fiche=None):
    """RES-CH-104 — Réhabilitation d'un poste de livraison de chaleur d'un
    bâtiment résidentiel.

    Version codée : vA36-3. Source : PDF vA36-3, section 5.

    Formule : kWh cumac = montant(zone) × N, montant par appartement :
    H1 18 300 ; H2 15 200 ; H3 11 200.

    `nb_appartements` N : logements des bâtiments raccordés au poste
    réhabilité (prorata de puissance si plusieurs postes : à appliquer par
    l'appelant). Zone : `zone` ou `departement`.

    Non vérifié : éligibilité (pincement < 5 °C, remplacement complet du
    primaire, professionnel).
    """
    f = "RES-CH-104"
    v = _version(f, version_fiche)
    z = zone_climatique(zone, departement)
    n = _entier(nb_appartements, "nb_appartements", f)
    return _resultat(f, v, _RES_CH_104_ZONE[z] * n, zone=z,
                     montant_appartement=_RES_CH_104_ZONE[z])


_RES_CH_105_DN = {32: 3_200, 40: 3_500, 50: 3_900, 65: 4_500, 80: 5_000,
                  100: 5_800, 125: 6_500, 150: 7_200, 175: 8_000,
                  200: 8_700, 250: 10_000, 300: 11_300, 350: 12_600,
                  400: 13_800, 450: 14_900, 500: 16_100, 550: 17_300,
                  600: 18_400, 700: 20_700, 800: 22_900, 900: 25_300,
                  1000: 27_800}


def RES_CH_105(dn, longueur, duree_utilisation_mois, *, version_fiche=None):
    """RES-CH-105 — Passage d'un réseau de chaleur en basse température.

    Version codée : vA36-3. Source : PDF vA36-3, section 5.

    Formule, pour UNE portion de canalisation aller de diamètre DN et de
    longueur L : kWh cumac = montant(DN) × facteur(durée) × L.

    * `dn` : diamètre nominal INITIAL, parmi 32, 40, 50, 65, 80, 100, 125,
      150, 175, 200, 250, 300, 350, 400, 450, 500, 550, 600, 700, 800, 900,
      1000 (kWh cumac/m : 3 200 à 27 800). Aucun DN intermédiaire : la fiche
      n'en prévoit pas ;
    * `duree_utilisation_mois` : 6 à 12 mois entiers (facteur 0,50 à 1,00) ;
    * `longueur` L en m.

    Le montant de l'opération est la SOMME sur les portions : appeler la
    fonction une fois par portion.

    Non vérifié : éligibilité (TMS < 120 °C, réseau existant depuis > 1 an).
    """
    f = "RES-CH-105"
    v = _version(f, version_fiche)
    d = _entier(dn, "dn", f)
    m = _cle(_RES_CH_105_DN, d, "dn", f)
    k = _cle(_FACTEUR_DUREE_RESEAU,
             _nb_mois(duree_utilisation_mois, "duree_utilisation_mois", f),
             "duree_utilisation_mois", f)
    lg = positif(longueur, "longueur", f)
    return _resultat(f, v, m * k * lg, montant_m=m, facteur_duree=k)


_RES_CH_106_DN = (32, 40, 50, 60, 65, 80, 100, 125, 150, 175, 200, 250, 300,
                  350, 400)   # 400 représente la ligne « ≥ 400 »
_RES_CH_106_MONTANTS = {
    # norme -> fluide -> montants dans l'ordre de _RES_CH_106_DN
    "classe_4": {
        "eau_chaude": (3_300, 3_800, 4_500, 5_000, 5_300, 6_000, 6_800,
                       7_600, 8_400, 9_100, 9_800, 11_100, 12_300, 13_400,
                       14_600),
        "eau_surchauffee": (5_000, 5_900, 6_800, 7_700, 8_100, 9_100,
                            10_400, 11_700, 12_900, 14_000, 15_100, 17_000,
                            18_800, 20_600, 22_400),
        "vapeur": (8_700, 10_800, 13_000, None, 13_600, 15_900, 19_700,
                   21_400, 24_900, 28_400, 31_700, 38_400, 41_600, 43_000,
                   44_800),
    },
    "series_1_2_3": {
        "eau_chaude": (3_800, 4_400, 4_900, 5_400, 5_700, 6_500, 7_500,
                       8_300, 9_100, 10_100, 11_000, 12_900, 14_300, 16_200,
                       17_800),
        "eau_surchauffee": (5_800, 6_700, 7_600, 8_300, 8_700, 10_000,
                            11_500, 12_800, 14_000, 15_500, 16_900, 19_900,
                            22_000, 24_900, 27_300),
        "vapeur": (8_700, 10_800, 13_000, None, 13_600, 15_900, 19_700,
                   21_400, 24_900, 28_400, 31_700, 38_400, 41_600, 43_000,
                   44_800),
    },
}


def RES_CH_106(norme_isolation, fluide, dn, longueur, duree_utilisation_mois,
               *, version_fiche=None):
    """RES-CH-106 — Mise en place d'un calorifugeage des canalisations d'un
    réseau de chaleur.

    Version codée : vA60-4. Source : PDF vA60-4, section 5 (deux tableaux).

    Formule, pour UN élément de canalisation :
    kWh cumac = L × facteur(durée) × montant(norme, fluide, DN).

    * `norme_isolation` : 'classe_4' (classe d'isolation 4 de
      NF EN 12828) ou 'series_1_2_3' (séries 1, 2 et 3 de NF EN 253) ;
    * `fluide` : 'eau_chaude', 'eau_surchauffee', 'vapeur' ;
    * `dn` (mm) : 32, 40, 50, 60, 65, 80, 100, 125, 150, 175, 200, 250,
      300, 350, ou toute valeur >= 400 (ligne « ≥ 400 »). Un DN
      intermédiaire < 400 est refusé : la phrase « extrapolation linéaire »
      de la fiche porte sur le tableau Umax (éligibilité), pas sur les
      montants. Vapeur DN 60 : case « - » -> ValueError ;
    * `duree_utilisation_mois` : 6 à 12 mois entiers (facteur 0,50 à 1,00) ;
    * `longueur` L en m.

    Le montant de l'opération est la SOMME sur les éléments.

    Non vérifié : éligibilité (λ ≤ 0,06 W/m.K, Umax, canalisations aller /
    retour selon le fluide, au moins deux abonnés).
    """
    f = "RES-CH-106"
    v = _version(f, version_fiche)
    table = _cle(_RES_CH_106_MONTANTS, norme_isolation, "norme_isolation", f)
    ligne = _cle(table, fluide, "fluide", f)
    d = _entier(dn, "dn", f)
    if d >= 400:
        i = len(_RES_CH_106_DN) - 1
    elif d in _RES_CH_106_DN:
        i = _RES_CH_106_DN.index(d)
    else:
        raise ValueError("%s : dn = %r absent du tableau (valeurs admises : "
                         "%s, ou >= 400)." % (f, dn, ", ".join(
                             str(x) for x in _RES_CH_106_DN[:-1])))
    m = _case(ligne[i], "fluide %r, DN %r" % (fluide, dn), f)
    k = _cle(_FACTEUR_DUREE_RESEAU,
             _nb_mois(duree_utilisation_mois, "duree_utilisation_mois", f),
             "duree_utilisation_mois", f)
    lg = positif(longueur, "longueur", f)
    return _resultat(f, v, lg * k * m, montant_m=m, facteur_duree=k)


def RES_CH_108(chaleur_nette_kwh_an, *, version_fiche=None):
    """RES-CH-108 — Récupération de chaleur fatale pour valorisation vers un
    réseau de chaleur ou vers un tiers (France métropolitaine).

    Version codée : vA53-4. Source : PDF vA53-4, section 5.

    Formule : kWh cumac = Q × 14,134, avec Q la quantité de chaleur nette
    utilisée ou valorisée (kWh/an).

    Vérifié (section 3) : Q strictement inférieure à 12 GWh/an, sinon
    ValueError. Non vérifié : le reste de l'éligibilité (étude préalable,
    contrat, abrogation au 1er octobre 2028).
    """
    f = "RES-CH-108"
    v = _version(f, version_fiche)
    q = positif(chaleur_nette_kwh_an, "chaleur_nette_kwh_an", f)
    if q >= 12e6:
        raise ValueError("%s : chaleur nette valorisée %r kWh/an >= 12 GWh/an"
                         " ; la fiche exige strictement moins." % (f, q))
    return _resultat(f, v, q * 14.134)


def RES_EC_104(nb_luminaires_gradation=0, nb_luminaires_gradation_detection=0,
               *, version_fiche=None):
    """RES-EC-104 — Rénovation d'éclairage extérieur.

    Version codée : vA77-3. Source : PDF vA77-3, section 5.

    Formule : kWh cumac = 4 000 × N1 + 5 600 × N2
    * N1 = `nb_luminaires_gradation` (fonctionnement avec gradation seule) ;
    * N2 = `nb_luminaires_gradation_detection` (gradation et détection de
      présence).
    La fiche donne deux cas ; une opération mêlant les deux est la somme.

    Non vérifié : éligibilité (bénéficiaire public, efficacité ≥ 135 ou
    110 lm/W, L90B50 ≥ 100 000 h, IP65, non-cumul avec RES-EC-103,
    engagement avant le 1er janvier 2030).
    """
    f = "RES-EC-104"
    v = _version(f, version_fiche)
    n1 = _entier(nb_luminaires_gradation, "nb_luminaires_gradation", f,
                 strict=False)
    n2 = _entier(nb_luminaires_gradation_detection,
                 "nb_luminaires_gradation_detection", f, strict=False)
    _somme_positive(n1 + n2, ("nb_luminaires_gradation",
                              "nb_luminaires_gradation_detection"), f)
    return _resultat(f, v, 4_000 * n1 + 5_600 * n2)


# ---------------------------------------------------------------------------
# TRANSPORT — équipements (TRA-EQ)
# ---------------------------------------------------------------------------

_TRA_EQ_103 = {"M1": 1_600, "N1": 2_700, "N2": 27_000, "N3": 27_000,
               "M2": 19_900, "M3": 19_900}


def TRA_EQ_103(categorie_vehicule, nb_vehicules, *, version_fiche=None):
    """TRA-EQ-103 — Télématique embarquée pour le suivi de la conduite d'un
    véhicule.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = montant(catégorie) × N.
    `categorie_vehicule` : 'M1' (1 600), 'N1' (2 700), 'N2' ou 'N3'
    (27 000, ligne « N2 et N3 »), 'M2' ou 'M3' (19 900, ligne « M2 et M3 »).
    Pour une flotte mixte, sommer un appel par catégorie.

    Non vérifié : éligibilité (données minimales, immatriculation en France,
    location ≥ 24 mois).
    """
    f = "TRA-EQ-103"
    v = _version(f, version_fiche)
    m = _cle(_TRA_EQ_103, categorie_vehicule, "categorie_vehicule", f)
    n = _entier(nb_vehicules, "nb_vehicules", f)
    return _resultat(f, v, m * n, montant_vehicule=m)


def TRA_EQ_104(volume_diesel_l=0, fuel_economy_diesel_pct=None,
               volume_essence_l=0, fuel_economy_essence_pct=None,
               volume_mixte_l=0, fuel_economy_mixte_pct=None, *,
               version_fiche=None):
    """TRA-EQ-104 — Lubrifiant économiseur d'énergie pour véhicules légers.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 33·X1·Y1 + 19,4·X2·Y2 + 29,1·X3·Y3
    * X (litres) : volume de lubrifiant (1 diesel, 2 essence, 3 mixte) ;
    * Y (%) : performance « Fuel Economy » ; 1,5 % s'écrit Y = 1,5.
    Chaque Y est exigé dès que le volume associé est > 0.

    Non vérifié : éligibilité (normes d'essai, véhicules M1).
    """
    f = "TRA-EQ-104"
    v = _version(f, version_fiche)
    total = 0.0
    volumes = 0.0
    for coef, x, y, nx, ny in (
            (33.0, volume_diesel_l, fuel_economy_diesel_pct,
             "volume_diesel_l", "fuel_economy_diesel_pct"),
            (19.4, volume_essence_l, fuel_economy_essence_pct,
             "volume_essence_l", "fuel_economy_essence_pct"),
            (29.1, volume_mixte_l, fuel_economy_mixte_pct,
             "volume_mixte_l", "fuel_economy_mixte_pct")):
        xv = positif(x, nx, f, strict=False)
        if xv > 0:
            total += coef * xv * positif(_requis(y, ny, f), ny, f)
        volumes += xv
    _somme_positive(volumes, ("volume_diesel_l", "volume_essence_l",
                              "volume_mixte_l"), f)
    return _resultat(f, v, total)


def TRA_EQ_106(kilometrage_annuel_moyen, nb_pneus_classe_a=0,
               nb_pneus_classe_b=0, nb_pneus_classe_c=0, *,
               version_fiche=None):
    """TRA-EQ-106 — Pneus de véhicules légers à basse résistance au
    roulement.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = (0,011·NA + 0,008·NB + 0,006·NC) × Y
    * NA, NB, NC : nombre de pneumatiques de classe d'efficacité en
      carburant A, B, C ;
    * Y = `kilometrage_annuel_moyen` (km) des véhicules M1/N1 de la flotte
      (année calendaire précédant la demande).

    Non vérifié : éligibilité (adhérence sol mouillé ≥ C, flotte
    professionnelle, écart de dates ≤ 6 mois).
    """
    f = "TRA-EQ-106"
    v = _version(f, version_fiche)
    na = _entier(nb_pneus_classe_a, "nb_pneus_classe_a", f, strict=False)
    nb = _entier(nb_pneus_classe_b, "nb_pneus_classe_b", f, strict=False)
    nc = _entier(nb_pneus_classe_c, "nb_pneus_classe_c", f, strict=False)
    _somme_positive(na + nb + nc, ("nb_pneus_classe_a", "nb_pneus_classe_b",
                                   "nb_pneus_classe_c"), f)
    y = positif(kilometrage_annuel_moyen, "kilometrage_annuel_moyen", f)
    return _resultat(f, v, (0.011 * na + 0.008 * nb + 0.006 * nc) * y)


_TRA_EQ_109_GA = _ligne_bassins((3.4, 3.3, 3.2, 2.7, 3.1))


def TRA_EQ_109(bassin_navigation, tkm_releve, *, version_fiche=None):
    """TRA-EQ-109 — Barge fluviale.

    Version codée : vA17-1. Source : PDF vA17-1, section 5.

    Formule : kWh cumac = Ga × TK, TK = t.km relevées sur 6 mois au plus × 2.
    * `bassin_navigation` : 'seine' (3,4), 'rhone' (3,3),
      'nord_pas_de_calais' (3,2), 'rhin_moselle' (2,7), 'interbassin' (3,1)
      — kWh cumac/t.km ;
    * `tkm_releve` : t.km du RELEVÉ (≤ 6 mois) ; la fonction le multiplie
      par 2 comme l'écrit la fiche.

    Non vérifié : durée du relevé, éligibilité.
    """
    f = "TRA-EQ-109"
    v = _version(f, version_fiche)
    ga = _cle(_TRA_EQ_109_GA, bassin_navigation, "bassin_navigation", f)
    tk = 2 * positif(tkm_releve, "tkm_releve", f)
    return _resultat(f, v, ga * tk, Ga=ga, TK=tk)


_TRA_EQ_110_GA = {
    "freycinet": _ligne_bassins((1.2, 0.8, 1.2, 0.6, 0.9)),
    "campinois": _ligne_bassins((1.5, 1.3, 1.5, 0.7, 1.2)),
    "dek": _ligne_bassins((1.9, 1.7, 1.7, 1.1, 1.6)),
    "rhk": _ligne_bassins((3.1, 3.0, 2.0, 1.5, 2.5)),
    "grand_rhenan": _ligne_bassins((3.3, 3.1, 2.2, 2.0, 2.7)),
}


def TRA_EQ_110(type_automoteur, bassin_navigation, tkm_releve, *,
               version_fiche=None):
    """TRA-EQ-110 — Automoteur fluvial.

    Version codée : vA19-1. Source : PDF vA19-1, section 5.

    Formule : kWh cumac = Ga(type, bassin) × TK, TK = t.km relevées (≤ 6
    mois) × 2.
    * `type_automoteur` : 'freycinet' (350 t), 'campinois' (600 t),
      'dek' (1000 t), 'rhk' (1350 t), 'grand_rhenan' (2500 t) ;
    * `bassin_navigation` : 'seine', 'rhone', 'nord_pas_de_calais',
      'rhin_moselle', 'interbassin' ;
    * `tkm_releve` : t.km du relevé ; multiplié par 2 ici.

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-110"
    v = _version(f, version_fiche)
    ligne = _cle(_TRA_EQ_110_GA, type_automoteur, "type_automoteur", f)
    ga = _cle(ligne, bassin_navigation, "bassin_navigation", f)
    tk = 2 * positif(tkm_releve, "tkm_releve", f)
    return _resultat(f, v, ga * tk, Ga=ga, TK=tk)


def TRA_EQ_111(rg_pondere, *, version_fiche=None):
    """TRA-EQ-111 — Groupe frigorifique autonome à haute efficacité
    énergétique pour camions, semi-remorques, remorques et caisses mobiles
    frigorifiques.

    Version codée : vA24-1. Source : PDF vA24-1, section 5.

    Formule : kWh cumac = 187 700 × (Rg_pondéré − 1,93), pour UN véhicule
    équipé (la fiche n'écrit pas de facteur N).
    `rg_pondere` (kWh frigorifiques/l de gazole) : pondération 14 / 6 / 56 /
    24 % des quatre mesures définies en section 3 (à fournir déjà pondéré).

    Vérifié : Rg_pondéré > 1,93 (sinon ValueError : le montant serait
    nul ou négatif, et la fiche l'exige). Non vérifié : le reste de
    l'éligibilité (rapports ATP, véhicule neuf, location ≥ 24 mois).
    """
    f = "TRA-EQ-111"
    v = _version(f, version_fiche)
    rg = float(_requis(rg_pondere, "rg_pondere", f))
    if not rg > 1.93:
        raise ValueError("%s : rg_pondere = %r, la fiche exige Rg_pondéré > "
                         "1,93 kWh frigorifiques/l." % (f, rg_pondere))
    return _resultat(f, v, 187_700 * (rg - 1.93))


def TRA_EQ_113(volume_lubrifiant_m3, y1_pct, y2_pct, *, version_fiche=None):
    """TRA-EQ-113 — Lubrifiant économiseur d'énergie pour des véhicules de
    transport de personnes ou de marchandises.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 38 700 × X × Y, avec Y = Y2 − Y1 (en %, 1,5 % s'écrit
    1,5).
    * `volume_lubrifiant_m3` X (m³) ;
    * `y1_pct` : économie de l'huile de référence 15W-40 ACEA E7 vs huile
      étalon OM501FE (attendue négative) ;
    * `y2_pct` : économie de l'huile testée vs huile étalon (attendue
      positive).
    Y ≤ 0 -> ValueError.

    Non vérifié : protocole d'essai, éligibilité.
    """
    f = "TRA-EQ-113"
    v = _version(f, version_fiche)
    x = positif(volume_lubrifiant_m3, "volume_lubrifiant_m3", f)
    y = float(_requis(y2_pct, "y2_pct", f)) - float(_requis(y1_pct, "y1_pct",
                                                             f))
    if y <= 0:
        raise ValueError("%s : Y = Y2 − Y1 = %r %% doit être > 0." % (f, y))
    return _resultat(f, v, 38_700 * x * y, Y_pct=y)


def _masse_vul(masse, valeurs, fiche):
    """Tranches de masse en ordre de marche des VUL N1/N2 (≤ 1,55 t ;
    > 1,55 et ≤ 2 t ; > 2 t)."""
    m = positif(_requis(masse, "masse_ordre_marche_t", fiche),
                "masse_ordre_marche_t", fiche)
    if m > 12:
        # règlement (UE) 2018/858, art. 4 : un N2 ne dépasse pas 12 t
        raise ValueError("%s : masse_ordre_marche_t = %r ; la masse est en "
                         "TONNES (1 500 kg -> 1.5) et un véhicule N1 ou N2 ne "
                         "dépasse pas 12 t." % (fiche, masse))
    return tranche(m, ((None, 1.55, valeurs[0], "(]"),
                       (1.55, 2.0, valeurs[1], "(]"),
                       (2.0, None, valeurs[2], "()")),
                   "masse_ordre_marche_t", fiche)


_CATEGORIE_VL = {"M1": "M1", "N1": "N", "N2": "N", "N1_N2": "N"}


def _vehicule_leger(fiche, table, origine, categorie_vehicule, masse):
    o = _cle(table, origine, "origine", fiche)
    c = _cle(_CATEGORIE_VL, categorie_vehicule, "categorie_vehicule", fiche)
    if c == "M1":
        return o["M1"]
    return _masse_vul(masse, o["N"], fiche)


def _vl_sans_masse(fiche, table, origine, categorie_vehicule):
    """Versions 2025 (A65-x à A76-x) : une seule valeur pour les VUL N1/N2,
    sans tranche de masse."""
    o = _cle(table, origine, "origine", fiche)
    c = _cle(_CATEGORIE_VL, categorie_vehicule, "categorie_vehicule", fiche)
    return o[c]


def _remplacement_a16_1(fiche, montant, origine, categorie_vehicule,
                        emission_co2_g_km, n):
    """vA16-1 (« Remplacement de véhicules par des véhicules neufs
    performants ») : montant x (116 - E) x N, catégorie M1 seule."""
    if origine is not None and _cle({"neuf": "neuf", "retrofit": "retrofit"},
                                    origine, "origine", fiche) != "neuf":
        raise ValueError("%s vA16-1 : seuls les véhicules neufs sont visés "
                         "(origine = %r)." % (fiche, origine))
    _cle({"M1": "M1"}, _requis(categorie_vehicule, "categorie_vehicule",
                               fiche), "categorie_vehicule (vA16-1)", fiche)
    e = float(_requis(emission_co2_g_km, "emission_co2_g_km", fiche))
    if e < 0 or e > 116:
        raise ValueError("%s vA16-1 : emission_co2_g_km = %r ; la formule "
                         "montant x (116 - E) n'est positive que pour "
                         "0 <= E <= 116 gCO2/km." % (fiche, emission_co2_g_km))
    return montant * (116 - e) * n


_TRA_EQ_114 = {"neuf": {"M1": 74_200, "N": (116_000, 125_400, 172_600)},
               "retrofit": {"M1": 59_800, "N": (93_400, 101_000, 139_000)}}

#: vA65-2, vA68-3, vA76-4 (PDF, section 5, lu sur l'image) : montant par
#: véhicule selon le bénéficiaire. 'personne_morale_parc_100' : colonnes
#: « années 2025 et 2026 » / « à compter de 2027 ».
_TRA_EQ_114_2025 = {
    "standard": {"neuf": {"M1": 74_200, "N": 156_800},
                 "retrofit": {"M1": 59_800, "N": 126_300}},
    "personne_morale_parc_100": {
        "neuf": {"M1": (59_400, 44_500), "N": (125_400, 94_100)},
        "retrofit": {"M1": (47_800, 35_900), "N": (101_100, 75_800)}},
    "collectivite_parc_20": {"neuf": {"M1": 44_500, "N": 94_100},
                             "retrofit": {"M1": 35_900, "N": 75_800}},
}


def TRA_EQ_114(origine=None, categorie_vehicule=None, nb_vehicules=None,
               masse_ordre_marche_t=None, *, type_beneficiaire=None,
               annee=None, emission_co2_g_km=None, version_fiche=None):
    """TRA-EQ-114 — Achat ou location d'un véhicule léger électrique neuf ou
    rétrofit électrique d'un véhicule léger, par une collectivité locale ou
    une autre personne morale.

    Version codée : vA83-5. Source : PDF vA83-5, section 5.

    Formule : kWh cumac = montant(origine, catégorie, masse) × N.
    * `origine` : 'neuf' ou 'retrofit' ;
    * `categorie_vehicule` : 'M1', ou 'N1' / 'N2' / 'N1_N2' (VUL N1 ou N2
      bénéficiant de la dérogation de poids) ;
    * `masse_ordre_marche_t` (tonnes, exigée pour N1/N2) : ≤ 1,55 ;
      ]1,55 ; 2] ; > 2.
    Montants neuf : M1 74 200 ; VUL 116 000 / 125 400 / 172 600.
    Rétrofit : M1 59 800 ; VUL 93 400 / 101 000 / 139 000.

    Versions antérieures codées (PDF lus sur l'image, section 5) :

    * vA16-1 (29/06/2015 - 31/12/2024), « Remplacement de véhicules par des
      véhicules neufs performants » : 380 x (116 - E) x N, catégorie M1
      seule ; `emission_co2_g_km` = E, moyenne des émissions de CO2 des
      véhicules acquis ou loués (gCO2/km), exigée ; E > 116 -> ValueError
      (montant négatif) ;
    * vA65-2 (01/01 - 27/05/2025), vA68-3 (28/05 - 30/09/2025) et vA76-4
      (01/10/2025 - 31/05/2026, section 5 reformulée, coefficients
      identiques à vA68-3) : montant par véhicule x N, SANS tranche de
      masse, selon `type_beneficiaire` (exigé) :
      - 'standard' : neuf M1 74 200 / VUL 156 800 ; rétrofit 59 800 /
        126 300 ;
      - 'personne_morale_parc_100' (renvoi * : parc > 100 véhicules ;
        vA68-3 et suivantes : « hors collectivité locale ») : colonnes
        « années 2025 et 2026 » / « à compter de 2027 », choisies par
        `annee` (exigée) : neuf M1 59 400 / 44 500, VUL 125 400 / 94 100 ;
        rétrofit M1 47 800 / 35 900, VUL 101 100 / 75 800. La fiche ne dit
        pas quelle date fixe l'année : `annee` est laissée à l'appelant ;
      - 'collectivite_parc_20' (renvoi ** : collectivité, parc > 20
        véhicules) : neuf 44 500 / 94 100 ; rétrofit 35 900 / 75 800 ;
      - 'loueur_vendeur' : même ligne que 'collectivite_parc_20', à partir
        de vA68-3 seulement (vA65-2 ne rattache ni le loueur ni le vendeur
        à cette ligne : ValueError).

    Non vérifié : éligibilité (bénéficiaire personne morale, durée de
    location, dérogation de poids).
    """
    f = "TRA-EQ-114"
    v = _version(f, version_fiche)
    n = _entier(nb_vehicules, "nb_vehicules", f)
    if v == "A16-1":
        return _resultat(f, v, _remplacement_a16_1(
            f, 380, origine, categorie_vehicule, emission_co2_g_km, n),
            emission_co2_g_km=float(emission_co2_g_km))
    if v in ("A65-2", "A68-3", "A76-4"):
        types = {k: k for k in _TRA_EQ_114_2025}
        if v != "A65-2":
            types["loueur_vendeur"] = "collectivite_parc_20"
        t = _cle(types, _requis(type_beneficiaire, "type_beneficiaire", f),
                 "type_beneficiaire (v%s)" % v, f)
        m = _vl_sans_masse(f, _TRA_EQ_114_2025[t], origine,
                           categorie_vehicule)
        if t == "personne_morale_parc_100":
            a = _entier(_requis(annee, "annee", f), "annee", f)
            if a < 2025:
                raise ValueError("%s v%s : annee = %d ; la fiche ne donne de "
                                 "montant que pour 2025-2026 et à compter "
                                 "de 2027." % (f, v, a))
            m = m[0] if a <= 2026 else m[1]
        return _resultat(f, v, m * n, montant_vehicule=m,
                         type_beneficiaire=t)
    m = _vehicule_leger(f, _TRA_EQ_114, origine, categorie_vehicule,
                        masse_ordre_marche_t)
    return _resultat(f, v, m * n, montant_vehicule=m)


def TRA_EQ_115(nb_vehicules, *, version_fiche=None):
    """TRA-EQ-115 — Véhicule de transport de marchandises optimisé.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 181 300 × N (véhicules neufs optimisés).

    Non vérifié : éligibilité (critères d'optimisation du véhicule).
    """
    f = "TRA-EQ-115"
    v = _version(f, version_fiche)
    return _resultat(f, v, 181_300 * _entier(nb_vehicules, "nb_vehicules",
                                             f))


_TRA_EQ_117 = {"neuf": {"M1": 49_100, "N": (70_200, 75_800, 104_400)},
               "retrofit": {"M1": 39_500, "N": (56_500, 61_100, 84_100)}}
#: vA65-2, vA72-4, vA76-5 (PDF, section 5, lu sur l'image).
_TRA_EQ_117_2025 = {"neuf": {"M1": 49_100, "N": 94_800},
                    "retrofit": {"M1": 39_500, "N": 76_400}}


def TRA_EQ_117(origine=None, categorie_vehicule=None,
               masse_ordre_marche_t=None, nb_vehicules=1, *,
               emission_co2_g_km=None, version_fiche=None):
    """TRA-EQ-117 — Achat ou location d'un véhicule léger électrique neuf ou
    rétrofit électrique d'un véhicule léger par des personnes physiques.

    Version codée : vA83-6. Source : PDF vA83-6, section 5.

    Formule : kWh cumac = montant(origine, catégorie, masse) par véhicule.
    Le tableau de la fiche ne comporte PAS de colonne « nombre de véhicules »
    (contrairement à TRA-EQ-114) : `nb_vehicules` (défaut 1) multiplie le
    montant « par véhicule » ; c'est la seule lecture du mot « par véhicule ».
    * `origine` : 'neuf' ou 'retrofit' ;
    * `categorie_vehicule` : 'M1', ou 'N1' / 'N2' / 'N1_N2' ;
    * `masse_ordre_marche_t` (t, exigée pour N1/N2) : ≤ 1,55 ; ]1,55 ; 2] ;
      > 2.
    Neuf : M1 49 100 ; VUL 70 200 / 75 800 / 104 400.
    Rétrofit : M1 39 500 ; VUL 56 500 / 61 100 / 84 100.

    Versions antérieures codées (PDF lus sur l'image, section 5) :

    * vA16-1 (29/06/2015 - 31/12/2024), « Remplacement de véhicules par des
      véhicules neufs performants » : 340 x (116 - E) par véhicule
      (déclaration par véhicule, E = émission du véhicule) ou x N
      (déclaration groupée, E = moyenne des véhicules) ; catégorie M1
      seule ; `emission_co2_g_km` = E exigée ; E > 116 -> ValueError ;
    * vA65-2 (01/01 - 27/05/2025), vA72-4 (01/07 - 30/09/2025) et vA76-5
      (01/10/2025 - 31/05/2026 ; ces deux-là reformulent la section 5 en
      nommant M1 / N1 / N2, coefficients identiques à vA65-2) : un montant
      par catégorie, SANS tranche de masse : neuf M1 49 100, VUL 94 800 ;
      rétrofit M1 39 500, VUL 76 400.
    vA68-3 (28/05 - 30/06/2025) n'est pas codée (PDF non récupéré) : calcul
    selon la dernière version et `VersionFicheWarning`.

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-117"
    v = _version(f, version_fiche)
    n = _entier(nb_vehicules, "nb_vehicules", f)
    if v == "A16-1":
        return _resultat(f, v, _remplacement_a16_1(
            f, 340, origine, categorie_vehicule, emission_co2_g_km, n),
            emission_co2_g_km=float(emission_co2_g_km))
    if v in ("A65-2", "A72-4", "A76-5"):
        m = _vl_sans_masse(f, _TRA_EQ_117_2025, origine, categorie_vehicule)
        return _resultat(f, v, m * n, montant_vehicule=m)
    m = _vehicule_leger(f, _TRA_EQ_117, origine, categorie_vehicule,
                        masse_ordre_marche_t)
    return _resultat(f, v, m * n, montant_vehicule=m)


# G en kWh cumac/m³/navire pour 1 % : longueur -> (façade, art).
# Colonnes : Manche T/D, Atlantique T/D, Méditerranée T/D, DOM T/D.
_TRA_EQ_118_LIGNES = (
    (None, 12, (10_100, 4_500, 12_700, 3_700, 7_400, 1_100, 11_300, 2_600)),
    (12, 16, (12_400, 6_000, 14_000, 6_100, 13_200, 6_100, 0, 6_100)),
    (16, 20, (13_700, 5_700, 18_500, 6_100, 19_100, 3_600, 17_400, 5_800)),
    (20, 24, (20_300, 5_800, 18_900, 6_400, 13_600, 6_200, 18_800, 6_200)),
    (24, None, (23_700, 0, 29_500, 7_900, 16_800, 6_500, 22_900, 7_000)),
)
_TRA_EQ_118_COLONNE = {("manche", "trainants"): 0, ("manche", "dormants"): 1,
                       ("atlantique", "trainants"): 2,
                       ("atlantique", "dormants"): 3,
                       ("mediterranee", "trainants"): 4,
                       ("mediterranee", "dormants"): 5,
                       ("dom", "trainants"): 6, ("dom", "dormants"): 7}


def TRA_EQ_118(navires, gain_pct, *, version_fiche=None):
    """TRA-EQ-118 — Lubrifiant économiseur d'énergie pour la pêche
    professionnelle.

    Version codée : vA15-1. Source : PDF vA15-1, section 5.

    Formule : kWh cumac = Y × Σi (Gi × Xi)
    * `gain_pct` Y : gain de consommation en % (1,5 % s'écrit 1,5) ;
    * `navires` : itérable de dicts {'facade': 'manche' | 'atlantique' |
      'mediterranee' | 'dom', 'art': 'trainants' | 'dormants',
      'longueur': L en m (longueur de coque, acte de francisation),
      'volume_m3': Xi} ;
    * Gi (kWh cumac/m³/navire pour 1 %) : tableau façade × art × tranche de
      longueur (L < 12 ; 12 ≤ L < 16 ; 16 ≤ L < 20 ; 20 ≤ L < 24 ; 24 ≤ L).

    Écart connu, écrit plutôt que masqué : la fiche porte deux cases à 0
    (Manche arts dormants L ≥ 24 m ; DOM arts traînants 12 ≤ L < 16 m). Ce 0
    est la valeur ÉCRITE par la fiche, rendu tel quel (clé `G` du détail).

    Non vérifié : protocole de test de l'annexe, éligibilité.
    """
    f = "TRA-EQ-118"
    v = _version(f, version_fiche)
    y = positif(_requis(gain_pct, "gain_pct", f), "gain_pct", f)
    liste = list(_requis(navires, "navires", f))
    if not liste:
        raise ValueError("%s : navires vide." % f)
    somme = 0.0
    details = []
    for nav in liste:
        try:
            facade, art = nav["facade"], nav["art"]
            lg, vol = nav["longueur"], nav["volume_m3"]
        except (KeyError, TypeError):
            raise ValueError("%s : chaque navire est un dict avec les clés "
                             "'facade', 'art', 'longueur', 'volume_m3'." % f
                             ) from None
        col = _cle(_TRA_EQ_118_COLONNE,
                   (str(facade).strip().lower(), str(art).strip().lower()),
                   "(facade, art)", f)
        lg = positif(lg, "longueur", f)
        ligne = tranche(lg, [(b, h, l) for b, h, l in _TRA_EQ_118_LIGNES],
                        "longueur", f)
        g = ligne[col]
        x = positif(vol, "volume_m3", f)
        somme += g * x
        details.append({"G": g, "volume_m3": x})
    return _resultat(f, v, y * somme, navires=details)


def TRA_EQ_119(type_acquisition, gain, volume_auxiliaire_m3=None,
               concentration=None, volume_carburant_m3=None, *,
               version_fiche=None):
    """TRA-EQ-119 — Optimisation de la combustion et de la propreté des
    moteurs Diesel.

    Version codée : vA17-2. Source : PDF vA17-2, section 5.

    Formules :
    * `type_acquisition` = 'auxiliaire' : kWh cumac = 9 700 × X / Z × Y,
      X = `volume_auxiliaire_m3`, Z = `concentration` (litres d'auxiliaire /
      litres de gazole traités), 0 < Z < 1 exigé ;
    * `type_acquisition` = 'carburant_traite' : kWh cumac = 9 700 × W × Y,
      W = `volume_carburant_m3`.
    `gain` Y est une FRACTION (3 % s'écrit 0,03, exemple de la fiche) ;
    0 < Y < 1 exigé.

    Non vérifié : éligibilité (preuve du gain).
    """
    f = "TRA-EQ-119"
    v = _version(f, version_fiche)
    t = _cle({"auxiliaire": "auxiliaire",
              "carburant_traite": "carburant_traite"},
             type_acquisition, "type_acquisition", f)
    y = positif(_requis(gain, "gain", f), "gain", f)
    if y >= 1:
        raise ValueError("%s : gain = %r ; Y est une fraction (3 %% -> "
                         "0,03)." % (f, gain))
    if t == "auxiliaire":
        x = positif(_requis(volume_auxiliaire_m3, "volume_auxiliaire_m3", f),
                    "volume_auxiliaire_m3", f)
        z = positif(_requis(concentration, "concentration", f),
                    "concentration", f)
        if z >= 1:
            raise ValueError("%s : concentration = %r ; Z est le rapport "
                             "litres d'auxiliaire / litres de gazole traités, "
                             "inférieur à 1 (1 L pour 1 000 L -> 0.001)."
                             % (f, concentration))
        return _resultat(f, v, 9_700 * x / z * y)
    w = positif(_requis(volume_carburant_m3, "volume_carburant_m3", f),
                "volume_carburant_m3", f)
    return _resultat(f, v, 9_700 * w * y)


# Tranches de port en lourd M (t) et de puissance P (kW) des fiches fluviales.
def _tranches_m(lignes, bas_premiere):
    """lignes : 5 lignes de bassins, bornes 400/650/1000/1500 (bas exclu,
    haut inclus) ; `bas_premiere` : borne basse exclue de la 1re tranche
    (None = pas de borne)."""
    bornes = ((bas_premiere, 400), (400, 650), (650, 1000), (1000, 1500),
              (1500, None))
    return [(b, h, ligne, "(]" if h is not None else "()")
            for (b, h), ligne in zip(bornes, lignes)]


def _tranches_p(lignes):
    return [(295, 590, lignes[0], "[]"), (590, 880, lignes[1], "(]"),
            (880, None, lignes[2], "()")]


_TRA_EQ_120_GA = _tranches_m((
    _ligne_bassins((0.93, 1.06, 0.94, 1.11, 1.02)),
    _ligne_bassins((0.86, 0.93, 0.87, 1.10, 0.95)),
    _ligne_bassins((0.75, 0.80, 0.80, 0.97, 0.83)),
    _ligne_bassins((0.41, 0.45, 0.73, 0.85, 0.59)),
    _ligne_bassins((0.37, 0.42, 0.68, 0.73, 0.52))), 250)
_TRA_EQ_120_GP = _tranches_p((
    _ligne_bassins((460, 490, 360, None, 440)),
    _ligne_bassins((710, 750, 500, None, 650)),
    _ligne_bassins((900, 870, 700, 1_500, 980))))


def _fluvial(f, v, type_unite, bassin_navigation, port_en_lourd_t,
             puissance_kw, tkm_releve, km_releve, table_m, table_p,
             barge=None, facteur=1.0):
    t = _cle({"automoteur": "automoteur", "pousseur": "pousseur",
              "barge": "barge"} if barge is not None else
             {"automoteur": "automoteur", "pousseur": "pousseur"},
             type_unite, "type_unite", f)
    if t == "pousseur":
        p = positif(_requis(puissance_kw, "puissance_kw", f), "puissance_kw",
                    f)
        ligne = tranche(p, table_p, "puissance_kw", f)
        g = _case(_cle(ligne, bassin_navigation, "bassin_navigation", f),
                  "pousseur de %r kW, bassin %r" % (p, bassin_navigation), f)
        k = 2 * positif(_requis(km_releve, "km_releve", f), "km_releve", f)
        return _resultat(f, v, g * facteur * k, G=g, K=k)
    if t == "barge":
        ligne = barge
    else:
        m = positif(_requis(port_en_lourd_t, "port_en_lourd_t", f),
                    "port_en_lourd_t", f)
        ligne = tranche(m, table_m, "port_en_lourd_t", f)
    g = _cle(ligne, bassin_navigation, "bassin_navigation", f)
    tk = 2 * positif(_requis(tkm_releve, "tkm_releve", f), "tkm_releve", f)
    return _resultat(f, v, g * facteur * tk, G=g, TK=tk)


def TRA_EQ_120(type_unite, bassin_navigation, port_en_lourd_t=None,
               puissance_kw=None, tkm_releve=None, km_releve=None, *,
               version_fiche=None):
    """TRA-EQ-120 — Hélice avec tuyère sur une unité de transport fluvial.

    Version codée : vA27-1. Source : PDF vA27-1, section 5.

    * `type_unite` = 'automoteur' : kWh cumac = Ga(M, bassin) × TK ;
      M = `port_en_lourd_t` : ]250 ; 400], ]400 ; 650], ]650 ; 1 000],
      ]1 000 ; 1 500], > 1 500 t (M ≤ 250 t : hors tableau) ;
      TK = 2 × `tkm_releve` (relevé ≤ 6 mois, × 2 selon la fiche).
    * `type_unite` = 'pousseur' : kWh cumac = Gp(P, bassin) × K ;
      P = `puissance_kw` : [295 ; 590], ]590 ; 880], > 880 kW ;
      K = 2 × `km_releve`. Rhin/Moselle pour P ≤ 880 kW : case « - ».
    `bassin_navigation` : 'seine', 'rhone', 'nord_pas_de_calais',
    'rhin_moselle', 'interbassin'.

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-120"
    v = _version(f, version_fiche)
    return _fluvial(f, v, type_unite, bassin_navigation, port_en_lourd_t,
                    puissance_kw, tkm_releve, km_releve, _TRA_EQ_120_GA,
                    _TRA_EQ_120_GP)


def TRA_EQ_121(mode_acquisition, nb_cycles=1, *, version_fiche=None):
    """TRA-EQ-121 — Vélo à assistance électrique.

    Version codée : vA54-2. Source : PDF vA54-2, section 5.

    Formule : kWh cumac = 8 700 par cycle neuf acheté ('achat') ou 4 000
    par cycle neuf loué ('location'), × `nb_cycles`.

    Non vérifié : éligibilité (personne physique, NF EN 15194, FNUCI,
    location ≥ 6 mois). Bonification « précarité » hors périmètre.
    """
    f = "TRA-EQ-121"
    v = _version(f, version_fiche)
    m = _cle({"achat": 8_700, "location": 4_000}, mode_acquisition,
             "mode_acquisition", f)
    return _resultat(f, v, m * _entier(nb_cycles, "nb_cycles", f))


def TRA_EQ_122(nb_engins, *, version_fiche=None):
    """TRA-EQ-122 — « Stop & Start » pour engins automoteurs non routiers
    neufs.

    Version codée : vA32-1. Source : PDF vA32-1, section 5.

    Formule : kWh cumac = 72 900 × N (engins concernés).

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-122"
    v = _version(f, version_fiche)
    return _resultat(f, v, 72_900 * _entier(nb_engins, "nb_engins", f))


_TRA_EQ_123 = {"M1": 87_400, "N1": 87_400, "M1_N1": 87_400,
               "M2": 39_000, "M3": 39_000, "N2": 39_000, "N3": 39_000,
               "autres": 39_000}


def TRA_EQ_123(categorie_vehicule, nb_simulateurs, *, version_fiche=None):
    """TRA-EQ-123 — Simulateur de conduite.

    Version codée : vA38-2. Source : PDF vA38-2, section 5.

    Formule : kWh cumac = montant × N simulateurs.
    `categorie_vehicule` : 'M1', 'N1' ou 'M1_N1' (87 400) ; 'M2', 'M3', 'N2',
    'N3' ou 'autres' (39 000, ligne « Autres véhicules (catégories M2, M3,
    N2 et N3) »).

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-123"
    v = _version(f, version_fiche)
    m = _cle(_TRA_EQ_123, categorie_vehicule, "categorie_vehicule", f)
    return _resultat(f, v, m * _entier(nb_simulateurs, "nb_simulateurs", f))


def TRA_EQ_124(type_port, consommation_kwh, *, version_fiche=None):
    """TRA-EQ-124 — Branchement électrique des navires et bateaux à quai.

    Version codée : vA35-1. Source : PDF vA35-1, section 5.

    Formule : kWh cumac = montant × Q ; `type_port` 'maritime' (13,4) ou
    'fluvial' (45) kWh cumac par kWh ; Q = `consommation_kwh` relevée sur
    six mois consécutifs au plus (la fiche n'écrit PAS de × 2), hors
    navires à propulsion 100 % électrique.

    Non vérifié : éligibilité, durée du relevé.
    """
    f = "TRA-EQ-124"
    v = _version(f, version_fiche)
    m = _cle({"maritime": 13.4, "fluvial": 45.0}, type_port, "type_port", f)
    q = positif(consommation_kwh, "consommation_kwh", f)
    return _resultat(f, v, m * q)


def TRA_EQ_125(type_vehicule, nb_heures_moteur, *, version_fiche=None):
    """TRA-EQ-125 — « Stop & Start » pour véhicules ferroviaires.

    Version codée : vA40-2. Source : PDF vA40-2, section 5. vA38-1
    (31/07/2021 - 31/03/2022) : section 5 reformulée, coefficients
    identiques (vérifié sur l'image).

    Formule : kWh cumac = montant × N, N = nombre total d'heures de
    fonctionnement du moteur indiqué dans le relevé (≤ 6 mois).
    `type_vehicule` : 'fret' (800), 'travaux_voies' (1 800),
    'manoeuvres_triage' (950).

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-125"
    v = _version(f, version_fiche)
    m = _cle({"fret": 800, "travaux_voies": 1_800, "manoeuvres_triage": 950},
             type_vehicule, "type_vehicule", f)
    n = positif(nb_heures_moteur, "nb_heures_moteur", f)
    return _resultat(f, v, m * n)


def _arrondi_unite(x):
    return math.floor(x + 0.5)


def _puissance_kw(kw, ch, nom, fiche):
    """kW direct, ou chevaux × 0,7355 arrondi à l'unité (TRA-EQ-126)."""
    if (kw is None) == (ch is None):
        raise ValueError("%s : fournir %s_kw OU %s_ch (exactement un)."
                         % (fiche, nom, nom))
    if kw is not None:
        return positif(kw, nom + "_kw", fiche)
    return float(_arrondi_unite(positif(ch, nom + "_ch", fiche) * 0.7355))


_TRA_EQ_126 = {
    "thermique": {"reception_privatif": 147.567, "travail": 147.567,
                  "petit_passagers": 103.285, "restaurant": 71.655,
                  "promenade": 71.655, "automoteur": 71.655,
                  "plaisance": 71.655, "peniche_hotel": 71.655},
    "diesel_electrique": {"reception_privatif": 54.024, "travail": 54.024,
                          "petit_passagers": 40.809, "restaurant": 29.212,
                          "promenade": 29.212, "automoteur": 29.212,
                          "plaisance": 29.212, "peniche_hotel": 29.212},
}


def TRA_EQ_126(motorisation_initiale, type_bateau, heures_relevees,
               puissance_initiale_kw=None, puissance_initiale_ch=None, *,
               version_fiche=None):
    """TRA-EQ-126 — Remotorisation en propulsion électrique ou hybride d'un
    bateau naviguant en eaux intérieures.

    Version codée : vA43-1. Source : PDF vA43-1, section 5.

    Formule : kWh cumac = coef(motorisation initiale, type) × R × Wi.
    * `motorisation_initiale` : 'thermique' ou 'diesel_electrique' ;
    * `type_bateau` : 'reception_privatif' (bateau de réception à usage
      principalement privatif), 'travail', 'petit_passagers', 'restaurant',
      'promenade', 'automoteur', 'plaisance', 'peniche_hotel'.
      Coefficients thermique : 147,567 / 103,285 / 71,655 ;
      diesel-électrique : 54,024 / 40,809 / 29,212 ;
    * R = `heures_relevees` (h), PLAFONNÉ à 275 h pour 'reception_privatif'
      (règle de la fiche ; la valeur retenue est rendue dans `R_retenu`) ;
    * Wi : puissance de la motorisation initiale remplacée, en kW
      (`puissance_initiale_kw`) ou en chevaux (`puissance_initiale_ch`,
      × 0,7355 puis arrondi à l'unité, règle de la fiche).

    Non vérifié : éligibilité, durée de la période de relevé.
    """
    f = "TRA-EQ-126"
    v = _version(f, version_fiche)
    table = _cle(_TRA_EQ_126, motorisation_initiale, "motorisation_initiale",
                 f)
    coef = _cle(table, type_bateau, "type_bateau", f)
    r = positif(heures_relevees, "heures_relevees", f)
    if str(type_bateau).strip().lower() == "reception_privatif":
        r = min(r, 275.0)
    w = _puissance_kw(puissance_initiale_kw, puissance_initiale_ch,
                      "puissance_initiale", f)
    return _resultat(f, v, coef * r * w, coefficient=coef, R_retenu=r,
                     Wi_kw=w)


_TRA_EQ_127_GROUPES = {"reception": 0, "travail": 0, "petit_passagers": 1,
                       "restaurant": 2, "promenade": 2, "automoteur": 2,
                       "croisiere_hebergement": 2, "peniche_hotel": 2,
                       "plaisance": 3}
_TRA_EQ_127 = {"electrique": (121.59, 79.21, 43.85, 31.96),
               "hybride_serie": (113.26, 70.88, 35.52, 23.63),
               "hybride_parallele": (59.66, 38.69, 21.19, 15.30)}


def TRA_EQ_127(motorisation, type_bateau, heures_relevees, puissance_kw, *,
               version_fiche=None):
    """TRA-EQ-127 — Acquisition d'un bateau neuf à propulsion électrique ou
    hybride, naviguant en eaux intérieures.

    Version codée : vA54-1. Source : PDF vA54-1, section 5.

    Formule : kWh cumac = coef(motorisation, type) × R × W.
    * `motorisation` : 'electrique' (100 %), 'hybride_serie',
      'hybride_parallele' ;
    * `type_bateau` : 'reception', 'travail' (1re ligne) ;
      'petit_passagers' ; 'restaurant', 'promenade', 'automoteur',
      'croisiere_hebergement', 'peniche_hotel' (3e ligne) ; 'plaisance'.
      Coefficients : électrique 121,59 / 79,21 / 43,85 / 31,96 ;
      hybride-série 113,26 / 70,88 / 35,52 / 23,63 ;
      hybride-parallèle 59,66 / 38,69 / 21,19 / 15,30 ;
    * R = `heures_relevees` (h), PLAFONNÉ à 275 h pour 'reception' (règle de
      la fiche, rendu dans `R_retenu`) ;
    * W = `puissance_kw` : puissance totale de la motorisation principale
      acquise.

    Non vérifié : éligibilité, durée du relevé (6 ou 4 mois selon
    saisonnalité), taux d'hybridation.
    """
    f = "TRA-EQ-127"
    v = _version(f, version_fiche)
    ligne = _cle(_TRA_EQ_127, motorisation, "motorisation", f)
    coef = ligne[_cle(_TRA_EQ_127_GROUPES, type_bateau, "type_bateau", f)]
    r = positif(heures_relevees, "heures_relevees", f)
    if str(type_bateau).strip().lower() == "reception":
        r = min(r, 275.0)
    w = positif(puissance_kw, "puissance_kw", f)
    return _resultat(f, v, coef * r * w, coefficient=coef, R_retenu=r)


_TRA_EQ_128_AUTOCAR = {"autocar_retrofit": 1_049_900,
                       "autocar_standard": 1_602_800,
                       "autocar_grande_capacite": 2_564_500}
_TRA_EQ_128_AUTOBUS = {
    False: {"autobus_retrofit": 1_538_500, "autobus_standard": 2_350_700,
            "autobus_grande_capacite": 3_291_000},
    True: {"autobus_retrofit": 769_200, "autobus_standard": 1_175_300,
           "autobus_grande_capacite": 1_645_500},
}
#: vA58-1 (29/12/2023 - 31/12/2024, PDF lu sur l'image, section 5).
#: Annexe I (renvoi **) : colonnes « pour l'année 2024 » / « à compter de
#: 2025 » (renvoi *** : « la date d'engagement de l'opération fait foi »).
_TRA_EQ_128_A58_1_AUTOCAR = {"autocar_retrofit": 582_800,
                             "autocar_standard": 889_100,
                             "autocar_grande_capacite": 1_422_500}
_TRA_EQ_128_A58_1_AUTOBUS = {
    False: {"autobus_retrofit": 627_600, "autobus_standard": 958_900,
            "autobus_grande_capacite": 1_342_500},
    True: {"autobus_retrofit": (470_700, 313_800),
           "autobus_standard": (719_200, 479_500),
           "autobus_grande_capacite": (1_006_900, 671_200)},
}


def _annexe_I(valeur, fiche):
    if not isinstance(valeur, bool):
        raise ValueError("%s : commune_listee_annexe_I = %r ; attendu True "
                         "ou False (communes mentionnées ou non à l'annexe I "
                         "de l'arrêté du 22 décembre 2021)." % (fiche, valeur))
    return valeur


def TRA_EQ_128(categorie_vehicule, nb_vehicules,
               commune_listee_annexe_I=None, *, annee_engagement=None,
               version_fiche=None):
    """TRA-EQ-128 — Achat ou location d'un autocar ou d'un autobus électrique
    neuf ou rétrofit électrique d'autocar ou d'autobus.

    Version codée : vA83-4. Source : PDF vA83-4, section 5.

    Formule : kWh cumac = montant × N.
    * `categorie_vehicule` : 'autocar_retrofit' (1 049 900),
      'autocar_standard' (1 602 800), 'autocar_grande_capacite'
      (2 564 500) ; 'autobus_retrofit', 'autobus_standard',
      'autobus_grande_capacite' ;
    * `commune_listee_annexe_I` (exigé pour les autobus) : False = ligne
      « * agglomération ≤ 250 000 habitants » (1 538 500 / 2 350 700 /
      3 291 000) ; True = ligne « ** > 250 000 habitants » (769 200 /
      1 175 300 / 1 645 500).

    Écart relevé dans le PDF : les intertitres parlent d'agglomération
    ≤ / > 250 000 habitants, mais les renvois * et ** définissent le critère
    par les communes mentionnées (ou non) à l'annexe I de l'arrêté du
    22 décembre 2021, qui liste les agglomérations de plus de 100 000,
    150 000 ET 250 000 habitants. Le paramètre suit le texte des renvois.

    Version antérieure codée : vA58-1 (29/12/2023 - 31/12/2024), PDF lu sur
    l'image, section 5 : autocar rétrofit 582 800, standard 889 100, grande
    capacité 1 422 500 ; autobus hors annexe I 627 600 / 958 900 /
    1 342 500 ; autobus annexe I, colonne « pour l'année 2024 » 470 700 /
    719 200 / 1 006 900, colonne « à compter de 2025 » 313 800 / 479 500 /
    671 200. `annee_engagement` (exigée pour un autobus annexe I en vA58-1)
    choisit la colonne ; renvoi *** : « la date d'engagement de l'opération
    fait foi ». Une année < 2024 (engagement du 29 au 31/12/2023) n'a
    aucune colonne : ValueError.

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-128"
    v = _version(f, version_fiche)
    autocar, autobus = ((_TRA_EQ_128_A58_1_AUTOCAR, _TRA_EQ_128_A58_1_AUTOBUS)
                        if v == "A58-1" else
                        (_TRA_EQ_128_AUTOCAR, _TRA_EQ_128_AUTOBUS))
    c = str(categorie_vehicule).strip().lower()
    if c in autocar:
        m = autocar[c]
    else:
        table = autobus[False]
        _cle(dict(autocar, **table), categorie_vehicule,
             "categorie_vehicule", f)
        a = _annexe_I(commune_listee_annexe_I, f)
        m = autobus[a][c]
        if isinstance(m, tuple):
            an = _entier(_requis(annee_engagement, "annee_engagement", f),
                         "annee_engagement", f)
            if an < 2024:
                raise ValueError("%s vA58-1 : annee_engagement = %d ; la "
                                 "fiche ne donne de montant que pour 2024 et "
                                 "à compter de 2025." % (f, an))
            m = m[0] if an == 2024 else m[1]
    return _resultat(f, v, m * _entier(nb_vehicules, "nb_vehicules", f),
                     montant_vehicule=m)


_TRA_EQ_129 = {
    "neuf": {"porteur": (222_300, 433_100, 671_500, 824_000, 1_015_700,
                         1_918_500),
             "bom": {False: 1_572_900, True: 786_500}},
    "retrofit": {"porteur": (132_100, 257_300, 425_600, 522_200, 643_700,
                             1_216_000),
                 "bom": {False: 996_900, True: 498_500}},
}


def TRA_EQ_129(operation, type_vehicule, nb_vehicules, ptac_t=None,
               commune_listee_annexe_I=None, *, version_fiche=None):
    """TRA-EQ-129 — Achat ou location d'un véhicule lourd électrique neuf de
    transport de marchandises ou issu d'un rétrofit électrique.

    Version codée : vA83-4. Source : PDF vA83-4, section 5 (deux tableaux).

    Formule : kWh cumac = montant × N.
    * `operation` : 'neuf' (achat ou location) ou 'retrofit' ;
    * `type_vehicule` : 'porteur', 'tracteur_routier' ou
      'benne_ordures_menageres' ;
    * `ptac_t` (t, exigé pour 'porteur') : ]3,5 ; 4,25[, [4,25 ; 7,5[,
      [7,5 ; 12], ]12 ; 19[, [19 ; 26[, ≥ 26. La fiche écrit « tonnes » dans
      le tableau ; la section 3 parle de « poids total autorisé en charge ».
      Neuf : 222 300 / 433 100 / 671 500 / 824 000 / 1 015 700 / 1 918 500 ;
      rétrofit : 132 100 / 257 300 / 425 600 / 522 200 / 643 700 /
      1 216 000. 'tracteur_routier' = ligne « ≥ 26 t et tracteur routier » ;
    * `commune_listee_annexe_I` (exigé pour la benne) : False (≤ 250 000 hab.)
      -> 1 572 900 neuf / 996 900 rétrofit ; True (> 250 000) -> 786 500 /
      498 500. Même écart intertitre / renvoi que TRA-EQ-128.

    Version antérieure codée : vA65-1 (01/01 - 27/05/2025), PDF lu sur
    l'image, section 5 : mêmes montants, mais tranches de PTAC
    [7,5 ; 12[ et [12 ; 19[ (vA83-4 : [7,5 ; 12] et ]12 ; 19[) : seul un
    porteur de 12 t exactement change de ligne (671 500 -> 824 000 en
    neuf).

    Non vérifié : éligibilité (N2/N3, dérogation de poids exclue, non-cumul
    avec TRA-EQ-115, engagement avant 2030).
    """
    f = "TRA-EQ-129"
    v = _version(f, version_fiche)
    table = _cle(_TRA_EQ_129, operation, "operation", f)
    t = _cle({"porteur": "porteur", "tracteur_routier": "tracteur",
              "benne_ordures_menageres": "bom"}, type_vehicule,
             "type_vehicule", f)
    if t == "bom":
        m = table["bom"][_annexe_I(commune_listee_annexe_I, f)]
    elif t == "tracteur":
        m = table["porteur"][5]
    else:
        p = positif(_requis(ptac_t, "ptac_t", f), "ptac_t", f)
        val = table["porteur"]
        b12 = ("[)", "[)") if v == "A65-1" else ("[]", "()")
        m = tranche(p, ((3.5, 4.25, val[0], "()"), (4.25, 7.5, val[1], "[)"),
                        (7.5, 12, val[2], b12[0]), (12, 19, val[3], b12[1]),
                        (19, 26, val[4], "[)"), (26, None, val[5], "[)")),
                    "ptac_t", f)
    return _resultat(f, v, m * _entier(nb_vehicules, "nb_vehicules", f),
                     montant_vehicule=m)


_TRA_EQ_130 = {
    "particulier_vendeur_loueur": {"L7e-C": 36_400, "L6e-B": 19_000},
    "collectivite_etat": {"L7e-C": 86_100, "L6e-B": 48_800},
    "autre_personne_morale": {"L7e-C": 72_900, "L6e-B": 41_300},
}


def TRA_EQ_130(acquereur, categorie_vehicule, nb_vehicules, *,
               version_fiche=None):
    """TRA-EQ-130 — Achat ou location d'un quadricycle électrique neuf.

    Version codée : vA73-3. Source : PDF vA73-3, section 5.

    Formule : kWh cumac = montant(acquéreur, catégorie) × N.
    * `acquereur` : 'particulier_vendeur_loueur' (particulier, vendeur ou
      loueur de véhicules), 'collectivite_etat', 'autre_personne_morale' ;
    * `categorie_vehicule` : 'L7e-C' (36 400 / 86 100 / 72 900) ou 'L6e-B'
      (19 000 / 48 800 / 41 300).

    Version antérieure codée : vA65-1 (01/01 - 27/05/2025), PDF lu sur
    l'image, section 5 : mêmes montants, mais la première ligne ne vise que
    le « particulier » (`acquereur` = 'particulier' ; un vendeur ou loueur
    relève alors d'« une autre personne morale ») et les catégories sont
    'L7e' et 'L6e' (sans sous-catégorie C / B).

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-130"
    v = _version(f, version_fiche)
    if v == "A65-1":
        t = {"particulier": _TRA_EQ_130["particulier_vendeur_loueur"],
             "collectivite_etat": _TRA_EQ_130["collectivite_etat"],
             "autre_personne_morale": _TRA_EQ_130["autre_personne_morale"]}
        table = _cle(t, acquereur, "acquereur (vA65-1)", f)
        table = {"L7e": table["L7e-C"], "L6e": table["L6e-B"]}
        m = _cle(table, categorie_vehicule, "categorie_vehicule (vA65-1)", f)
        return _resultat(f, v, m * _entier(nb_vehicules, "nb_vehicules", f),
                         montant_vehicule=m)
    table = _cle(_TRA_EQ_130, acquereur, "acquereur", f)
    m = _cle(table, categorie_vehicule, "categorie_vehicule", f)
    return _resultat(f, v, m * _entier(nb_vehicules, "nb_vehicules", f),
                     montant_vehicule=m)


_TRA_EQ_132 = {"art_trainant": (2_600, 6_200, 7_800),
               "art_dormant": (1_000, 1_800, 4_000),
               "navire_ecole": (1_400, 2_600, None)}


def TRA_EQ_132(type_navire, longueur, nb_jours_mer, *, version_fiche=None):
    """TRA-EQ-132 — Appareil de mesure, d'analyse et d'optimisation de la
    consommation de carburant d'un navire de pêche.

    Version codée : vA65-1. Source : PDF vA65-1, section 5.

    Formule : kWh cumac = montant(type, longueur) × N jours de mer du relevé.
    * `type_navire` : 'art_trainant', 'art_dormant', 'navire_ecole' ;
    * `longueur` (m) : ≤ 16 ; ]16 ; 24[ ; ≥ 24.
      Art traînant 2 600 / 6 200 / 7 800 ; art dormant 1 000 / 1 800 /
      4 000 ; navire-école 1 400 / 2 600 / (aucune case pour ≥ 24 m ->
      ValueError).

    Non vérifié : éligibilité.
    """
    f = "TRA-EQ-132"
    v = _version(f, version_fiche)
    ligne = _cle(_TRA_EQ_132, type_navire, "type_navire", f)
    lg = positif(longueur, "longueur", f)
    i = tranche(lg, ((None, 16, 0, "(]"), (16, 24, 1, "()"),
                     (24, None, 2, "[)")), "longueur", f)
    m = _case(ligne[i], "%r de longueur %r m" % (type_navire, longueur), f)
    n = _entier(nb_jours_mer, "nb_jours_mer", f)
    return _resultat(f, v, m * n, montant_jour=m)


# ---------------------------------------------------------------------------
# TRANSPORT — services (TRA-SE)
# ---------------------------------------------------------------------------

def TRA_SE_101(categorie_vehicule, nb_personnes_formees, *,
               version_fiche=None):
    """TRA-SE-101 — Formation d'un chauffeur de transport à la conduite
    économe.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = montant × N personnes formées ;
    `categorie_vehicule` : 'N2' ou 'N3' (marchandises, 12 400), 'M2' ou 'M3'
    (personnes, 9 100).

    Non vérifié : éligibilité (contenu de la formation).
    """
    f = "TRA-SE-101"
    v = _version(f, version_fiche)
    m = _cle({"N2": 12_400, "N3": 12_400, "M2": 9_100, "M3": 9_100},
             categorie_vehicule, "categorie_vehicule", f)
    return _resultat(f, v, m * _entier(nb_personnes_formees,
                                       "nb_personnes_formees", f))


def TRA_SE_102(categorie_vehicule, nb_personnes_formees, *,
               version_fiche=None):
    """TRA-SE-102 — Formation d'un chauffeur de véhicule léger à la conduite
    économe.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = montant × N ; 'M1' 2 900, 'N1' 2 400.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-102"
    v = _version(f, version_fiche)
    m = _cle({"M1": 2_900, "N1": 2_400}, categorie_vehicule,
             "categorie_vehicule", f)
    return _resultat(f, v, m * _entier(nb_personnes_formees,
                                       "nb_personnes_formees", f))


def TRA_SE_105(nb_pneumatiques, *, version_fiche=None):
    """TRA-SE-105 — Recreusage des pneumatiques.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 360 × N pneumatiques recreusés.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-105"
    v = _version(f, version_fiche)
    return _resultat(f, v, 360 * _entier(nb_pneumatiques, "nb_pneumatiques",
                                         f))


_TRA_SE_106_C = _tranches_m((
    _ligne_bassins((0.80, 0.91, 0.81, 0.95, 0.87)),
    _ligne_bassins((0.74, 0.80, 0.74, 0.94, 0.81)),
    _ligne_bassins((0.65, 0.69, 0.68, 0.83, 0.71)),
    _ligne_bassins((0.36, 0.38, 0.63, 0.73, 0.52)),
    _ligne_bassins((0.32, 0.36, 0.58, 0.63, 0.47))), None)
_TRA_SE_106_CP = _tranches_p((
    _ligne_bassins((400, 420, 310, None, 370)),
    _ligne_bassins((610, 650, 430, None, 560)),
    _ligne_bassins((770, 750, 600, 1_300, 840))))


def TRA_SE_106(type_unite, bassin_navigation, equipement,
               port_en_lourd_t=None, puissance_kw=None, tkm_releve=None,
               km_releve=None, *, version_fiche=None):
    """TRA-SE-106 — Mesure et optimisation des consommations de carburant
    d'une unité de transport fluvial.

    Version codée : vA19-2. Source : PDF vA19-2, section 5.

    * 'automoteur' : kWh cumac = C(M, bassin) × Y × TK ; M =
      `port_en_lourd_t` : ≤ 400, ]400 ; 650], ]650 ; 1 000], ]1 000 ; 1 500],
      > 1 500 t ; TK = 2 × `tkm_releve` (relevé ≤ 6 mois × 2) ;
    * 'pousseur' : kWh cumac = C'(P, bassin) × Y × K ; P = `puissance_kw` :
      [295 ; 590], ]590 ; 880], > 880 kW ; K = 2 × `km_releve`.
      Rhin/Moselle pour P ≤ 880 kW : case « - » -> ValueError ;
    * `equipement` : 'debitmetre' (débitmètre ou économètre, Y = 0,05) ou
      'debitmetre_et_navigation' (+ loch, anémomètre, GPS, compte-tours,
      sondeur, Y = 0,07) ;
    * `bassin_navigation` : 'seine', 'rhone', 'nord_pas_de_calais',
      'rhin_moselle', 'interbassin'.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-106"
    v = _version(f, version_fiche)
    y = _cle({"debitmetre": 0.05, "debitmetre_et_navigation": 0.07},
             equipement, "equipement", f)
    r = _fluvial(f, v, type_unite, bassin_navigation, port_en_lourd_t,
                 puissance_kw, tkm_releve, km_releve, _TRA_SE_106_C,
                 _TRA_SE_106_CP, facteur=y)
    r["Y"] = y
    return r


_TRA_SE_107_GA = _tranches_m((
    _ligne_bassins((0.025, 0.028, 0.025, 0.030, 0.027)),
    _ligne_bassins((0.023, 0.025, 0.023, 0.029, 0.025)),
    _ligne_bassins((0.020, 0.021, 0.021, 0.026, 0.022)),
    _ligne_bassins((0.011, 0.012, 0.020, 0.023, 0.016)),
    _ligne_bassins((0.009, 0.011, 0.018, 0.019, 0.014))), None)
_TRA_SE_107_BARGE = _ligne_bassins((0.009, 0.01, 0.01, 0.014, 0.011))
_TRA_SE_107_GP = _tranches_p((
    _ligne_bassins((12, 13, 10, None, 12)),
    _ligne_bassins((19, 20, 13, None, 18)),
    _ligne_bassins((24, 23, 19, 39, 26))))


def TRA_SE_107(type_unite, bassin_navigation, port_en_lourd_t=None,
               puissance_kw=None, tkm_releve=None, km_releve=None, *,
               version_fiche=None):
    """TRA-SE-107 — Carénage sur une unité de transport fluvial.

    Version codée : vA19-1. Source : PDF vA19-1, section 5.

    * 'automoteur' : kWh cumac = Ga(M, bassin) × TK ; M ≤ 400, ]400 ; 650],
      ]650 ; 1 000], ]1 000 ; 1 500], > 1 500 t ;
    * 'barge' (barge fluviale) : Ga(bassin) × TK (0,009 / 0,01 / 0,01 /
      0,014 / 0,011) ;
      TK = 2 × `tkm_releve` (relevé ≤ 6 mois à compter du carénage, × 2) ;
    * 'pousseur' : Gp(P, bassin) × K ; P : [295 ; 590], ]590 ; 880], > 880
      kW ; K = 2 × `km_releve`. Rhin/Moselle pour P ≤ 880 kW : case « - ».

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-107"
    v = _version(f, version_fiche)
    return _fluvial(f, v, type_unite, bassin_navigation, port_en_lourd_t,
                    puissance_kw, tkm_releve, km_releve, _TRA_SE_107_GA,
                    _TRA_SE_107_GP, barge=_TRA_SE_107_BARGE)


def _articules_porteurs(f, v, n_ens, n_port, m_ens, m_port):
    a = _entier(n_ens, "nb_ensembles_articules", f, strict=False)
    p = _entier(n_port, "nb_porteurs", f, strict=False)
    _somme_positive(a + p, ("nb_ensembles_articules", "nb_porteurs"), f)
    return _resultat(f, v, m_ens * a + m_port * p)


def TRA_SE_108(nb_ensembles_articules=0, nb_porteurs=0, *,
               version_fiche=None):
    """TRA-SE-108 — Gestion externalisée de la globalité du poste pneumatique
    (véhicules de transport de marchandises).

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 4 700 × N ensembles articulés + 1 700 × N porteurs
    (deux tableaux de la fiche, sommés).

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-108"
    return _articules_porteurs(f, _version(f, version_fiche),
                               nb_ensembles_articules, nb_porteurs, 4_700,
                               1_700)


def TRA_SE_109(nb_vehicules, *, version_fiche=None):
    """TRA-SE-109 — Gestion externalisée de la globalité du poste pneumatique
    (véhicules de transport de personnes, M2 ou M3).

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 580 × N véhicules.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-109"
    v = _version(f, version_fiche)
    return _resultat(f, v, 580 * _entier(nb_vehicules, "nb_vehicules", f))


def TRA_SE_110(nb_ensembles_articules=0, nb_porteurs=0, *,
               version_fiche=None):
    """TRA-SE-110 — Gestion optimisée de la globalité du poste pneumatique
    (véhicules de transport de marchandises).

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 3 900 × N ensembles articulés + 1 400 × N porteurs.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-110"
    return _articules_porteurs(f, _version(f, version_fiche),
                               nb_ensembles_articules, nb_porteurs, 3_900,
                               1_400)


def TRA_SE_111(nb_vehicules, *, version_fiche=None):
    """TRA-SE-111 — Gestion optimisée de la globalité du poste pneumatique
    (véhicules de transport de personnes, M2 ou M3).

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 430 × N véhicules.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-111"
    v = _version(f, version_fiche)
    return _resultat(f, v, 430 * _entier(nb_vehicules, "nb_vehicules", f))


def TRA_SE_112(nb_abonnements, *, version_fiche=None):
    """TRA-SE-112 — Service d'autopartage en boucle.

    Version codée : vA15-1. Source : PDF vA15-1, section 5.

    Formule : kWh cumac = 6 000 × N abonnements annuels.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-112"
    v = _version(f, version_fiche)
    return _resultat(f, v, 6_000 * _entier(nb_abonnements, "nb_abonnements",
                                           f))


def TRA_SE_113(nb_cartes, *, version_fiche=None):
    """TRA-SE-113 — Suivi des consommations de carburants grâce à des cartes
    privatives (véhicules M1 ou N1).

    Version codée : vA14-1. Source : PDF vA14-1, section 5.

    Formule : kWh cumac = 750 × N cartes affectées à un seul véhicule.

    Non vérifié : éligibilité.
    """
    f = "TRA-SE-113"
    v = _version(f, version_fiche)
    return _resultat(f, v, 750 * _entier(nb_cartes, "nb_cartes", f))


def _c_sur_r(duree_contrat_mois, fiche):
    """C (3 à 12 mois, section 3) et R = C si C ≤ 6, sinon 6 (le relevé
    couvre toute la durée du contrat, ou six mois consécutifs)."""
    c = positif(_requis(duree_contrat_mois, "duree_contrat_mois", fiche),
                "duree_contrat_mois", fiche)
    if not 3 <= c <= 12:
        raise ValueError("%s : duree_contrat_mois = %r ; la fiche exige 3 à "
                         "12 mois." % (fiche, duree_contrat_mois))
    return c, min(c, 6.0)


_TRA_SE_116_NST = {"01": 0.172, "03": 0.172, "04": 0.172, "09": 0.172,
                   "07": 0.142, "08": 0.142, "12": 0.142, "autres": 0.105}


#: vA54-2 (01/01 - 31/12/2024, PDF lu sur l'image, section 5).
_TRA_SE_116_A54_2_EXISTANT = 0.195
_TRA_SE_116_A54_2_NST = {"01": 0.176, "03": 0.176, "04": 0.176, "09": 0.176,
                         "07": 0.146, "08": 0.146, "12": 0.146,
                         "autres": 0.108}
#: vA49-1 (29/10/2022 - 31/12/2023, PDF lu sur l'image, section 5) :
#: traction 100 % électrique ou non -> (coef x M si M > 6 mois, coef si
#: M <= 6 mois).
_TRA_SE_116_A49_1 = {True: (0.033, 0.201), False: (0.028, 0.169)}


def TRA_SE_116(type_flux=None, tkm=None, duree_contrat_mois=None,
               categorie_nst=None, *, traction_100_electrique=None,
               version_fiche=None):
    """TRA-SE-116 — Fret ferroviaire.

    Version codée : vA65-2. Source : PDF vA65-2, section 5.

    Formule : kWh cumac = montant × C/R × t.km (du relevé de trafic).
    * `type_flux` : 'existant' (5.1, flux précédemment routier, 0,190) ou
      'nouveau' (5.2) ;
    * `categorie_nst` (exigé pour 'nouveau', NST 2007 niveau 1) : '01',
      '03', '04', '09' (0,172) ; '07', '08', '12' (0,142) ; 'autres'
      (0,105). Un autre code est refusé : passer explicitement 'autres'
      (la fiche ne liste pas les autres codes) ;
    * C = `duree_contrat_mois` (3 à 12, sinon ValueError) ; R = durée du
      relevé = C si C ≤ 6, sinon 6 (règle de la section 5) ;
    * `tkm` : t.km du relevé ferroviaire sur le territoire national.
    Pour un contrat à plusieurs catégories, sommer un appel par catégorie.

    Versions antérieures codées (PDF lus sur l'image, section 5) :

    * vA54-2 (01/01 - 31/12/2024) : même formule, montants 0,195 (flux
      existant) ; 0,176 / 0,146 / 0,108 (nouveaux flux par catégorie NST) ;
    * vA49-1 (29/10/2022 - 31/12/2023) : formule différente, sans type de
      flux ni catégorie NST, selon `traction_100_electrique` (exigé) :
      - contrat M > 6 mois (M <= 12) : 0,033 (100 % électrique) ou 0,028
        (sinon) x M x t.km des 6 mois de relevé ;
      - contrat M <= 6 mois : 0,201 ou 0,169 x t.km de tout le relevé.
      `type_flux` et `categorie_nst` sont ignorés s'ils sont fournis.
      Écart relevé : à M = 6, 0,033 x 6 = 0,198 (resp. 0,028 x 6 = 0,168)
      au lieu de 0,201 (resp. 0,169) : le barème n'est pas continu à
      6 mois. DOCUMENTÉ, NON CORRIGÉ.

    Non vérifié : éligibilité (renouvellements, preuve du report modal).
    """
    f = "TRA-SE-116"
    v = _version(f, version_fiche)
    if v == "A49-1":
        te = _requis(traction_100_electrique, "traction_100_electrique", f)
        if not isinstance(te, bool):
            raise ValueError("%s vA49-1 : traction_100_electrique = %r ; "
                             "attendu True ou False." % (f, te))
        mois = positif(_requis(duree_contrat_mois, "duree_contrat_mois", f),
                       "duree_contrat_mois", f)
        if mois > 12:
            raise ValueError("%s vA49-1 : duree_contrat_mois = %r ; la fiche "
                             "exige au plus 12 mois." % (f, duree_contrat_mois))
        x = positif(tkm, "tkm", f)
        par_mois, forfait = _TRA_SE_116_A49_1[te]
        kwh = par_mois * mois * x if mois > 6 else forfait * x
        return _resultat(f, v, kwh, traction_100_electrique=te, M=mois)
    existant, nst = ((_TRA_SE_116_A54_2_EXISTANT, _TRA_SE_116_A54_2_NST)
                     if v == "A54-2" else (0.190, _TRA_SE_116_NST))
    t = _cle({"existant": "existant", "nouveau": "nouveau"}, type_flux,
             "type_flux", f)
    if t == "existant":
        m = existant
    else:
        cat = _requis(categorie_nst, "categorie_nst", f)
        if isinstance(cat, int) and not isinstance(cat, bool):
            cat = "%02d" % cat
        m = _cle(nst, cat, "categorie_nst", f)
    c, r = _c_sur_r(duree_contrat_mois, f)
    x = positif(tkm, "tkm", f)
    return _resultat(f, v, m * c / r * x, montant_tkm=m, C=c, R=r)


_TRA_SE_117_VOIES = ("seine", "petite_oise_oise", "rhone_saone", "rhin",
                     "moselle", "canal_grand_gabarit", "canal_moyen_gabarit")
# Lignes : automoteur <400, [400;650), [650;1000), [1000;1500), [1500;3000),
# >=3000, pousseur <880 kW, pousseur >=880 kW.
_TRA_SE_117 = {
    "existant": (
        (0.1156, 0.1541, 0.1043, 0.2930, 0.1005, 0.2753, 0.1748),
        (0.1391, 0.1522, 0.1353, 0.2930, 0.1325, 0.2930, 0.1794),
        (0.1823, 0.2133, 0.1794, 0.2930, 0.1776, 0.2930, 0.1841),
        (0.2217, 0.2311, 0.1982, 0.1738, 0.1964, 0.1428, 0.2930),
        (0.2358, 0.2321, 0.2067, 0.2123, 0.2170, 0.1926, None),
        (0.2508, None, 0.2930, None, 0.2396, 0.1926, None),
        (0.1735, None, 0.1725, None, None, None, 0.2120),
        (0.2514, None, 0.2458, 0.2449, 0.2458, 0.2449, 0.2749),
    ),
    "nouveau": (
        (0.1133, 0.1510, 0.1022, 0.2872, 0.0985, 0.2698, 0.1713),
        (0.1363, 0.1492, 0.1326, 0.2872, 0.1298, 0.2872, 0.1759),
        (0.1786, 0.2090, 0.1759, 0.2872, 0.1740, 0.2872, 0.1805),
        (0.2173, 0.2265, 0.1943, 0.1703, 0.1924, 0.1400, 0.2872),
        (0.2311, 0.2274, 0.2026, 0.2081, 0.2127, 0.1887, None),
        (0.2458, None, 0.2872, None, 0.2348, 0.1887, None),
        (0.1700, None, 0.1691, None, None, None, 0.2078),
        (0.2464, None, 0.2409, 0.2400, 0.2409, 0.2400, 0.2694),
    ),
}


def _ligne_se_117(trajet, fiche):
    t = _cle({"automoteur": "automoteur", "pousseur": "pousseur"},
             trajet.get("type_bateau"), "type_bateau", fiche)
    if t == "automoteur":
        m = positif(_requis(trajet.get("port_en_lourd_t"), "port_en_lourd_t",
                            fiche), "port_en_lourd_t", fiche)
        return tranche(m, ((None, 400, 0), (400, 650, 1), (650, 1000, 2),
                           (1000, 1500, 3), (1500, 3000, 4),
                           (3000, None, 5)), "port_en_lourd_t", fiche)
    p = positif(_requis(trajet.get("puissance_kw"), "puissance_kw", fiche),
                "puissance_kw", fiche)
    return tranche(p, ((None, 880, 6), (880, None, 7)), "puissance_kw", fiche)


def TRA_SE_117(type_flux, trajets, duree_contrat_mois, *,
               version_fiche=None):
    """TRA-SE-117 — Fret fluvial.

    Version codée : vA65-1. Source : PDF vA65-1, section 5 (tableaux 5.1 et
    5.2, relus sur l'image : 7 colonnes).

    Formule : kWh cumac = C/R × Σ(i,j) Ga(i, j) × t.km(i, j).
    * `type_flux` : 'existant' (5.1, précédemment routier) ou 'nouveau'
      (5.2) ;
    * `trajets` : itérable de dicts {'type_bateau': 'automoteur' |
      'pousseur', 'port_en_lourd_t' (automoteur : < 400, [400 ; 650[,
      [650 ; 1 000[, [1 000 ; 1 500[, [1 500 ; 3 000[, ≥ 3 000 t) ou
      'puissance_kw' (pousseur : < 880, ≥ 880 kW), 'voie': 'seine' |
      'petite_oise_oise' | 'rhone_saone' | 'rhin' | 'moselle' |
      'canal_grand_gabarit' | 'canal_moyen_gabarit', 'tkm': t.km(i, j)} ;
      une case « - » -> ValueError ;
    * C = `duree_contrat_mois` (3 à 12 mois ; ≤ 12 en section 5, ≥ 3 en
      section 3) ; R = C si C ≤ 6, sinon 6 (section 3).
    La formule imprimée porte Σ sur i seul alors que Ga et t.km dépendent de
    (i, j) : la somme est faite sur tous les couples (bateau, voie).

    Non vérifié : éligibilité (exclusion des équipements TRA-EQ-107/109/110,
    attestation VNF).
    """
    f = "TRA-SE-117"
    v = _version(f, version_fiche)
    table = _cle(_TRA_SE_117, type_flux, "type_flux", f)
    liste = list(_requis(trajets, "trajets", f))
    if not liste:
        raise ValueError("%s : trajets vide." % f)
    somme = 0.0
    for tr in liste:
        if not isinstance(tr, dict):
            raise ValueError("%s : chaque trajet est un dict." % f)
        i = _ligne_se_117(tr, f)
        j = _cle({k: n for n, k in enumerate(_TRA_SE_117_VOIES)},
                 tr.get("voie"), "voie", f)
        ga = _case(table[i][j], "trajet %r" % (tr,), f)
        somme += ga * positif(_requis(tr.get("tkm"), "tkm", f), "tkm", f)
    c, r = _c_sur_r(duree_contrat_mois, f)
    return _resultat(f, v, c / r * somme, C=c, R=r)


# ---------------------------------------------------------------------------
# Registre
# ---------------------------------------------------------------------------

FICHES = {code: {"fonction": globals()[code.replace("-", "_")],
                 "versions": versions}
          for code, versions in _VERSIONS.items()}

#: Fiches de la liste RES/TRA à coder que ce module ne code pas. Vide : toutes
#: les fiches demandées ont un calcul lisible sans ambiguïté bloquante dans
#: leur PDF ; les écarts relevés sont écrits dans les docstrings.
NON_CODEES = {}
