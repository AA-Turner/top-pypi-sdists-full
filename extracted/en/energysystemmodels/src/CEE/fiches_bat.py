"""Fiches CEE du secteur TERTIAIRE (BAT) : volume de certificats en kWh cumac.

Chaque fonction porte le code de la fiche (tirets remplacés par des tirets
bas) et rend un dict dont `kWh_cumac` est la seule clé obligatoire.

Source UNIQUE : le PDF officiel de chaque fiche, dans la version citée par la
docstring (« PDF vA64-4, section 5 » = section « Montant de certificats en kWh
cumac »). Toutes les valeurs des tableaux ont été relues sur le rendu image
du PDF, pas seulement sur le texte extrait.

Ce que ces fonctions NE vérifient PAS : les conditions d'éligibilité
(section 3 des fiches : résistance thermique minimale, qualification du
professionnel, preuves de réalisation, surface maximale du bâtiment...).
Elles calculent seulement le montant une fois l'opération réputée éligible.

Toute entrée hors des tableaux de la fiche, clé inconnue ou paramètre
manquant lève `ValueError` : jamais de 0 ni de valeur par défaut silencieuse.
"""

from ._commun import (VERSION_ANCIENNE, booleen, zone_climatique, choisir,
                      tranche, positif)


def _version(fiche, version_fiche, codees):
    """Refuse une version de fiche qui n'est pas celle codée ici."""
    if version_fiche is None or version_fiche == VERSION_ANCIENNE:
        return codees[-1]
    v = str(version_fiche).strip().upper()
    if v.startswith("V"):
        v = v[1:]
    if v not in codees:
        raise ValueError("%s : version %r non codée (versions codées : %s)."
                         % (fiche, version_fiche, ", ".join(codees)))
    return v


def _requis(valeur, nom, fiche):
    if valeur is None:
        raise ValueError("%s : paramètre %s manquant." % (fiche, nom))
    return valeur


def _cle(valeur, nom, fiche):
    """Normalise une clé énumérée (minuscules, sans espaces de bord)."""
    _requis(valeur, nom, fiche)
    return str(valeur).strip().lower()


def _secteurs_6(bec, hr, sante, autres):
    """Facteur correctif des fiches où Bureaux, Enseignement, Commerces
    partagent une ligne (clés : bureaux, enseignement, commerces,
    hotellerie_restauration, sante, autres)."""
    return {"bureaux": bec, "enseignement": bec, "commerces": bec,
            "hotellerie_restauration": hr, "sante": sante, "autres": autres}


def _resultat(kwh, **details):
    d = {"kWh_cumac": float(kwh)}
    d.update(details)
    return d


# ---------------------------------------------------------------------------
# Enveloppe (BAT-EN)
# ---------------------------------------------------------------------------

_EN101_ZONE = {"H1": 2600, "H2": 2100, "H3": 1400}
_EN101_SECTEUR = _secteurs_6(0.6, 0.7, 1.2, 0.6)


#: BAT-EN-101, versions codées vA33-3 et vA64-4 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: PDF vA33-3 numérisé (aucun texte extractible, d'où l'écart
#: textuel relevé) : tableau relu sur l'image, mêmes montants et facteurs.
_V_EN_101 = ("A33-3", "A64-4")


def BAT_EN_101(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-EN-101 — Isolation de combles ou de toitures (vA64-4).

    kWh cumac = montant(zone) × facteur(secteur) × S

    - montant (kWh cumac/m² d'isolant) : H1 2 600 ; H2 2 100 ; H3 1 400 ;
    - facteur correctif : bureaux / enseignement / commerces 0,6 ;
      hotellerie_restauration 0,7 ; sante 1,2 ; autres 0,6 ;
    - S : surface d'isolant en m².

    Source : PDF vA64-4, section 5.
    Non vérifié : R >= 6 m².K/W, pare-vapeur, délais, preuves (section 3).
    """
    f = "BAT-EN-101"
    v = _version(f, version_fiche, _V_EN_101)
    z = zone_climatique(zone, departement)
    fc = choisir(_EN101_SECTEUR, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(_EN101_ZONE[z] * fc * s, zone=z, facteur_correctif=fc,
                     version=v)


def _en_elec_comb(f, table, secteurs, surface, zone, departement,
                  energie_chauffage, secteur_activite):
    z = zone_climatique(zone, departement)
    e = choisir(table[z], _cle(energie_chauffage, "energie_chauffage", f),
                "energie_chauffage", f)
    fc = choisir(secteurs, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return z, e, fc, e * fc * s


_EN102_ZONE = {"H1": {"electricite": 3000, "combustible": 4800},
               "H2": {"electricite": 2500, "combustible": 3900},
               "H3": {"electricite": 1600, "combustible": 2600}}
_EN102_SECTEUR = _secteurs_6(0.6, 0.7, 1.3, 0.6)


#: BAT-EN-102, versions codées vA27-2 et vA64-3 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: tableau vA27-2 relu sur l'image : mêmes montants
#: électricité / combustible et mêmes facteurs.
_V_EN_102 = ("A27-2", "A64-3")


def BAT_EN_102(surface, zone=None, departement=None, energie_chauffage=None,
               secteur_activite=None, *, version_fiche=None):
    """BAT-EN-102 — Isolation des murs (vA64-3).

    kWh cumac = montant(zone, énergie de chauffage) × facteur(secteur) × S

    - montant (kWh cumac/m² d'isolant), électricité / combustible :
      H1 3 000 / 4 800 ; H2 2 500 / 3 900 ; H3 1 600 / 2 600 ;
    - energie_chauffage : 'electricite' ou 'combustible' ;
    - facteur correctif : bureaux / enseignement / commerces 0,6 ;
      hotellerie_restauration 0,7 ; sante 1,3 ; autres 0,6 ;
    - S : surface d'isolant en m².

    Source : PDF vA64-3, section 5.
    Non vérifié : R >= 3,7 m².K/W, preuves (section 3).
    """
    f = "BAT-EN-102"
    v = _version(f, version_fiche, _V_EN_102)
    z, e, fc, k = _en_elec_comb(f, _EN102_ZONE, _EN102_SECTEUR, surface, zone,
                                departement, energie_chauffage,
                                secteur_activite)
    return _resultat(k, zone=z, montant_unitaire=e, facteur_correctif=fc,
                     version=v)


_EN103_ZONE = {"H1": 5200, "H2": 4200, "H3": 2800}
_EN103_SECTEUR = _secteurs_6(0.6, 0.7, 1.2, 0.6)


#: BAT-EN-103, versions codées vA33-3 et vA64-4 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: PDF vA33-3 numérisé (aucun texte extractible) :
#: tableau relu sur l'image, mêmes montants et facteurs.
_V_EN_103 = ("A33-3", "A64-4")


def BAT_EN_103(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-EN-103 — Isolation d'un plancher (vA64-4).

    kWh cumac = montant(zone) × facteur(secteur) × S

    - montant (kWh cumac/m² d'isolant) : H1 5 200 ; H2 4 200 ; H3 2 800 ;
    - facteur correctif : bureaux / enseignement / commerces 0,6 ;
      hotellerie_restauration 0,7 ; sante 1,2 ; autres 0,6 ;
    - S : surface d'isolant en m².

    Source : PDF vA64-4, section 5.
    Non vérifié : conditions de la section 3 (résistance thermique...).
    """
    f = "BAT-EN-103"
    v = _version(f, version_fiche, _V_EN_103)
    z = zone_climatique(zone, departement)
    fc = choisir(_EN103_SECTEUR, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(_EN103_ZONE[z] * fc * s, zone=z, facteur_correctif=fc,
                     version=v)


_EN104_ZONE = {"H1": 5300, "H2": 4300, "H3": 2900}
_EN104_SECTEUR = _secteurs_6(0.6, 0.7, 1.3, 0.6)
#: vA27-2 (22/12/2017 - 31/12/2023), PDF vA27-2 section 5 relue sur
#: l'image : montant selon la zone ET l'énergie de chauffage.
_EN104_ZONE_A27_2 = {"H1": {"electricite": 3500, "combustible": 5500},
                     "H2": {"electricite": 2800, "combustible": 4500},
                     "H3": {"electricite": 1900, "combustible": 3000}}
_V_EN_104 = ("A27-2", "A54-3")


def BAT_EN_104(surface, zone=None, departement=None, secteur_activite=None,
               energie_chauffage=None, *, version_fiche=None):
    """BAT-EN-104 — Fenêtre ou porte-fenêtre complète avec vitrage isolant
    (vA54-3).

    kWh cumac = montant(zone) × facteur(secteur) × S

    - montant (kWh cumac/m² de fenêtre, double fenêtre ou porte-fenêtre) :
      H1 5 300 ; H2 4 300 ; H3 2 900 ;
    - facteur correctif : bureaux / enseignement / commerces 0,6 ;
      hotellerie_restauration 0,7 ; sante 1,3 ; autres 0,6 ;
    - S : surface totale des fenêtres, doubles fenêtres et portes-fenêtres
      (m²).

    Source : PDF vA54-3, section 5.
    Non vérifié : performances Uw / Sw exigées (section 3).

    vA27-2 (engagements du 22/12/2017 au 31/12/2023, PDF vA27-2, section 5
    relue sur l'image) : le montant dépend aussi de l'énergie de chauffage
    (`energie_chauffage` 'electricite' / 'combustible', REQUIS pour cette
    version, ignoré sinon) — électricité / combustible : H1 3 500 / 5 500 ;
    H2 2 800 / 4 500 ; H3 1 900 / 3 000 ; facteurs de secteur identiques.
    """
    f = "BAT-EN-104"
    v = _version(f, version_fiche, _V_EN_104)
    if v == "A27-2":
        z, e, fc, k = _en_elec_comb(f, _EN104_ZONE_A27_2, _EN104_SECTEUR,
                                    surface, zone, departement,
                                    energie_chauffage, secteur_activite)
        return _resultat(k, zone=z, montant_unitaire=e,
                         facteur_correctif=fc, version=v)
    z = zone_climatique(zone, departement)
    fc = choisir(_EN104_SECTEUR, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(_EN104_ZONE[z] * fc * s, zone=z, facteur_correctif=fc,
                     version=v)


_EN106 = {"bureaux": {"existant": 1400, "neuf": 1000},
          "commerce": {"existant": 1800, "neuf": 1300},
          "hotellerie": {"existant": 2800, "neuf": 2000},
          "enseignement": {"existant": 1600, "neuf": 1100},
          "sante": {"existant": 2500, "neuf": 1800},
          "autres": {"existant": 1400, "neuf": 1000}}


#: BAT-EN-106, versions codées vA33-2 et vA64-3 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: PDF vA33-2 numérisé (aucun texte extractible) :
#: tableau relu sur l'image, mêmes montants existant / neuf.
_V_EN_106 = ("A33-2", "A64-3")


def BAT_EN_106(surface, secteur_activite=None, batiment=None, *,
               version_fiche=None):
    """BAT-EN-106 — Isolation de combles ou de toitures, France d'outre-mer
    (vA64-3).

    kWh cumac = montant(secteur, bâtiment existant/neuf) × S

    - montant (kWh cumac/m² d'isolant posé), existant / neuf :
      bureaux 1 400 / 1 000 ; commerce 1 800 / 1 300 ;
      hotellerie 2 800 / 2 000 ; enseignement 1 600 / 1 100 ;
      sante 2 500 / 1 800 ; autres 1 400 / 1 000 ;
    - batiment : 'existant' ou 'neuf' ;
    - S : surface d'isolant posé (m²).

    Source : PDF vA64-3, section 5.
    Non vérifié : localisation outre-mer, performances d'isolant (section 3).
    """
    f = "BAT-EN-106"
    v = _version(f, version_fiche, _V_EN_106)
    ligne = choisir(_EN106, _cle(secteur_activite, "secteur_activite", f),
                    "secteur_activite", f)
    m = choisir(ligne, _cle(batiment, "batiment", f), "batiment", f)
    s = positif(surface, "surface", f)
    return _resultat(m * s, montant_unitaire=m, version=v)


_EN107_ZONE = {"H1": {"electricite": 1800, "combustible": 2800},
               "H2": {"electricite": 1500, "combustible": 2300},
               "H3": {"electricite": 1000, "combustible": 1500}}
_EN107_SECTEUR = _secteurs_6(0.6, 0.7, 1.3, 0.6)


#: BAT-EN-107, versions codées vA27-2 et vA64-3 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: tableau vA27-2 relu sur l'image : mêmes montants
#: électricité / combustible et mêmes facteurs.
_V_EN_107 = ("A27-2", "A64-3")


def BAT_EN_107(surface, zone=None, departement=None, energie_chauffage=None,
               secteur_activite=None, *, version_fiche=None):
    """BAT-EN-107 — Isolation des toitures-terrasses (vA64-3).

    kWh cumac = montant(zone, énergie de chauffage) × facteur(secteur) × S

    - montant (kWh cumac/m² d'isolant), électricité / combustible :
      H1 1 800 / 2 800 ; H2 1 500 / 2 300 ; H3 1 000 / 1 500 ;
    - energie_chauffage : 'electricite' ou 'combustible' ;
    - facteur correctif : bureaux / enseignement / commerces 0,6 ;
      hotellerie_restauration 0,7 ; sante 1,3 ; autres 0,6 ;
    - S : surface d'isolant en m².

    Source : PDF vA64-3, section 5.
    Non vérifié : résistance thermique minimale, preuves (section 3).
    """
    f = "BAT-EN-107"
    v = _version(f, version_fiche, _V_EN_107)
    z, e, fc, k = _en_elec_comb(f, _EN107_ZONE, _EN107_SECTEUR, surface, zone,
                                departement, energie_chauffage,
                                secteur_activite)
    return _resultat(k, zone=z, montant_unitaire=e, facteur_correctif=fc,
                     version=v)


_EN108 = {"bureaux": {"existant": 920, "neuf": 660},
          "commerce": {"existant": 760, "neuf": 540},
          "hotellerie": {"existant": 1400, "neuf": 1000},
          "enseignement": {"existant": 810, "neuf": 580},
          "sante": {"existant": 1300, "neuf": 960},
          "autres": {"existant": 760, "neuf": 540}}


def BAT_EN_108(surface, secteur_activite=None, batiment=None, *,
               version_fiche=None):
    """BAT-EN-108 — Isolation des murs, France d'outre-mer (vA19-1).

    kWh cumac = montant(secteur, bâtiment existant/neuf) × S

    - montant (kWh cumac/m² d'isolant posé), existant / neuf :
      bureaux 920 / 660 ; commerce 760 / 540 ; hotellerie 1 400 / 1 000 ;
      enseignement 810 / 580 ; sante 1 300 / 960 ; autres 760 / 540 ;
    - batiment : 'existant' ou 'neuf' ;
    - S : surface d'isolant posé (m²).

    Source : PDF vA19-1, section 5.
    Non vérifié : surface totale du bâtiment <= 10 000 m² (section 1),
    conditions de la section 3.
    """
    f = "BAT-EN-108"
    v = _version(f, version_fiche, ("A19-1",))
    ligne = choisir(_EN108, _cle(secteur_activite, "secteur_activite", f),
                    "secteur_activite", f)
    m = choisir(ligne, _cle(batiment, "batiment", f), "batiment", f)
    s = positif(surface, "surface", f)
    return _resultat(m * s, montant_unitaire=m, version=v)


_DOM = ("reunion", "mayotte", "guyane", "martinique", "guadeloupe")
_EN109_EXISTANT = {"bureaux": 1200, "commerces": 1300, "hotellerie": 2100,
                   "enseignement": 1300, "sante": 2000}
_EN109_NEUF = {"bureaux": 860, "commerces": 950, "hotellerie": 1600,
               "enseignement": 900, "sante": 1400}


def BAT_EN_109(surface, secteur_activite=None, batiment=None,
               territoire=None, *, version_fiche=None):
    """BAT-EN-109 — Réduction des apports solaires par la toiture, France
    d'outre-mer (vA24-1).

    kWh cumac = montant(secteur, bâtiment, territoire) × S

    - montant (kWh cumac/m² de toiture protégée) :
      existant (tous territoires) : bureaux 1 200 ; commerces 1 300 ;
      hotellerie 2 100 ; enseignement 1 300 ; sante 2 000 ;
      neuf (Réunion, Mayotte, Guyane) : bureaux 860 ; commerces 950 ;
      neuf (tous territoires) : hotellerie 1 600 ; enseignement 900 ;
      sante 1 400 ;
    - batiment : 'existant' ou 'neuf' ;
    - territoire : 'reunion', 'mayotte', 'guyane', 'martinique',
      'guadeloupe' ;
    - S : surface de la toiture protégée (m²).

    La fiche n'a pas de ligne « autres secteurs » : un autre secteur lève
    ValueError. Bureaux et commerces NEUFS en Martinique et Guadeloupe : le
    tableau porte 0 et la section 1 les exclut du champ de la fiche ; la
    fonction lève ValueError plutôt que de rendre ce 0.

    Source : PDF vA24-1, sections 1 et 5.
    Non vérifié : surface totale <= 10 000 m², conditions de la section 3.
    """
    f = "BAT-EN-109"
    v = _version(f, version_fiche, ("A24-1",))
    sect = _cle(secteur_activite, "secteur_activite", f)
    bat = _cle(batiment, "batiment", f)
    ter = _cle(territoire, "territoire", f)
    if ter not in _DOM:
        raise ValueError("%s : territoire %r inconnu. Valeurs admises : %s."
                         % (f, territoire, ", ".join(_DOM)))
    if bat == "existant":
        m = choisir(_EN109_EXISTANT, sect, "secteur_activite", f)
    elif bat == "neuf":
        if sect in ("bureaux", "commerces") and ter in ("martinique",
                                                        "guadeloupe"):
            raise ValueError("%s : bureaux et commerces neufs en Martinique "
                             "et Guadeloupe sont exclus de la fiche (section "
                             "1 ; le tableau porte 0)." % f)
        m = choisir(_EN109_NEUF, sect, "secteur_activite", f)
    else:
        raise ValueError("%s : batiment = %r inconnu. Valeurs admises : "
                         "'existant', 'neuf'." % (f, batiment))
    s = positif(surface, "surface", f)
    return _resultat(m * s, montant_unitaire=m, version=v)


# Colonnes : existant ; neuf « bureau ou commerce en Martinique et
# Guadeloupe » ; neuf « autres ».
_EN110 = ((0.25, 0.4, {"existant": 1100, "neuf_bc_mg": 330, "neuf_autres": 760},
           "(]"),
          (None, 0.25, {"existant": 1600, "neuf_bc_mg": 640,
                        "neuf_autres": 1100}, "(]"))


def BAT_EN_110(surface, facteur_solaire, batiment=None, secteur_activite=None,
               territoire=None, *, version_fiche=None):
    """BAT-EN-110 — Protections des baies contre le rayonnement solaire,
    France d'outre-mer (vA25-1).

    kWh cumac = montant(FS, bâtiment, secteur/territoire) × S

    - montant (kWh cumac/m² de baie protégée) :
      0,25 < FS <= 0,4 : existant 1 100 ; neuf bureau ou commerce en
      Martinique et Guadeloupe 330 ; neuf autres 760 ;
      FS <= 0,25 : existant 1 600 ; neuf bureau/commerce Martinique et
      Guadeloupe 640 ; neuf autres 1 100 ;
    - batiment : 'existant' ou 'neuf' ;
    - secteur_activite et territoire : requis pour un bâtiment neuf ;
      secteur 'bureaux' ou 'commerces' en 'martinique' / 'guadeloupe' →
      colonne « bureau ou commerce », tout autre cas → « autres » ;
    - S : surface totale de baie selon son facteur solaire (m²). Pour des
      baies de FS différents, appeler la fonction par classe de FS et
      sommer.

    FS > 0,4 : hors tableau, ValueError.

    Source : PDF vA25-1, section 5.
    Non vérifié : surface totale <= 10 000 m², conditions de la section 3.
    """
    f = "BAT-EN-110"
    v = _version(f, version_fiche, ("A25-1",))
    fs = positif(facteur_solaire, "facteur_solaire", f)
    ligne = tranche(fs, _EN110, "facteur_solaire", f)
    bat = _cle(batiment, "batiment", f)
    if bat == "existant":
        col = "existant"
    elif bat == "neuf":
        sect = _cle(secteur_activite, "secteur_activite", f)
        ter = _cle(territoire, "territoire", f)
        if ter not in _DOM:
            raise ValueError("%s : territoire %r inconnu. Valeurs admises : "
                             "%s." % (f, territoire, ", ".join(_DOM)))
        bc_mg = (sect in ("bureaux", "commerces")
                 and ter in ("martinique", "guadeloupe"))
        col = "neuf_bc_mg" if bc_mg else "neuf_autres"
    else:
        raise ValueError("%s : batiment = %r inconnu. Valeurs admises : "
                         "'existant', 'neuf'." % (f, batiment))
    m = ligne[col]
    s = positif(surface, "surface", f)
    return _resultat(m * s, montant_unitaire=m, colonne=col, version=v)


_EN111 = {"bureaux": {"H1": 3300, "H2": 2800, "H3": 2100},
          "hotellerie_restauration": {"H1": 3700, "H2": 3200, "H3": 2300},
          "commerces": {"H1": 3300, "H2": 2900, "H3": 2100},
          "enseignement": {"H1": 4000, "H2": 3500, "H3": 2500},
          "sante": {"H1": 6600, "H2": 5500, "H3": 3900},
          "autres": {"H1": 3300, "H2": 2800, "H3": 2100}}


def BAT_EN_111(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-EN-111 — Fenêtre ou porte-fenêtre complète avec vitrage
    pariétodynamique (vA38-1).

    kWh cumac = montant(secteur, zone) × S

    - montant (kWh cumac/m²), H1 / H2 / H3 :
      bureaux 3 300 / 2 800 / 2 100 ;
      hotellerie_restauration 3 700 / 3 200 / 2 300 ;
      commerces 3 300 / 2 900 / 2 100 ; enseignement 4 000 / 3 500 / 2 500 ;
      sante 6 600 / 5 500 / 3 900 ; autres 3 300 / 2 800 / 2 100 ;
    - S : surface de fenêtres ou portes-fenêtres pariétodynamiques posées
      (m²).

    Source : PDF vA38-1, section 5.
    Non vérifié : France métropolitaine, hors parties communes (section 1),
    conditions de la section 3.
    """
    f = "BAT-EN-111"
    v = _version(f, version_fiche, ("A38-1",))
    z = zone_climatique(zone, departement)
    ligne = choisir(_EN111, _cle(secteur_activite, "secteur_activite", f),
                    "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(ligne[z] * s, zone=z, montant_unitaire=ligne[z],
                     version=v)


_EN112_ZONE = {"H1": 160, "H2": 170, "H3": 270}


def BAT_EN_112(surface, zone=None, departement=None, *, version_fiche=None):
    """BAT-EN-112 — Revêtements réflectifs en toiture (vA38-1).

    kWh cumac = montant(zone) × S

    - montant (kWh cumac/m² de toiture) : H1 160 ; H2 170 ; H3 270 ;
    - S : surface de toiture couverte par le revêtement réflectif (m²).

    Source : PDF vA38-1, section 5.
    Non vérifié : bâtiment à usage commercial (section 1), conditions de la
    section 3.
    """
    f = "BAT-EN-112"
    v = _version(f, version_fiche, ("A38-1",))
    z = zone_climatique(zone, departement)
    s = positif(surface, "surface", f)
    return _resultat(_EN112_ZONE[z] * s, zone=z, version=v)


_EN113_ZONE = {"H1": 5900, "H2": 4800, "H3": 3200}
_EN113_SECTEUR = _secteurs_6(0.6, 0.7, 1.3, 0.6)


def BAT_EN_113(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-EN-113 — Façade rideau ou semi-rideau avec vitrage isolant
    (vA54-1).

    kWh cumac = montant(zone) × facteur(secteur) × S

    - montant (kWh cumac/m² de façade) : H1 5 900 ; H2 4 800 ; H3 3 200 ;
    - facteur correctif : bureaux / enseignement / commerces 0,6 ;
      hotellerie_restauration 0,7 ; sante 1,3 ; autres 0,6 ;
    - S : surface totale de façade rideau ou semi-rideau (m²).

    Source : PDF vA54-1, section 5.
    Non vérifié : performances Ucw / Sw (section 3).
    """
    f = "BAT-EN-113"
    v = _version(f, version_fiche, ("A54-1",))
    z = zone_climatique(zone, departement)
    fc = choisir(_EN113_SECTEUR, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(_EN113_ZONE[z] * fc * s, zone=z, facteur_correctif=fc,
                     version=v)


# ---------------------------------------------------------------------------
# Équipements (BAT-EQ)
# ---------------------------------------------------------------------------

_EQ117_CAS3 = {"0": {False: 8500, True: 12500},
               "1": {False: 10300, True: 14100},
               "1bis": {False: 10300, True: 14100},
               "2": {False: 12700, True: 16300}}


def BAT_EQ_117(cas, puissance_positive=None, puissance_negative=None,
               option=None, regime_sature=None, *, version_fiche=None):
    """BAT-EQ-117 — Installation frigorifique utilisant du CO2 subcritique
    ou transcritique (vA40-2).

    - cas 1 (CO2 frigoporteur diphasique, froid positif) :
      kWh cumac = 7 300 × Pf+ ;
    - cas 2 (froid négatif seul en cascade, CO2 subcritique) :
      kWh cumac = 8 400 × Pf- ;
    - cas 3 (CO2 transcritique) : kWh cumac = montant(option, régime) ×
      (Pf+ + Pf-), montant en kWh cumac/kW, sans / avec alimentation des
      évaporateurs en régime saturé (option 3) :
      option '0' 8 500 / 12 500 ; '1' ou '1bis' 10 300 / 14 100 ;
      '2' 12 700 / 16 300.

    puissance_positive (Pf+) et puissance_negative (Pf-) : puissances
    frigorifiques utiles délivrées par les compresseurs neufs au CO2 (kW),
    compresseurs de secours exclus. En cas 3, l'une des deux peut valoir 0
    (positif seul ou négatif seul), pas les deux.
    regime_sature : booléen, requis en cas 3.

    Source : PDF vA40-2, sections 2 et 5.
    Non vérifié : type d'installation existante remplacée, PRG, puissance
    < 40 kW pour une installation neuve sans remplacement (section 2).
    """
    f = "BAT-EQ-117"
    v = _version(f, version_fiche, ("A40-2",))
    c = str(_requis(cas, "cas", f)).strip()
    if c == "1":
        p = positif(_requis(puissance_positive, "puissance_positive", f),
                    "puissance_positive", f)
        return _resultat(7300 * p, montant_unitaire=7300, version=v)
    if c == "2":
        p = positif(_requis(puissance_negative, "puissance_negative", f),
                    "puissance_negative", f)
        return _resultat(8400 * p, montant_unitaire=8400, version=v)
    if c == "3":
        o = str(_requis(option, "option", f)).strip().lower().replace(" ", "")
        ligne = choisir(_EQ117_CAS3, o, "option", f)
        if regime_sature not in (True, False):
            raise ValueError("%s : regime_sature doit valoir True ou False "
                             "en cas 3." % f)
        m = ligne[regime_sature]
        pp = positif(puissance_positive or 0, "puissance_positive", f,
                     strict=False)
        pn = positif(puissance_negative or 0, "puissance_negative", f,
                     strict=False)
        if pp + pn <= 0:
            raise ValueError("%s : Pf+ + Pf- doit être > 0." % f)
        return _resultat(m * (pp + pn), montant_unitaire=m, version=v)
    raise ValueError("%s : cas = %r inconnu. Valeurs admises : 1, 2, 3."
                     % (f, cas))


_EQ123 = {"chauffage_pompage": 13700, "ventilation": 16300,
          "refrigeration": 8000, "climatisation": 2000, "autres": 2000}


def BAT_EQ_123(puissance_nominale, application=None, *, version_fiche=None):
    """BAT-EQ-123 — Moto-variateur synchrone à aimants permanents ou à
    réluctance (vA25-2).

    kWh cumac = montant(application) × P

    - montant (kWh cumac/kW) : chauffage_pompage 13 700 ;
      ventilation (ventilation, renouvellement d'air) 16 300 ;
      refrigeration 8 000 ; climatisation 2 000 ; autres 2 000 ;
    - P : puissance électrique nominale du moto-variateur (kW) ; plusieurs
      moto-variateurs identiques : somme des puissances par application.

    Source : PDF vA25-2, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-EQ-123"
    v = _version(f, version_fiche, ("A25-2",))
    m = choisir(_EQ123, _cle(application, "application", f), "application", f)
    p = positif(puissance_nominale, "puissance_nominale", f)
    return _resultat(m * p, montant_unitaire=m, version=v)


def BAT_EQ_124(longueur, *, version_fiche=None):
    """BAT-EQ-124 — Fermeture des meubles frigorifiques de vente à
    température positive (vA15-1).

    kWh cumac = 25 600 × L, L longueur linéaire de porte en verre (m).

    Source : PDF vA15-1, section 5.
    Non vérifié : locaux de distribution alimentaire (section 1),
    conditions de la section 3.
    """
    f = "BAT-EQ-124"
    v = _version(f, version_fiche, ("A15-1",))
    l = positif(longueur, "longueur", f)
    return _resultat(25600 * l, version=v)


_EQ125 = {"simple": 6700, "double": 8200, "combine": 4600}


def BAT_EQ_125(longueur, type_meuble=None, *, version_fiche=None):
    """BAT-EQ-125 — Fermeture des meubles frigorifiques de vente à
    température négative (vA22-1).

    kWh cumac = montant(type de meuble) × L

    - montant (kWh cumac/m de couvercle) : simple 6 700 ; double 8 200 ;
      combine 4 600 ;
    - L : longueur totale de couvercles installés (m).

    Source : PDF vA22-1, section 5.
    Non vérifié : type de local (section 1), conditions de la section 3.
    """
    f = "BAT-EQ-125"
    v = _version(f, version_fiche, ("A22-1",))
    m = choisir(_EQ125, _cle(type_meuble, "type_meuble", f), "type_meuble", f)
    l = positif(longueur, "longueur", f)
    return _resultat(m * l, montant_unitaire=m, version=v)


_EQ129 = {"H1": {"commerces": 9500, "autres": 3400},
          "H2": {"commerces": 10800, "autres": 4000},
          "H3": {"commerces": 16000, "autres": 6400}}


def BAT_EQ_129(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-EQ-129 — Lanterneaux d'éclairage zénithal (vA26-1).

    kWh cumac = montant(zone, secteur) × S

    - montant (kWh cumac/m²), commerces / autres : H1 9 500 / 3 400 ;
      H2 10 800 / 4 000 ; H3 16 000 / 6 400 ;
    - secteur_activite : 'commerces' ou 'autres' ;
    - S : aire de la projection horizontale de la surface éclairante de la
      paroi translucide (At flat) de l'ensemble des lanterneaux (m²).

    Source : PDF vA26-1, section 5.
    Non vérifié : France métropolitaine (section 1), section 3.
    """
    f = "BAT-EQ-129"
    v = _version(f, version_fiche, ("A26-1",))
    z = zone_climatique(zone, departement)
    m = choisir(_EQ129[z], _cle(secteur_activite, "secteur_activite", f),
                "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(m * s, zone=z, montant_unitaire=m, version=v)


# (confort hors datacenter, datacenter, réfrigération/conditionnement
# d'ambiance hors confort) par ΔT (°C).
_EQ130_SERIE = ((580, 2300, 1600), (790, 3100, 2200), (1000, 3900, 2800),
                (1200, 4800, 3400), (1500, 5800, 4000), (1700, 6800, 4700),
                (2000, 7800, 5300), (2300, 8900, 6000), (2600, 10100, 6800),
                (2900, 11300, 7500), (3200, 12600, 8300), (3600, 14000, 9100),
                (4000, 15500, 10000))
_EQ130 = {
    "eau": {8: (500, 1900, 1300), 7: (770, 3000, 2000),
            6: (1100, 4100, 2700)},
    "air_sec": {12 - i: _EQ130_SERIE[i] for i in range(13)},
    "evaporatif": {22 - i: _EQ130_SERIE[i] for i in range(13)},
}
_EQ130_APPLI = {"climatisation_confort": 0, "climatisation_datacenter": 1,
                "refrigeration": 2}


def BAT_EQ_130(puissance_nominale, systeme=None, delta_t=None,
               application=None, *, version_fiche=None):
    """BAT-EQ-130 — Système de condensation frigorifique à haute efficacité
    (vA22-1).

    kWh cumac = montant(système, ΔT, application) × P

    - systeme : 'eau' (condensation à eau seule sur nappe ou cours d'eau,
      ΔT tabulé 8, 7, 6 °C) ; 'air_sec' (condenseur à air sec ou condenseur
      à eau + aéroréfrigérant sec, ΔT de 12 à 0 °C) ; 'evaporatif'
      (condenseur évaporatif ou tour aéroréfrigérante, ΔT de 22 à 10 °C) ;
    - application : 'climatisation_confort' (hors datacenter),
      'climatisation_datacenter', 'refrigeration' (réfrigération ou
      conditionnement d'ambiance hors confort) ;
    - ΔT : écart température de condensation / eau en entrée, air sec ou
      air au bulbe humide (°C). Un ΔT absent du tableau prend la valeur
      « immédiatement supérieure » du tableau (règle écrite par la fiche,
      appliquée aussi sous le minimum tabulé) ; ΔT au-dessus du maximum du
      tableau : ValueError ;
    - P : puissance électrique nominale totale du groupe de production de
      froid (kW), compresseurs de secours exclus.

    Tableaux complets : `_EQ130` (relus sur le rendu du PDF ; les tableaux
    air sec et évaporatif portent la même série de montants, décalée de
    10 °C).

    Source : PDF vA22-1, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-EQ-130"
    v = _version(f, version_fiche, ("A22-1",))
    table = choisir(_EQ130, _cle(systeme, "systeme", f), "systeme", f)
    col = choisir(_EQ130_APPLI, _cle(application, "application", f),
                  "application", f)
    dt = float(_requis(delta_t, "delta_t", f))
    if dt < 0:
        raise ValueError("%s : delta_t = %r doit être >= 0." % (f, delta_t))
    candidats = sorted(t for t in table if t >= dt)
    if not candidats:
        raise ValueError("%s : delta_t = %r au-dessus du maximum du tableau "
                         "(%d °C) pour le système %r."
                         % (f, delta_t, max(table), systeme))
    t = candidats[0]
    m = table[t][col]
    p = positif(puissance_nominale, "puissance_nominale", f)
    return _resultat(m * p, delta_t_retenu=t, montant_unitaire=m, version=v)


_EQ131_SECTEUR = {"commerce": 1.0, "bureaux": 0.75, "autres": 0.6}
_EQ131_ZONE = {"metropole": 1.0, "outre_mer": 1.5}


def BAT_EQ_131(surface, secteur_activite=None, localisation=None, *,
               version_fiche=None):
    """BAT-EQ-131 — Conduits de lumière naturelle (vA15-1).

    kWh cumac = 28 500 × facteur(secteur) × facteur(zone) × S

    - facteur secteur : commerce 1 ; bureaux 0,75 ; autres 0,6 ;
    - localisation : 'metropole' 1 ; 'outre_mer' 1,5 ;
    - S : somme des sections de tous les tubes installés (m²).

    Source : PDF vA15-1, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-EQ-131"
    v = _version(f, version_fiche, ("A15-1",))
    fs = choisir(_EQ131_SECTEUR, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    fz = choisir(_EQ131_ZONE, _cle(localisation, "localisation", f),
                 "localisation", f)
    s = positif(surface, "surface", f)
    return _resultat(28500 * fs * fz * s, facteur_secteur=fs,
                     facteur_zone=fz, version=v)


_EQ134 = {
    "D": {"armoire_verticale": 22600, "armoire_horizontale": 6300,
          "congelateur_vertical": 18400, "congelateur_horizontal": 9900},
    "C": {"armoire_verticale": 31000, "armoire_horizontale": 8700,
          "congelateur_vertical": 30800, "congelateur_horizontal": 14700},
    "B": {"armoire_verticale": 38200, "armoire_horizontale": 10500,
          "congelateur_vertical": 41200, "congelateur_horizontal": 18800},
    "A": {"armoire_verticale": 43800, "armoire_horizontale": 12100,
          "congelateur_vertical": 49400, "congelateur_horizontal": 21900},
}


def BAT_EQ_134(longueur, classe_energetique=None, type_meuble=None, *,
               version_fiche=None):
    """BAT-EQ-134 — Meuble frigorifique de vente performant (vA58-2).

    kWh cumac = montant(classe, type) × L

    - classe_energetique : 'A', 'B', 'C', 'D' ;
    - type_meuble : 'armoire_verticale' (armoires verticales,
      semi-verticales et mixtes), 'armoire_horizontale',
      'congelateur_vertical' (verticaux et mixtes),
      'congelateur_horizontal' ;
    - montants (kWh cumac/ml), armoire vert. / armoire horiz. / congél.
      vert. / congél. horiz. : D 22 600 / 6 300 / 18 400 / 9 900 ;
      C 31 000 / 8 700 / 30 800 / 14 700 ; B 38 200 / 10 500 / 41 200 /
      18 800 ; A 43 800 / 12 100 / 49 400 / 21 900 ;
    - L : longueur totale de meubles installés (m).

    Source : PDF vA58-2, section 5.
    Non vérifié : classe énergétique réelle du meuble et section 3.
    """
    f = "BAT-EQ-134"
    v = _version(f, version_fiche, ("A58-2",))
    c = str(_requis(classe_energetique, "classe_energetique", f)).strip()
    ligne = choisir(_EQ134, c.upper(), "classe_energetique", f)
    m = choisir(ligne, _cle(type_meuble, "type_meuble", f), "type_meuble", f)
    l = positif(longueur, "longueur", f)
    return _resultat(m * l, montant_unitaire=m, version=v)


_EQ135 = ((100, 200, 3100, "(]"), (200, None, 2500, "()"))


def BAT_EQ_135(puissance_nominale, *, version_fiche=None):
    """BAT-EQ-135 — Dispositif performant d'alimentation sans interruption
    (vA65-2).

    kWh cumac = montant(tranche de P) × P

    - 100 kW < P <= 200 kW : 3 100 kWh cumac/kW ; P > 200 kW : 2 500 ;
    - P : puissance active de sortie assignée de l'ASI (kW).
    P <= 100 kW : hors tableau, ValueError.

    Source : PDF vA65-2, section 5.
    Non vérifié : centre de données, conditions de la section 3.
    """
    f = "BAT-EQ-135"
    v = _version(f, version_fiche, ("A65-2",))
    p = positif(puissance_nominale, "puissance_nominale", f)
    m = tranche(p, _EQ135, "puissance_nominale", f)
    return _resultat(m * p, montant_unitaire=m, version=v)


# ---------------------------------------------------------------------------
# Services (BAT-SE)
# ---------------------------------------------------------------------------

def _secteurs(bureaux, enseignement, commerces, hotellerie_restauration,
              sante, autres):
    """Table secteur -> valeur aux six clés communes : bureaux,
    enseignement, commerces, hotellerie_restauration, sante, autres."""
    return {"bureaux": bureaux, "enseignement": enseignement,
            "commerces": commerces,
            "hotellerie_restauration": hotellerie_restauration,
            "sante": sante, "autres": autres}


_SE103_ZONE = {"H1": 120, "H2": 100, "H3": 67}


def BAT_SE_103(surface, zone=None, departement=None, *, version_fiche=None):
    """BAT-SE-103 — Réglage des organes d'équilibrage d'une installation de
    chauffage à eau chaude (vA19-1).

    kWh cumac = montant(zone) × S

    - montant (kWh cumac/m²) : H1 120 ; H2 100 ; H3 67 ;
    - S : surface chauffée (m²).

    Source : PDF vA19-1, section 5.
    Non vérifié : installation collective à eau chaude, section 3.
    """
    f = "BAT-SE-103"
    v = _version(f, version_fiche, ("A19-1",))
    z = zone_climatique(zone, departement)
    s = positif(surface, "surface", f)
    return _resultat(_SE103_ZONE[z] * s, zone=z, version=v)


_SE104_DUREE = {2: (23, 19, 13), 3: (34, 28, 18), 4: (44, 36, 24),
                5: (54, 44, 30), 6: (64, 52, 35), 7: (73, 60, 40),
                8: (82, 67, 45), 9: (90, 74, 49), 10: (99, 81, 54)}
_SE104_F = {
    "eau_chaude_sanitaire": {"bureaux": 0.06, "hotellerie_restauration": 0.38,
                             "commerces": 0.16, "sante": 0.32,
                             "enseignement": 0.14,
                             "sport_loisirs_culture": 0.52},
    "climatisation": {"bureaux": 0.28, "hotellerie_restauration": 0.26,
                      "commerces": 0.25, "sante": 0.13, "enseignement": 0.02,
                      "sport_loisirs_culture": 0.13},
    "electricite_specifique": {"bureaux": 0.78,
                               "hotellerie_restauration": 1.09,
                               "commerces": 0.82, "sante": 0.32,
                               "enseignement": 0.20,
                               "sport_loisirs_culture": 0.41},
}


def BAT_SE_104(surface, duree_garantie, zone=None, departement=None,
               postes=(), secteur_activite=None, *, version_fiche=None):
    """BAT-SE-104 — Contrat de Performance Énergétique Services
    (CPE Services) (vA31-1).

    kWh cumac = montant(durée de garantie, zone) × S × F, F = 1 + Σf

    - montant (kWh cumac/m² chauffé), H1 / H2 / H3 : 2 ans 23 / 19 / 13 ;
      3 ans 34 / 28 / 18 ; 4 ans 44 / 36 / 24 ; 5 ans 54 / 44 / 30 ;
      6 ans 64 / 52 / 35 ; 7 ans 73 / 60 / 40 ; 8 ans 82 / 67 / 45 ;
      9 ans 90 / 74 / 49 ; 10 ans ou plus 99 / 81 / 54 ;
    - duree_garantie : nombre ENTIER d'années pleines (>= 2) ; une durée
      non entière lève ValueError (c'est à l'appelant de compter les années
      pleines) ;
    - postes : postes inclus au périmètre en plus du chauffage, parmi
      'eau_chaude_sanitaire', 'climatisation' (pour le confort),
      'electricite_specifique' ;
    - secteur_activite (requis si postes non vide) : 'bureaux',
      'hotellerie_restauration', 'commerces', 'sante', 'enseignement',
      'sport_loisirs_culture' ; facteurs f (ECS / clim / élec. spéc.) :
      bureaux 0,06 / 0,28 / 0,78 ; hotellerie_restauration 0,38 / 0,26 /
      1,09 ; commerces 0,16 / 0,25 / 0,82 ; sante 0,32 / 0,13 / 0,32 ;
      enseignement 0,14 / 0,02 / 0,20 ; sport_loisirs_culture 0,52 /
      0,13 / 0,41. La fiche ne donne pas de f pour un autre secteur :
      ValueError ;
    - S : surface chauffée prise en compte dans le CPE (m²).

    Source : PDF vA31-1, section 5.
    Non vérifié : contenu du CPE, garantie de résultat (section 3).
    """
    f = "BAT-SE-104"
    v = _version(f, version_fiche, ("A31-1",))
    z = zone_climatique(zone, departement)
    d = float(_requis(duree_garantie, "duree_garantie", f))
    if d != int(d):
        raise ValueError("%s : duree_garantie = %r doit être un nombre "
                         "entier d'années pleines." % (f, duree_garantie))
    d = int(d)
    if d < 2:
        raise ValueError("%s : duree_garantie = %r < 2 ans, hors tableau."
                         % (f, duree_garantie))
    m = _SE104_DUREE[min(d, 10)][("H1", "H2", "H3").index(z)]
    if isinstance(postes, str):
        postes = (postes,)
    somme_f = 0.0
    postes = tuple(_cle(p, "postes", f) for p in postes)
    if len(set(postes)) != len(postes):
        raise ValueError("%s : poste répété dans %r." % (f, postes))
    if postes:
        sect = _cle(secteur_activite, "secteur_activite", f)
        for p in postes:
            ligne = choisir(_SE104_F, p, "postes", f)
            somme_f += choisir(ligne, sect, "secteur_activite", f)
    F = 1.0 + somme_f
    s = positif(surface, "surface", f)
    return _resultat(m * s * F, zone=z, montant_unitaire=m, F=F, version=v)


_SE105_ZONE = {"H1": 130, "H2": 110, "H3": 72}
_SE105_SECTEUR = _secteurs(1.2, 0.8, 0.9, 1.3, 1.0, 0.8)


def BAT_SE_105(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-SE-105 — Abaissement de la température de retour vers un réseau
    de chaleur (vA32-1).

    kWh cumac = montant(zone) × facteur(secteur) × S

    - montant (kWh cumac/m²) : H1 130 ; H2 110 ; H3 72 ;
    - facteur : bureaux 1,2 ; enseignement 0,8 ; sante 1 ; commerces 0,9 ;
      hotellerie_restauration 1,3 ; autres 0,8 ;
    - S : surface chauffée (m²).

    Source : PDF vA32-1, section 5.
    Non vérifié : France métropolitaine, raccordement existant, section 3.
    """
    f = "BAT-SE-105"
    v = _version(f, version_fiche, ("A32-1",))
    z = zone_climatique(zone, departement)
    fc = choisir(_SE105_SECTEUR, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(_SE105_ZONE[z] * fc * s, zone=z, facteur_correctif=fc,
                     version=v)


# ---------------------------------------------------------------------------
# Thermique (BAT-TH)
# ---------------------------------------------------------------------------

def _zone_secteur_surface(f, table_zone, table_secteur, surface, zone,
                          departement, secteur_activite):
    z = zone_climatique(zone, departement)
    fc = choisir(table_secteur, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return z, fc, table_zone[z] * fc * s


_TH103_ZONE = {"H1": 210, "H2": 170, "H3": 110}
_TH103_SECTEUR = _secteurs(1.2, 0.8, 0.9, 1.3, 0.9, 0.8)


def BAT_TH_103(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-TH-103 — Plancher chauffant hydraulique à basse température
    (vA31-2).

    kWh cumac = montant(zone) × S × facteur(secteur)

    - montant (kWh cumac/m²) : H1 210 ; H2 170 ; H3 110 ;
    - facteur : bureaux 1,2 ; enseignement 0,8 ; commerces 0,9 ;
      hotellerie_restauration 1,3 ; sante 0,9 ; autres 0,8 ;
    - S : surface chauffée par le plancher chauffant (m²).

    Source : PDF vA31-2, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-103"
    v = _version(f, version_fiche, ("A31-2",))
    z, fc, k = _zone_secteur_surface(f, _TH103_ZONE, _TH103_SECTEUR, surface,
                                     zone, departement, secteur_activite)
    return _resultat(k, zone=z, facteur_correctif=fc, version=v)


_TH105_ZONE = {"H1": 56, "H2": 46, "H3": 31}
_TH105_SECTEUR = _secteurs(1.2, 0.8, 0.9, 1.3, 1.0, 0.8)


def BAT_TH_105(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-TH-105 — Radiateur basse température pour un chauffage central
    (vA32-2).

    kWh cumac = montant(zone) × S × facteur(secteur)

    - montant (kWh cumac/m²) : H1 56 ; H2 46 ; H3 31 ;
    - facteur : bureaux 1,2 ; enseignement 0,8 ; sante 1 ; commerces 0,9 ;
      hotellerie_restauration 1,3 ; autres 0,8 ;
    - S : surface chauffée par les radiateurs basse température (m²).

    Source : PDF vA32-2, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-105"
    v = _version(f, version_fiche, ("A32-2",))
    z, fc, k = _zone_secteur_surface(f, _TH105_ZONE, _TH105_SECTEUR, surface,
                                     zone, departement, secteur_activite)
    return _resultat(k, zone=z, facteur_correctif=fc, version=v)


_TH108 = _secteurs({"combustible": 66, "electricite": 37},
                   {"combustible": 43, "electricite": 24},
                   {"combustible": 47, "electricite": 27},
                   {"combustible": 78, "electricite": 29},
                   {"combustible": 54, "electricite": 31},
                   {"combustible": 43, "electricite": 24})
_ZONE_11_09_06 = {"H1": 1.1, "H2": 0.9, "H3": 0.6}


def BAT_TH_108(surface, zone=None, departement=None, secteur_activite=None,
               energie_chauffage=None, *, version_fiche=None):
    """BAT-TH-108 — Système de régulation par programmation d'intermittence
    (vA22-1).

    kWh cumac = montant(secteur, énergie) × S × facteur(zone)

    - montant (kWh cumac/m²), combustible / électricité : bureaux 66 / 37 ;
      enseignement 43 / 24 ; commerces 47 / 27 ;
      hotellerie_restauration 78 / 29 ; sante 54 / 31 ; autres 43 / 24 ;
    - energie_chauffage : 'combustible' ou 'electricite' ;
    - facteur zone : H1 1,1 ; H2 0,9 ; H3 0,6 ;
    - S : surface chauffée gérée par le système (m²).

    Source : PDF vA22-1, section 5.
    Non vérifié : surface totale chauffée <= 10 000 m² (section 1),
    section 3.
    """
    f = "BAT-TH-108"
    v = _version(f, version_fiche, ("A22-1",))
    z = zone_climatique(zone, departement)
    ligne = choisir(_TH108, _cle(secteur_activite, "secteur_activite", f),
                    "secteur_activite", f)
    m = choisir(ligne, _cle(energie_chauffage, "energie_chauffage", f),
                "energie_chauffage", f)
    s = positif(surface, "surface", f)
    return _resultat(m * s * _ZONE_11_09_06[z], zone=z, montant_unitaire=m,
                     version=v)


_TH109 = _secteurs(69, 43, 55, 82, 53, 43)
#: vA31-2 (31/07/2019 - 31/12/2023), PDF vA31-2 section 5 relue sur l'image.
_TH109_A31_2 = _secteurs(100, 68, 82, 120, 84, 68)
_V_TH_109 = ("A31-2", "A54-3")


def BAT_TH_109(surface, zone=None, departement=None, secteur_activite=None,
               *, version_fiche=None):
    """BAT-TH-109 — Optimiseur de relance en chauffage collectif
    (vA54-3).

    kWh cumac = montant(secteur) × S × facteur(zone)

    - montant (kWh cumac/m²) : bureaux 69 ; enseignement 43 ; sante 53 ;
      commerces 55 ; hotellerie_restauration 82 ; autres 43 ;
    - facteur zone : H1 1,1 ; H2 0,9 ; H3 0,6 ;
    - S : surface chauffée gérée par l'optimiseur de relance (m²).

    Source : PDF vA54-3, section 5.
    Non vérifié : conditions de la section 3.

    vA31-2 (engagements du 31/07/2019 au 31/12/2023, PDF vA31-2, section 5
    relue sur l'image) : même formule, montants plus élevés — bureaux 100 ;
    enseignement 68 ; sante 84 ; commerces 82 ; hotellerie_restauration
    120 ; autres 68 kWh cumac/m² ; facteurs de zone identiques.
    """
    f = "BAT-TH-109"
    v = _version(f, version_fiche, _V_TH_109)
    z = zone_climatique(zone, departement)
    table = _TH109_A31_2 if v == "A31-2" else _TH109
    m = choisir(table, _cle(secteur_activite, "secteur_activite", f),
                "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(m * s * _ZONE_11_09_06[z], zone=z, montant_unitaire=m,
                     version=v)


_TH110 = {
    "chauffage": ({"H1": 150, "H2": 130, "H3": 80},
                  _secteurs(1.2, 0.8, 0.9, 1.4, 1.0, 0.8)),
    "chauffage_ecs": ({"H1": 190, "H2": 160, "H3": 120},
                      _secteurs(1.1, 0.7, 0.8, 1.6, 1.1, 0.7)),
}


def BAT_TH_110(surface, usage=None, zone=None, departement=None,
               secteur_activite=None, coefficient_r=None,
               puissance_equipee=None, puissance_chaufferie=None, *,
               version_fiche=None):
    """BAT-TH-110 — Récupérateur de chaleur à condensation (vA15-1).

    kWh cumac = montant(usage, zone) × S × facteur(usage, secteur) × R

    - usage 'chauffage' : H1 150 ; H2 130 ; H3 80 kWh cumac/m² ; facteur
      bureaux 1,2 ; enseignement 0,8 ; sante 1,0 ; commerces 0,9 ;
      hotellerie_restauration 1,4 ; autres 0,8 ;
    - usage 'chauffage_ecs' (chauffage et eau chaude sanitaire) : H1 190 ;
      H2 160 ; H3 120 ; facteur bureaux 1,1 ; enseignement 0,7 ;
      sante 1,1 ; commerces 0,8 ; hotellerie_restauration 1,6 ; autres 0,7 ;
    - S : surface chauffée (m²) ;
    - R : soit `coefficient_r` donné (0 < R <= 1) selon les règles de la
      fiche (cas avec BAT-TH-102, 140, 141), soit, dans le seul cas « la
      rénovation ne met en œuvre que des équipements BAT-TH-110 »,
      `puissance_equipee` (chaudière(s) nouvellement équipée(s)) et
      `puissance_chaufferie` (puissance totale après travaux, secours
      exclus) : R = Péquipée / Pchaufferie si ce rapport est < 1/3,
      sinon R = 1. Donner les deux voies à la fois : ValueError.

    Source : PDF vA15-1, section 5.
    Non vérifié : surface totale chauffée <= 10 000 m², et le choix du cas
    de calcul de R quand d'autres fiches sont combinées (à la charge de
    l'appelant, qui fournit alors R).
    """
    f = "BAT-TH-110"
    v = _version(f, version_fiche, ("A15-1",))
    zones, secteurs = choisir(_TH110, _cle(usage, "usage", f), "usage", f)
    z = zone_climatique(zone, departement)
    fc = choisir(secteurs, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    par_puissance = (puissance_equipee is not None
                     or puissance_chaufferie is not None)
    if coefficient_r is not None and par_puissance:
        raise ValueError("%s : donner soit coefficient_r, soit les "
                         "puissances, pas les deux." % f)
    if coefficient_r is not None:
        r = positif(coefficient_r, "coefficient_r", f)
        if r > 1:
            raise ValueError("%s : coefficient_r = %r > 1." % (f, r))
    elif par_puissance:
        pe = positif(_requis(puissance_equipee, "puissance_equipee", f),
                     "puissance_equipee", f)
        pc = positif(_requis(puissance_chaufferie, "puissance_chaufferie", f),
                     "puissance_chaufferie", f)
        if pe > pc:
            raise ValueError("%s : puissance_equipee > puissance_chaufferie."
                             % f)
        r = pe / pc if pe < pc / 3.0 else 1.0
    else:
        raise ValueError("%s : fournir coefficient_r ou puissance_equipee "
                         "et puissance_chaufferie." % f)
    s = positif(surface, "surface", f)
    return _resultat(zones[z] * s * fc * r, zone=z, facteur_correctif=fc,
                     R=r, version=v)


def BAT_TH_111(besoin_annuel, taux_couverture=None,
               production_solaire_utile=None, *, version_fiche=None):
    """BAT-TH-111 — Chauffe-eau solaire collectif, France métropolitaine
    (vA17-1).

    kWh cumac = B × T × 0,196 (toutes zones)

    - B : besoin annuel en eau chaude sanitaire à produire par l'énergie
      solaire (kWh/an), issu de l'étude de dimensionnement ;
    - T : taux de couverture en %, T = (PES / B) × 100 ; donner soit
      `taux_couverture` (%), soit `production_solaire_utile` PES (kWh/an),
      pas les deux ;
    - T > 100 % : ValueError (PES ne peut excéder B) ; `taux_couverture` <= 1 :
      ValueError (0,5 saisi pour 50 % rendrait un volume 100 fois trop petit).

    Source : PDF vA17-1, section 5.
    Non vérifié : conditions de la section 3 (étude de dimensionnement,
    capteurs certifiés...).
    """
    f = "BAT-TH-111"
    v = _version(f, version_fiche, ("A17-1",))
    b = positif(besoin_annuel, "besoin_annuel", f)
    if (taux_couverture is None) == (production_solaire_utile is None):
        raise ValueError("%s : donner soit taux_couverture (%%), soit "
                         "production_solaire_utile (kWh/an)." % f)
    if taux_couverture is not None:
        t = positif(taux_couverture, "taux_couverture", f)
        if t <= 1:
            raise ValueError("%s : taux_couverture = %r est attendu en %% (50 "
                             "pour 50 %%), pas en fraction."
                             % (f, taux_couverture))
    else:
        t = positif(production_solaire_utile, "production_solaire_utile",
                    f) / b * 100.0
    if t > 100:
        raise ValueError("%s : taux de couverture %g %% > 100 %%." % (f, t))
    return _resultat(b * t * 0.196, taux_couverture=t, version=v)


_TH112 = {"chauffage_pompage": 9600, "ventilation": 11400,
          "refrigeration": 3900, "climatisation": 990, "autres": 990}


def BAT_TH_112(puissance_nominale, application=None, *, version_fiche=None):
    """BAT-TH-112 — Système de variation électronique de vitesse sur un
    moteur asynchrone (vA22-2).

    kWh cumac = montant(application) × P

    - montant (kWh cumac/kW) : chauffage_pompage 9 600 ;
      ventilation (ventilation, renouvellement d'air) 11 400 ;
      refrigeration 3 900 ; climatisation 990 ; autres 990 ;
    - P : puissance nominale du moteur (kW) ; plusieurs moteurs
      identiques : somme par application.

    Source : PDF vA22-2, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-112"
    v = _version(f, version_fiche, ("A22-2",))
    m = choisir(_TH112, _cle(application, "application", f), "application", f)
    p = positif(puissance_nominale, "puissance_nominale", f)
    return _resultat(m * p, montant_unitaire=m, version=v)


_TH115 = {"bureaux": {"A": 1100, "A+": 2000, "A++": 2700, "A+++": 5100},
          "enseignement": {"A": 900, "A+": 1600, "A++": 2200, "A+++": 4100},
          "commerces": {"A": 1800, "A+": 3200, "A++": 4400, "A+++": 8200},
          "hotellerie_restauration": {"A": 1300, "A+": 2300, "A++": 3200,
                                      "A+++": 5900},
          "sante": {"A": 2000, "A+": 3700, "A++": 5100, "A+++": 9500},
          "autres": {"A": 900, "A+": 1600, "A++": 2200, "A+++": 4100}}
# (puissance frigorifique kW, BTU/h, facteur correctif F)
_TH115_F = ((2.05, 7000, 0.58), (2.64, 9000, 0.75), (3.52, 12000, 1.0),
            (4.40, 15000, 1.25), (5.28, 18000, 1.5), (6.16, 21000, 1.75),
            (7.03, 24000, 2.0), (8.21, 28000, 2.33))


def BAT_TH_115(secteur_activite=None, classe_energetique=None,
               puissance_frigorifique=None, puissance_btu=None, *,
               version_fiche=None):
    """BAT-TH-115 — Climatiseur performant, France d'outre-mer (vA15-2).

    kWh cumac = montant(secteur, classe) × F(puissance), par appareil.

    - montant (kWh cumac), A / A+ / A++ / A+++ : bureaux 1 100 / 2 000 /
      2 700 / 5 100 ; enseignement 900 / 1 600 / 2 200 / 4 100 ;
      commerces 1 800 / 3 200 / 4 400 / 8 200 ;
      hotellerie_restauration 1 300 / 2 300 / 3 200 / 5 900 ;
      sante 2 000 / 3 700 / 5 100 / 9 500 ; autres 900 / 1 600 / 2 200 /
      4 100 ;
    - F selon la puissance frigorifique, kW (BTU/h) : 2,05 (7 000) 0,58 ;
      2,64 (9 000) 0,75 ; 3,52 (12 000) 1 ; 4,40 (15 000) 1,25 ;
      5,28 (18 000) 1,5 ; 6,16 (21 000) 1,75 ; 7,03 (24 000) 2 ;
      8,21 (28 000) 2,33.

    ÉCART CONNU, DOCUMENTÉ, NON COMBLÉ : la fiche ne donne F que pour ces
    huit puissances ponctuelles, sans règle pour une puissance
    intermédiaire (ni tranche, ni interpolation, ni arrondi). Seules ces
    puissances sont donc acceptées (en kW à 0,005 près via
    `puissance_frigorifique`, ou exactement en BTU/h via `puissance_btu`) ;
    toute autre lève ValueError.

    Source : PDF vA15-2, sections 3 et 5.
    Non vérifié : climatiseur fixe mono/multisplit, surface <= 10 000 m².
    """
    f = "BAT-TH-115"
    v = _version(f, version_fiche, ("A15-2",))
    ligne = choisir(_TH115, _cle(secteur_activite, "secteur_activite", f),
                    "secteur_activite", f)
    c = str(_requis(classe_energetique, "classe_energetique", f)).strip()
    m = choisir(ligne, c.upper(), "classe_energetique", f)
    if (puissance_frigorifique is None) == (puissance_btu is None):
        raise ValueError("%s : donner soit puissance_frigorifique (kW), soit "
                         "puissance_btu (BTU/h)." % f)
    F = None
    for kw, btu, fc in _TH115_F:
        if puissance_frigorifique is not None:
            if abs(float(puissance_frigorifique) - kw) <= 0.005:
                F = fc
        elif float(puissance_btu) == btu:
            F = fc
    if F is None:
        raise ValueError("%s : puissance %r absente du tableau du facteur F "
                         "(valeurs admises en kW : %s) ; la fiche ne donne "
                         "pas de règle pour une puissance intermédiaire."
                         % (f, puissance_frigorifique if puissance_btu is None
                            else puissance_btu,
                            ", ".join("%.2f" % r[0] for r in _TH115_F)))
    return _resultat(m * F, montant_unitaire=m, facteur_correctif=F,
                     version=v)


_TH116_USAGES = ("chauffage", "refroidissement", "ecs", "eclairage",
                 "auxiliaire")
#: vA62-6 : arrêté du 24/10/2024 (JO du 16/11/2024, texte 16, annexe I), relu
#: sur l'image. Il remplace AVANT son entrée en vigueur la rédaction de l'arrêté
#: du 22/08/2024, de même numéro, dont la colonne ECS était décalée.
_TH116 = {
    "A": {"bureaux": (360, 233, 15, 184, 19),
          "enseignement": (170, 60, 30, 46, 6),
          "commerces": (520, 150, 32, None, 6),
          "hotellerie_restauration": (400, 60, 87, 65, 6),
          "sante": (150, 60, 82, None, 19)},
    "B": {"bureaux": (240, 97, 7, 90, 8),
          "enseignement": (100, 23, 13, 21, 3),
          "commerces": (250, 44, 14, None, 3),
          "hotellerie_restauration": (200, 23, 40, 30, 3),
          "sante": (90, 23, 38, None, 9)},
}
#: vA38-3 (01/11/2021 - 30/09/2022), PDF vA38-3 section 5 relue sur
#: l'image : montants plus élevés, éclairage chiffré en commerces et santé,
#: et une ligne « autres secteurs ». vA59-5 (01/01/2024 - 31/12/2024) :
#: mêmes montants SANS la ligne « autres secteurs » (PDF vA59-5, image).
_TH116_A38_3 = {
    "A": {"bureaux": (400, 260, 16, 190, 19),
          "enseignement": (200, 71, 89, 49, 8),
          "commerces": (560, 160, 32, 23, 8),
          "hotellerie_restauration": (420, 71, 34, 74, 8),
          "sante": (200, 71, 95, 12, 28),
          "autres": (200, 71, 16, 12, 8)},
    "B": {"bureaux": (300, 130, 8, 100, 10),
          "enseignement": (120, 35, 45, 24, 5),
          "commerces": (300, 66, 3, 23, 5),
          "hotellerie_restauration": (230, 35, 17, 40, 5),
          "sante": (140, 35, 48, 12, 18),
          "autres": (120, 35, 3, 12, 5)},
}
_TH116_A59_5 = {c: {k: t for k, t in lignes.items() if k != "autres"}
                for c, lignes in _TH116_A38_3.items()}
_V_TH_116 = ("A38-3", "A59-5", "A62-6")


def BAT_TH_116(surfaces, classe=None, zone=None, departement=None,
               secteur_activite=None, *, version_fiche=None):
    """BAT-TH-116 — Système de gestion technique du bâtiment pour le
    chauffage, l'eau chaude sanitaire, le refroidissement/climatisation,
    l'éclairage et les auxiliaires (vA62-6).

    kWh cumac = Σ_usages montant(classe, secteur, usage) × facteur(zone)
    × S_usage

    - classe : 'A' ou 'B' (classe du système installé) ;
    - surfaces : dict {usage: surface gérée pour cet usage (m²)}, usages
      'chauffage', 'refroidissement' (refroidissement/climatisation),
      'ecs' (surface chauffée gérée), 'eclairage', 'auxiliaire' ;
    - montants (kWh cumac/m²), chauffage / refroid. / ECS / éclairage /
      auxiliaire —
      classe A : bureaux 360 / 233 / 15 / 184 / 19 ; enseignement 170 /
      60 / 30 / 46 / 6 ; commerces 520 / 150 / 32 / - / 6 ;
      hotellerie_restauration 400 / 60 / 87 / 65 / 6 ; sante 150 / 60 /
      82 / - / 19 ;
      classe B : bureaux 240 / 97 / 7 / 90 / 8 ; enseignement 100 / 23 /
      13 / 21 / 3 ; commerces 250 / 44 / 14 / - / 3 ;
      hotellerie_restauration 200 / 23 / 40 / 30 / 3 ; sante 90 / 23 /
      38 / - / 9 ;
    - facteur zone : H1 1,1 ; H2 0,9 ; H3 0,6.

    La fiche n'a pas de ligne « autres secteurs » et porte « - » pour
    l'éclairage en commerces et santé : ces cas lèvent ValueError.

    Source : arrêté du 24/10/2024 (JO du 16/11/2024, texte 16, annexe I,
    NOR TECR2428117A), identique au PDF vA62-6 du ministère, section 5.
    Non vérifié : classe du système selon NF EN ISO 52120-1, exclusion des
    surfaces d'entrepôts et de stockage en commerce (renvoi *** de la
    fiche), conditions de la section 3.

    Versions antérieures (sections 5 relues sur l'image) :
    - vA38-3 (engagements du 01/11/2021 au 30/09/2022) : classe A —
      bureaux 400 / 260 / 16 / 190 / 19 ; enseignement 200 / 71 / 89 / 49 /
      8 ; commerces 560 / 160 / 32 / 23 / 8 ; hotellerie_restauration 420 /
      71 / 34 / 74 / 8 ; sante 200 / 71 / 95 / 12 / 28 ; autres 200 / 71 /
      16 / 12 / 8 ; classe B — bureaux 300 / 130 / 8 / 100 / 10 ;
      enseignement 120 / 35 / 45 / 24 / 5 ; commerces 300 / 66 / 3 / 23 / 5 ;
      hotellerie_restauration 230 / 35 / 17 / 40 / 5 ; sante 140 / 35 / 48 /
      12 / 18 ; autres 120 / 35 / 3 / 12 / 5 (classe au sens de
      NF EN 15232-1 dans cette version) ;
    - vA59-5 (engagements du 01/01/2024 au 31/12/2024) : mêmes montants que
      vA38-3, sans la ligne « autres secteurs » (ValueError).
    """
    f = "BAT-TH-116"
    v = _version(f, version_fiche, _V_TH_116)
    c = str(_requis(classe, "classe", f)).strip().upper()
    bareme = {"A38-3": _TH116_A38_3, "A59-5": _TH116_A59_5}.get(v, _TH116)
    table = choisir(bareme, c, "classe", f)
    ligne = choisir(table, _cle(secteur_activite, "secteur_activite", f),
                    "secteur_activite", f)
    z = zone_climatique(zone, departement)
    fz = _ZONE_11_09_06[z]
    if not isinstance(surfaces, dict) or not surfaces:
        raise ValueError("%s : surfaces doit être un dict non vide "
                         "{usage: m²}." % f)
    detail = {}
    total = 0.0
    for usage, surf in surfaces.items():
        u = _cle(usage, "usage", f)
        if u not in _TH116_USAGES:
            raise ValueError("%s : usage %r inconnu. Valeurs admises : %s."
                             % (f, usage, ", ".join(_TH116_USAGES)))
        m = ligne[_TH116_USAGES.index(u)]
        if m is None:
            raise ValueError("%s : pas de montant pour l'usage %r dans le "
                             "secteur %r (case « - » de la fiche)."
                             % (f, u, secteur_activite))
        k = m * fz * positif(surf, "surface " + u, f)
        detail[u] = k
        total += k
    return _resultat(total, zone=z, detail_par_usage=detail, version=v)


_TH121 = {"individuel": 0.148, "collectif_centralise": 0.086}


def BAT_TH_121(besoin_annuel, taux_couverture, type_chauffe_eau=None, *,
               version_fiche=None):
    """BAT-TH-121 — Chauffe-eau solaire, France d'outre-mer (vA35-3).

    kWh cumac = coef × B × T

    - type_chauffe_eau : 'individuel' (CESI et CES collectif à appoint
      individualisé) coef 0,148 ; 'collectif_centralise' (CES collectif à
      appoint centralisé) coef 0,086 ;
    - B : besoin annuel en ECS à produire par l'énergie solaire (kWh/an) ;
    - T : taux de couverture solaire en %, 50 < T <= 100 ; T >= 90 est
      pris égal à 90 (règle de la fiche). T hors ]50 ; 100] : ValueError.

    Source : PDF vA35-3, section 5.
    Non vérifié : localisation (Réunion, Mayotte, Guyane, Guadeloupe,
    Martinique), conditions de la section 3.
    """
    f = "BAT-TH-121"
    v = _version(f, version_fiche, ("A35-3",))
    coef = choisir(_TH121, _cle(type_chauffe_eau, "type_chauffe_eau", f),
                   "type_chauffe_eau", f)
    b = positif(besoin_annuel, "besoin_annuel", f)
    t = float(taux_couverture)
    if not 50 < t <= 100:
        raise ValueError("%s : taux_couverture = %r hors de ]50 ; 100] %%."
                         % (f, taux_couverture))
    t_retenu = min(t, 90.0)
    return _resultat(coef * b * t_retenu, taux_retenu=t_retenu, version=v)


_TH122 = {"bureaux": 560, "commerce": 180, "hotellerie": 340,
          "enseignement": 460, "sante": 210, "autres": 180}


def BAT_TH_122(surface, secteur_activite=None, *, version_fiche=None):
    """BAT-TH-122 — Programmateur d'intermittence pour la climatisation,
    France d'outre-mer (vA22-1).

    kWh cumac = montant(secteur) × S

    - montant (kWh cumac/m²) : bureaux 560 ; commerce 180 ;
      hotellerie 340 ; enseignement 460 ; sante 210 ; autres 180 ;
    - S : surface climatisée gérée par le programmateur (m²).

    Source : PDF vA22-1, section 5.
    Non vérifié : surface totale climatisée < 10 000 m², section 3.
    """
    f = "BAT-TH-122"
    v = _version(f, version_fiche, ("A22-1",))
    m = choisir(_TH122, _cle(secteur_activite, "secteur_activite", f),
                "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(m * s, montant_unitaire=m, version=v)


_TH125 = {
    "modulee_proportionnelle": ({"H1": 770, "H2": 630, "H3": 420},
                                {"bureaux": 0.48, "enseignement": 1.0,
                                 "restauration": 0.59, "autres": 0.54}),
    "modulee_presence": ({"H1": 690, "H2": 560, "H3": 380},
                         {"bureaux": 0.4, "enseignement": 1.0,
                          "restauration": 0.45, "autres": 0.51}),
    "debit_constant": ({"H1": 400, "H2": 330, "H3": 220},
                       {"bureaux": 0.4, "enseignement": 1.0,
                        "restauration": 0.53, "autres": 0.58}),
}


def BAT_TH_125(surface, type_ventilation=None, zone=None, departement=None,
               secteur_activite=None, *, version_fiche=None):
    """BAT-TH-125 — Ventilation mécanique simple flux à débit d'air
    constant ou modulé (vA32-2).

    kWh cumac = montant(type, zone) × facteur(type, secteur) × S

    - type_ventilation 'modulee_proportionnelle' : H1 770 ; H2 630 ;
      H3 420 ; facteur bureaux 0,48 ; enseignement 1 ; restauration 0,59 ;
      autres (autres locaux) 0,54 ;
    - 'modulee_presence' (détection de présence) : H1 690 ; H2 560 ;
      H3 380 ; facteur bureaux 0,4 ; enseignement 1 ; restauration 0,45 ;
      autres 0,51 ;
    - 'debit_constant' : H1 400 ; H2 330 ; H3 220 ; facteur bureaux 0,4 ;
      enseignement 1 ; restauration 0,53 ; autres 0,58 ;
    - 'hygroreglable_hotellerie' : ventilation hygroréglable en hôtellerie,
      assimilée par la fiche à la modulée proportionnelle « autres
      locaux » (secteur_activite ignoré) ;
    - S : surface ventilée (m²).

    Source : PDF vA32-2, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-125"
    v = _version(f, version_fiche, ("A32-2",))
    t = _cle(type_ventilation, "type_ventilation", f)
    if t == "hygroreglable_hotellerie":
        t, sect = "modulee_proportionnelle", "autres"
    else:
        sect = _cle(secteur_activite, "secteur_activite", f)
    zones, secteurs = choisir(_TH125, t, "type_ventilation", f)
    z = zone_climatique(zone, departement)
    fc = choisir(secteurs, sect, "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(zones[z] * fc * s, zone=z, facteur_correctif=fc,
                     version=v)


_TH126 = {
    "modulee_proportionnelle": ({"H1": 1000, "H2": 830, "H3": 560},
                                {"bureaux": 0.53, "enseignement": 1.0,
                                 "restauration": 0.68,
                                 "etablissement_sportif": 0.22,
                                 "autres": 0.71, "salles_250m3": 1.88}),
    "modulee_presence": ({"H1": 970, "H2": 800, "H3": 530},
                         {"bureaux": 0.51, "enseignement": 1.0,
                          "restauration": 0.63,
                          "etablissement_sportif": 0.17, "autres": 0.71}),
    "debit_constant": ({"H1": 850, "H2": 700, "H3": 460},
                       {"bureaux": 0.48, "enseignement": 1.0,
                        "restauration": 0.61, "etablissement_sportif": 0.52,
                        "autres": 0.71, "salles_250m3": 1.44}),
}


def BAT_TH_126(surface, type_ventilation=None, zone=None, departement=None,
               secteur_activite=None, *, version_fiche=None):
    """BAT-TH-126 — Ventilation mécanique double flux avec échangeur
    (vA32-2).

    kWh cumac = montant(type, zone) × facteur(type, secteur) × S

    - 'modulee_proportionnelle' : H1 1 000 ; H2 830 ; H3 560 ; facteur
      bureaux 0,53 ; enseignement 1 ; restauration 0,68 ;
      etablissement_sportif 0,22 ; autres 0,71 ; salles_250m3 1,88 ;
    - 'modulee_presence' : H1 970 ; H2 800 ; H3 530 ; facteur bureaux
      0,51 ; enseignement 1 ; restauration 0,63 ; etablissement_sportif
      0,17 ; autres 0,71 (pas de ligne salles > 250 m³ : exclues par la
      section 1, ValueError) ;
    - 'debit_constant' : H1 850 ; H2 700 ; H3 460 ; facteur bureaux 0,48 ;
      enseignement 1 ; restauration 0,61 ; etablissement_sportif 0,52 ;
      autres 0,71 ; salles_250m3 1,44 ;
    - salles_250m3 : salles d'un volume > 250 m³ (cinéma, salle des fêtes,
      polyvalente, conférence, spectacle, amphithéâtre) ;
    - S : surface ventilée (m²).

    Source : PDF vA32-2, sections 1 et 5.
    Non vérifié : conditions de la section 3 (efficacité de l'échangeur...).
    """
    f = "BAT-TH-126"
    v = _version(f, version_fiche, ("A32-2",))
    zones, secteurs = choisir(_TH126,
                              _cle(type_ventilation, "type_ventilation", f),
                              "type_ventilation", f)
    z = zone_climatique(zone, departement)
    fc = choisir(secteurs, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    return _resultat(zones[z] * fc * s, zone=z, facteur_correctif=fc,
                     version=v)


_TH127 = {
    "petite": _secteurs({"chauffage": 480, "chauffage_ecs": 510},
                        {"chauffage": 310, "chauffage_ecs": 360},
                        {"chauffage": 370, "chauffage_ecs": 420},
                        {"chauffage": 540, "chauffage_ecs": 680},
                        {"chauffage": 400, "chauffage_ecs": 540},
                        {"chauffage": 310, "chauffage_ecs": 330}),
    "grande": _secteurs({"chauffage": 370, "chauffage_ecs": 390},
                        {"chauffage": 240, "chauffage_ecs": 270},
                        {"chauffage": 280, "chauffage_ecs": 320},
                        {"chauffage": 410, "chauffage_ecs": 520},
                        {"chauffage": 310, "chauffage_ecs": 410},
                        {"chauffage": 240, "chauffage_ecs": 260}),
}


def BAT_TH_127(surface, puissance_souscrite, zone=None, departement=None,
               secteur_activite=None, usage=None, *, version_fiche=None):
    """BAT-TH-127 — Raccordement d'un bâtiment tertiaire à un réseau de
    chaleur (vA79-5).

    kWh cumac = montant(puissance souscrite, secteur, usage) ×
    facteur(zone) × S

    - puissance souscrite <= 400 kW, chauffage / chauffage + ECS :
      bureaux 480 / 510 ; enseignement 310 / 360 ; sante 400 / 540 ;
      commerces 370 / 420 ; hotellerie_restauration 540 / 680 ;
      autres 310 / 330 ;
    - puissance souscrite > 400 kW : bureaux 370 / 390 ; enseignement
      240 / 270 ; sante 310 / 410 ; commerces 280 / 320 ;
      hotellerie_restauration 410 / 520 ; autres 240 / 260 ;
    - usage : 'chauffage' ou 'chauffage_ecs' ;
    - facteur zone : H1 1,1 ; H2 0,9 ; H3 0,6 ;
    - S : surface chauffée raccordée (m²) ;
    - puissance_souscrite en kW.

    Source : PDF vA79-5, section 5.
    Non vérifié : conditions de la section 3 (taux EnR&R du réseau...).
    """
    f = "BAT-TH-127"
    v = _version(f, version_fiche, ("A79-5",))
    p = positif(puissance_souscrite, "puissance_souscrite", f)
    table = _TH127["petite" if p <= 400 else "grande"]
    ligne = choisir(table, _cle(secteur_activite, "secteur_activite", f),
                    "secteur_activite", f)
    m = choisir(ligne, _cle(usage, "usage", f), "usage", f)
    z = zone_climatique(zone, departement)
    s = positif(surface, "surface", f)
    return _resultat(m * _ZONE_11_09_06[z] * s, zone=z, montant_unitaire=m,
                     version=v)


_TH134 = {
    "climatisation_confort": {"H1": {"atmosphere": 2000, "eau": 670},
                              "H2": {"atmosphere": 1800, "eau": 480},
                              "H3": {"atmosphere": 1600, "eau": 290}},
    "climatisation_datacenter": {"H1": {"atmosphere": 22800, "eau": 14500},
                                 "H2": {"atmosphere": 20500, "eau": 13900},
                                 "H3": {"atmosphere": 20200, "eau": 11300}},
    "refrigeration": {"H1": {"atmosphere": 19100, "eau": 13400},
                      "H2": {"atmosphere": 17000, "eau": 12800},
                      "H3": {"atmosphere": 16400, "eau": 10500}},
}


def BAT_TH_134(puissance_nominale, application=None, condensation=None,
               zone=None, departement=None, *, version_fiche=None):
    """BAT-TH-134 — Régulation d'un groupe de production de froid pour
    une haute pression flottante, France métropolitaine (vA22-1).

    kWh cumac = montant(application, zone, condensation) × P

    - montant (kWh cumac/kW), condensation par rapport à l'atmosphère /
      à eau seule :
      climatisation_confort (hors datacenter) : H1 2 000 / 670 ;
      H2 1 800 / 480 ; H3 1 600 / 290 ;
      climatisation_datacenter : H1 22 800 / 14 500 ; H2 20 500 / 13 900 ;
      H3 20 200 / 11 300 ;
      refrigeration (ou conditionnement d'ambiance hors confort) :
      H1 19 100 / 13 400 ; H2 17 000 / 12 800 ; H3 16 400 / 10 500 ;
    - condensation : 'atmosphere' (air sec, aéroréfrigérant, évaporatif,
      tours) ou 'eau' (eau de nappe ou de cours d'eau seule) ;
    - P : puissance électrique nominale totale du groupe (kW), secours
      exclus.

    Source : PDF vA22-1, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-134"
    v = _version(f, version_fiche, ("A22-1",))
    table = choisir(_TH134, _cle(application, "application", f),
                    "application", f)
    z = zone_climatique(zone, departement)
    m = choisir(table[z], _cle(condensation, "condensation", f),
                "condensation", f)
    p = positif(puissance_nominale, "puissance_nominale", f)
    return _resultat(m * p, zone=z, montant_unitaire=m, version=v)


_TH135 = {"refrigeration": 2700, "climatisation_confort": 2500,
          "climatisation_datacenter": 4700}


def BAT_TH_135(puissance_nominale, application=None, *, version_fiche=None):
    """BAT-TH-135 — Régulation d'un groupe de production de froid pour
    une haute pression flottante, France d'outre-mer (vA26-1).

    kWh cumac = montant(application) × P

    - montant (kWh cumac/kW) : refrigeration 2 700 ;
      climatisation_confort (hors datacenter) 2 500 ;
      climatisation_datacenter 4 700 ;
    - P : puissance électrique nominale totale du groupe (kW), secours
      exclus.

    Source : PDF vA26-1, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-135"
    v = _version(f, version_fiche, ("A26-1",))
    m = choisir(_TH135, _cle(application, "application", f), "application", f)
    p = positif(puissance_nominale, "puissance_nominale", f)
    return _resultat(m * p, montant_unitaire=m, version=v)


def BAT_TH_139(duree_annuelle, puissance_recuperee, puissance_compresseurs,
               puissance_deja_recuperee=0.0, *, version_fiche=None):
    """BAT-TH-139 — Système de récupération de chaleur sur un groupe de
    production de froid (vA35-3).

    M (kWh cumac) = D × 9,9 × min(Précupérée ; 2 × Pcompresseurs −
    Pdéjà récupérée)

    - D : durée annuelle d'utilisation de la chaleur récupérée (h), issue
      de l'étude de dimensionnement (min entre la moyenne pondérée des
      durées des besoins et la durée de fonctionnement des compresseurs —
      calcul à la charge de l'appelant) ;
    - Précupérée : puissance thermique récupérée (kW) ;
    - Pcompresseurs : puissance électrique nominale des compresseurs
      raccordés (kW) (règles bi-étagé : nota 1 de la fiche) ;
    - Pdéjà récupérée : puissance déjà récupérée sur le groupe (kW).
    Limite <= 0 (aucune puissance récupérable) : ValueError explicite.

    Source : PDF vA35-3, section 5 (nota 2 : écrêtage de Précupérée).
    Non vérifié : étude de dimensionnement, section 3.
    """
    f = "BAT-TH-139"
    v = _version(f, version_fiche, ("A35-3",))
    d = positif(duree_annuelle, "duree_annuelle", f)
    if d > 8760:
        raise ValueError("%s : duree_annuelle = %r h > 8 760 h." % (f, d))
    pr = positif(puissance_recuperee, "puissance_recuperee", f)
    pc = positif(puissance_compresseurs, "puissance_compresseurs", f)
    pd = positif(puissance_deja_recuperee, "puissance_deja_recuperee", f,
                 strict=False)
    limite = 2.0 * pc - pd
    if limite <= 0:
        raise ValueError("%s : 2 × Pcompresseurs − Pdéjà récupérée = %g kW "
                         "<= 0 : aucune puissance récupérable au sens de la "
                         "fiche." % (f, limite))
    p = min(pr, limite)
    return _resultat(d * 9.9 * p, puissance_retenue=p,
                     ecretee=pr > limite, version=v)


_TH142 = {"H1": {"convectif": 3900, "radiatif": 1400},
          "H2": {"convectif": 4500, "radiatif": 1600},
          "H3": {"convectif": 4600, "radiatif": 1600}}
#: vA38-2 (01/11/2021 - 31/12/2023) et vA54-3 (01/01/2024 - 31/07/2025) :
#: même barème (sections 5 relues sur l'image, montants identiques), par
#: type de bâtiment, système, zone et tranche de hauteur h (m) :
#: 5 <= h < 7 ; 7 <= h < 10 ; 10 <= h < 15 ; 15 <= h < 20 ; h >= 20.
_TH142_HAUTEURS = ((5, 7, 0), (7, 10, 1), (10, 15, 2), (15, 20, 3),
                   (20, None, 4))
_TH142_A38_2 = {
    "sport_transport": {
        "convectif": {"H1": (900, 2700, 5100, 7200, 8000),
                      "H2": (1000, 3100, 5700, 7800, 8600),
                      "H3": (1300, 4000, 7000, 9100, 9900)},
        "radiatif": {"H1": (320, 950, 1800, 2500, 2800),
                     "H2": (350, 1090, 2000, 2700, 3000),
                     "H3": (460, 1400, 2500, 3200, 3500)}},
    "commerce_spectacle_loisirs_culte": {
        "convectif": {"H1": (600, 2000, 4000, 5800, 6700),
                      "H2": (700, 2200, 4400, 6300, 7100),
                      "H3": (900, 2800, 5200, 7200, 8000)},
        "radiatif": {"H1": (210, 700, 1400, 2000, 2300),
                     "H2": (250, 770, 1500, 2200, 2500),
                     "H3": (320, 980, 1800, 2500, 2800)}},
}
_V_TH_142 = ("A38-2", "A54-3", "A71-4")


def BAT_TH_142(zone=None, departement=None, puissance_convectif=None,
               puissance_radiatif=None, hauteur=None, type_batiment=None, *,
               version_fiche=None):
    """BAT-TH-142 — Système de déstratification d'air, France
    métropolitaine (vA71-4).

    kWh cumac = montant(zone, convectif) × Pconv + montant(zone, radiatif)
    × Prad (cumul admis par la fiche pour un local chauffé par les deux)

    - montant (kWh cumac/kW), convectif / radiatif : H1 3 900 / 1 400 ;
      H2 4 500 / 1 600 ; H3 4 600 / 1 600 ;
    - P : puissance nominale du système de chauffage du local déstratifié
      (kW), au moins l'une des deux > 0.

    Remarque : le montant convectif croît de H1 à H3 (3 900 < 4 500 <
    4 600), à l'inverse des autres fiches ; c'est bien ce qu'écrit le PDF
    (relu sur le rendu image).

    Source : PDF vA71-4, section 5.
    Non vérifié : hauteur sous plafond, local clos (section 3), prorata
    des volumes pour une chaudière commune (à la charge de l'appelant).

    vA38-2 (engagements du 01/11/2021 au 31/12/2023) et vA54-3 (du
    01/01/2024 au 31/07/2025), même barème (PDF, section 5 relue sur
    l'image) : le montant par kW dépend aussi de la hauteur du local et du
    type de bâtiment, deux paramètres REQUIS pour ces versions (ignorés
    sinon) :
    - `hauteur` (m) : tranches 5-7, 7-10, 10-15, 15-20, >= 20 (borne basse
      incluse) ; h < 5 m : hors tableau, ValueError ;
    - `type_batiment` : 'sport_transport' (activités sportives ou
      transports) ou 'commerce_spectacle_loisirs_culte' (commerce,
      spectacles ou conférences, loisirs, lieux de culte) ;
    - montants convectif (kWh cumac/kW), par tranche, H1 ; H2 ; H3 :
      sport_transport 900-2 700-5 100-7 200-8 000 ; 1 000-3 100-5 700-
      7 800-8 600 ; 1 300-4 000-7 000-9 100-9 900 ; commerce_... 600-
      2 000-4 000-5 800-6 700 ; 700-2 200-4 400-6 300-7 100 ; 900-2 800-
      5 200-7 200-8 000 ;
    - radiatif : sport_transport 320-950-1 800-2 500-2 800 ; 350-1 090-
      2 000-2 700-3 000 ; 460-1 400-2 500-3 200-3 500 ; commerce_...
      210-700-1 400-2 000-2 300 ; 250-770-1 500-2 200-2 500 ; 320-980-
      1 800-2 500-2 800.
    """
    f = "BAT-TH-142"
    v = _version(f, version_fiche, _V_TH_142)
    z = zone_climatique(zone, departement)
    pc = positif(puissance_convectif or 0, "puissance_convectif", f,
                 strict=False)
    pr = positif(puissance_radiatif or 0, "puissance_radiatif", f,
                 strict=False)
    if pc + pr <= 0:
        raise ValueError("%s : fournir puissance_convectif et/ou "
                         "puissance_radiatif > 0." % f)
    if v in ("A38-2", "A54-3"):
        if hauteur is None or type_batiment is None:
            raise ValueError("%s v%s : hauteur (m) et type_batiment "
                             "('sport_transport' ou "
                             "'commerce_spectacle_loisirs_culte') requis."
                             % (f, v))
        table = choisir(_TH142_A38_2,
                        _cle(type_batiment, "type_batiment", f),
                        "type_batiment", f)
        i = tranche(hauteur, _TH142_HAUTEURS, "hauteur", f)
        mc, mr = table["convectif"][z][i], table["radiatif"][z][i]
        return _resultat(mc * pc + mr * pr, zone=z, montant_convectif=mc,
                         montant_radiatif=mr, version=v)
    k = _TH142[z]["convectif"] * pc + _TH142[z]["radiatif"] * pr
    return _resultat(k, zone=z, version=v)


_TH143_CH = {"H1": 65, "H2": 57, "H3": 48}
_TH143_RA = {"H1": 9, "H2": 13, "H3": 24}
_TH143_FCH = {"sante_hebergement": (2.30, 2.35, 2.35),
              "hotels_hebergements": (2.20, 2.20, 2.20),
              "sante_sans_hebergement": (0.65, 0.60, 0.65),
              "bureaux_restauration_commerces": (0.60, 0.60, 0.60),
              "autres": (0.45, 0.45, 0.40)}
_TH143_FRA = {"sante_hebergement": (2.05, 2.10, 2.05),
              "hotels_hebergements": (3.10, 3.35, 2.60),
              "sante_sans_hebergement": (0.0, 0.0, 0.80),
              "bureaux_restauration_commerces": (1.85, 1.55, 0.95),
              "autres": (0.0, 0.0, 0.0)}


def BAT_TH_143(zone=None, departement=None, secteur_activite=None,
               surface_chauffee=None, surface_rafraichie=None, *,
               version_fiche=None):
    """BAT-TH-143 — Ventilo-convecteurs haute performance (vA16-1).

    kWh cumac = Mch + Mra
    Mch = montant_ch(zone) × S chauffée × facteur_ch(secteur, zone)
    Mra = montant_ra(zone) × S rafraîchie × facteur_ra(secteur, zone)

    - montant chauffage (kWh cumac/m²) : H1 65 ; H2 57 ; H3 48 ;
    - montant rafraîchissement : H1 9 ; H2 13 ; H3 24 ;
    - secteur_activite : 'sante_hebergement', 'hotels_hebergements'
      (hôtels et autres hébergements), 'sante_sans_hebergement',
      'bureaux_restauration_commerces', 'autres' ;
    - facteur chauffage H1 / H2 / H3 : sante_hebergement 2,30 / 2,35 /
      2,35 ; hotels_hebergements 2,20 / 2,20 / 2,20 ;
      sante_sans_hebergement 0,65 / 0,60 / 0,65 ;
      bureaux_restauration_commerces 0,60 / 0,60 / 0,60 ;
      autres 0,45 / 0,45 / 0,40 ;
    - facteur rafraîchissement H1 / H2 / H3 : sante_hebergement 2,05 /
      2,10 / 2,05 ; hotels_hebergements 3,10 / 3,35 / 2,60 ;
      sante_sans_hebergement 0 / 0 / 0,80 ;
      bureaux_restauration_commerces 1,85 / 1,55 / 0,95 ; autres 0 / 0 / 0.
      Les facteurs nuls sont des valeurs publiées par la fiche (Mra = 0
      dans ces cas), pas un défaut.
    - surface_chauffee et surface_rafraichie (m²) : au moins l'une > 0.

    Source : PDF vA16-1, section 5.
    Non vérifié : surface totale <= 10 000 m², section 3.
    """
    f = "BAT-TH-143"
    v = _version(f, version_fiche, ("A16-1",))
    z = zone_climatique(zone, departement)
    i = ("H1", "H2", "H3").index(z)
    sect = _cle(secteur_activite, "secteur_activite", f)
    fch = choisir(_TH143_FCH, sect, "secteur_activite", f)[i]
    fra = _TH143_FRA[sect][i]
    sch = positif(surface_chauffee or 0, "surface_chauffee", f, strict=False)
    sra = positif(surface_rafraichie or 0, "surface_rafraichie", f,
                  strict=False)
    if sch + sra <= 0:
        raise ValueError("%s : fournir surface_chauffee et/ou "
                         "surface_rafraichie > 0." % f)
    mch = _TH143_CH[z] * sch * fch
    mra = _TH143_RA[z] * sra * fra
    return _resultat(mch + mra, zone=z, Mch=mch, Mra=mra, version=v)


_TH145 = {"refrigeration": 3600, "climatisation_confort": 310}


def BAT_TH_145(puissance_nominale, application=None, *, version_fiche=None):
    """BAT-TH-145 — Régulation d'un groupe de production de froid pour
    une basse pression flottante, France métropolitaine (vA23-1).

    kWh cumac = montant(application) × P

    - montant (kWh cumac/kW) : refrigeration (ou conditionnement
      d'ambiance hors confort) 3 600 ; climatisation_confort 310 ;
    - P : puissance électrique nominale totale du groupe (kW), secours
      exclus.

    Source : PDF vA23-1, section 5.
    Non vérifié : hors datacenter (section 1), section 3.
    """
    f = "BAT-TH-145"
    v = _version(f, version_fiche, ("A23-1",))
    m = choisir(_TH145, _cle(application, "application", f), "application", f)
    p = positif(puissance_nominale, "puissance_nominale", f)
    return _resultat(m * p, montant_unitaire=m, version=v)


def BAT_TH_153(delta_t, puissance_nominale, *, version_fiche=None):
    """BAT-TH-153 — Confinement des allées froides et allées chaudes dans
    un Data Center (vA28-1).

    kWh cumac = 1 500 × ΔT × P

    - ΔT : gain moyen sur la température de consigne (eau glacée des
      CRAC ou batterie froide en détente directe), °C ;
    - P : puissance électrique nominale du groupe de froid, ou des
      batteries froides si le groupe n'alimente pas que le Data Center
      (kW).

    Source : PDF vA28-1, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-153"
    v = _version(f, version_fiche, ("A28-1",))
    dt = positif(delta_t, "delta_t", f)
    p = positif(puissance_nominale, "puissance_nominale", f)
    return _resultat(1500 * dt * p, version=v)


_TH154 = {
    "inegaux": {"hotellerie": {"H1": 13000, "H2": 12200, "H3": 10900},
                "etablissement_sportif": {"H1": 18100, "H2": 17100,
                                          "H3": 15300},
                "sante": {"H1": 6400, "H2": 6000, "H3": 5300},
                "camping": {"H1": 72200, "H2": 67900, "H3": 60900},
                "coiffure": {"H1": 33300, "H2": 27100, "H3": 17900}},
    "egaux": {"hotellerie": {"H1": 16500, "H2": 15500, "H3": 13800},
              "etablissement_sportif": {"H1": 22900, "H2": 21600,
                                        "H3": 19300},
              "sante": {"H1": 8100, "H2": 7600, "H3": 6800},
              "camping": {"H1": 91400, "H2": 86000, "H3": 77000},
              "coiffure": {"H1": 42100, "H2": 34300, "H3": 22700},
              "piscine_bassin_filtres": {"H1": 35, "H2": 32, "H3": 27},
              "piscine_bassin": {"H1": 11, "H2": 10, "H3": 8}},
}


def BAT_TH_154(nombre_unites, efficacite, debits=None, usage=None,
               zone=None, departement=None, *, version_fiche=None):
    """BAT-TH-154 — Récupération instantanée de chaleur sur eaux grises
    (vA28-1).

    kWh cumac = volume unitaire(débits, usage, zone) × N × ε

    - debits : 'inegaux' (cas 1 : préchauffage de la production d'ECS OU
      du mitigeur de douche) ou 'egaux' (cas 2 : les deux à la fois, et
      préchauffage des bassins de piscine) ;
    - usage et unité N : 'hotellerie' (chambres équipées),
      'etablissement_sportif' (douches raccordées ; aussi pour les douches
      de piscines, NB de la fiche), 'sante' (chambres), 'camping'
      (douches), 'coiffure' (salons équipés) ; en cas 2 seulement :
      'piscine_bassin_filtres' (renouvellement bassin + lavage des
      filtres) et 'piscine_bassin' (renouvellement seul), N en
      baigneurs/an ;
    - volumes (kWh cumac/unité) H1 / H2 / H3 — cas 1 : hotellerie
      13 000 / 12 200 / 10 900 ; etablissement_sportif 18 100 / 17 100 /
      15 300 ; sante 6 400 / 6 000 / 5 300 ; camping 72 200 / 67 900 /
      60 900 ; coiffure 33 300 / 27 100 / 17 900 ;
      cas 2 : hotellerie 16 500 / 15 500 / 13 800 ; etablissement_sportif
      22 900 / 21 600 / 19 300 ; sante 8 100 / 7 600 / 6 800 ; camping
      91 400 / 86 000 / 77 000 ; coiffure 42 100 / 34 300 / 22 700 ;
      piscine_bassin_filtres 35 / 32 / 27 ; piscine_bassin 11 / 10 / 8 ;
    - ε : efficacité du récupérateur en FRACTION (35 % -> 0,35, NB de la
      fiche) ; ε > 1 lève ValueError (probable saisie en %).

    Source : PDF vA28-1, section 5.
    Non vérifié : usage du bâtiment (section 1), mesure de ε (section 3).
    """
    f = "BAT-TH-154"
    v = _version(f, version_fiche, ("A28-1",))
    table = choisir(_TH154, _cle(debits, "debits", f), "debits", f)
    ligne = choisir(table, _cle(usage, "usage", f), "usage", f)
    z = zone_climatique(zone, departement)
    e = positif(efficacite, "efficacite", f)
    if e > 1:
        raise ValueError("%s : efficacite = %r > 1 ; l'exprimer en fraction "
                         "(35 %% -> 0,35)." % (f, efficacite))
    n = positif(nombre_unites, "nombre_unites", f)
    return _resultat(ligne[z] * n * e, zone=z, volume_unitaire=ligne[z],
                     version=v)


_TH156 = {"H1": (5100, 6400), "H2": (4200, 5900), "H3": (3000, 4700)}
_TH156_SECTEUR = {"hors_datacenter": 1.0, "datacenter": 4.5}


def BAT_TH_156(puissance_compresseurs, temperature_consigne, zone=None,
               departement=None, secteur=None, *, version_fiche=None):
    """BAT-TH-156 — Freecooling par eau de refroidissement en substitution
    d'un groupe froid pour la climatisation (vA31-1).

    kWh cumac = montant(zone, plage de consigne) × Pcompresseurs ×
    coefficient(secteur)

    - montant (kWh cumac/kW), consigne [15 ; 18[ °C / [18 ; 20] °C :
      H1 5 100 / 6 400 ; H2 4 200 / 5 900 ; H3 3 000 / 4 700 ;
    - temperature_consigne : température de départ du groupe de froid (°C),
      hors [15 ; 20] : ValueError ;
    - secteur : 'hors_datacenter' (climatisation hors Data Center) 1 ;
      'datacenter' 4,5 ;
    - Pcompresseurs : puissance électrique nominale du groupe raccordé au
      freecooling (kW), secours exclus.

    Source : PDF vA31-1, section 5.
    Non vérifié : une seule délivrance par groupe, section 3.
    """
    f = "BAT-TH-156"
    v = _version(f, version_fiche, ("A31-1",))
    z = zone_climatique(zone, departement)
    col = tranche(_requis(temperature_consigne, "temperature_consigne", f),
                  ((15, 18, 0, "[)"), (18, 20, 1, "[]")),
                  "temperature_consigne", f)
    m = _TH156[z][col]
    c = choisir(_TH156_SECTEUR, _cle(secteur, "secteur", f), "secteur", f)
    p = positif(puissance_compresseurs, "puissance_compresseurs", f)
    return _resultat(m * p * c, zone=z, montant_unitaire=m, coefficient=c,
                     version=v)


def BAT_TH_157(chaleur_utile, puissance_chaudiere, *, version_fiche=None):
    """BAT-TH-157 — Chaudière biomasse collective (vA50-2).

    kWh cumac = Q × 4,8 si P <= 500 kW ; Q × 3,4 si P > 500 kW

    - Q : chaleur nette utile produite par la chaudière (kWh/an), issue de
      l'étude de dimensionnement ;
    - P : puissance de la chaudière (kW).

    Source : PDF vA50-2, section 5.
    Non vérifié : conditions de la section 3 (rendement, émissions,
    étude de dimensionnement...).
    """
    f = "BAT-TH-157"
    v = _version(f, version_fiche, ("A50-2",))
    q = positif(chaleur_utile, "chaleur_utile", f)
    p = positif(puissance_chaudiere, "puissance_chaudiere", f)
    coef = 4.8 if p <= 500 else 3.4
    return _resultat(q * coef, coefficient=coef, version=v)


_TH158 = {"petite": {"H1": 860, "H2": 760, "H3": 620},
          "grande": {"H1": 870, "H2": 770, "H3": 630},
          "rooftop": {"H1": 660, "H2": 540, "H3": 360}}
#: vA40-1 (29/12/2021 - 30/01/2022), PDF vA40-1 section 5 relue sur
#: l'image : montants <= 12 kW et > 12 kW INVERSÉS par rapport à vA62-3.
_TH158_A40_1 = {"petite": _TH158["grande"], "grande": _TH158["petite"],
                "rooftop": _TH158["rooftop"]}
_V_TH_158 = ("A40-1", "A62-3")
# Facteur correctif commun à BAT-TH-158, 162, 163 et 164.
_SECTEURS_PAC = _secteurs(1.2, 0.8, 0.9, 0.7, 1.1, 0.7)


def BAT_TH_158(surface, zone=None, departement=None, secteur_activite=None,
               puissance_calorifique=None, rooftop=False, *,
               version_fiche=None):
    """BAT-TH-158 — Pompe à chaleur réversible de type air/air, France
    métropolitaine (vA62-3).

    kWh cumac = montant(cas, zone) × S × facteur(secteur)

    - PAC de puissance calorifique nominale <= 12 kW : H1 860 ; H2 760 ;
      H3 620 kWh cumac/m² ;
    - PAC > 12 kW : H1 870 ; H2 770 ; H3 630 ;
    - PAC en toiture (rooftop=True) : H1 660 ; H2 540 ; H3 360 (S =
      surface totale traitée ; puissance_calorifique non utilisée) ;
    - facteur : hotellerie_restauration 0,7 ; sante 1,1 ;
      enseignement 0,8 ; bureaux 1,2 ; commerces 0,9 ; autres 0,7 ;
    - S : surface totale chauffée par la PAC (m²).

    Source : PDF vA62-3, section 5.
    Non vérifié : SCOP/Etas minimaux et autres conditions (section 3).

    vA40-1 (engagements du 29/12/2021 au 30/01/2022, PDF vA40-1, section 5
    relue sur l'image) : les montants des deux premiers tableaux sont
    permutés — PAC <= 12 kW : H1 870 ; H2 770 ; H3 630 ; PAC > 12 kW :
    H1 860 ; H2 760 ; H3 620. Rooftop et facteurs identiques.
    """
    f = "BAT-TH-158"
    v = _version(f, version_fiche, _V_TH_158)
    if booleen(rooftop, "rooftop", f):
        cas = "rooftop"
    else:
        p = positif(_requis(puissance_calorifique, "puissance_calorifique",
                            f), "puissance_calorifique", f)
        cas = "petite" if p <= 12 else "grande"
    z = zone_climatique(zone, departement)
    fc = choisir(_SECTEURS_PAC, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    s = positif(surface, "surface", f)
    m = (_TH158_A40_1 if v == "A40-1" else _TH158)[cas][z]
    return _resultat(m * s * fc, zone=z, cas=cas, montant_unitaire=m,
                     facteur_correctif=fc, version=v)


_TH159 = {"datacenter": 26000, "cafes_hotels_restaurants": 10400,
          "sante": 26000, "enseignement_recherche": 4900,
          "sport_loisirs_culture": 19800, "bureaux": 7800,
          "commerces": 11300, "autres": 4900}
_TH159_ZONE = {"H1": 1.0, "H2": 1.3, "H3": 1.8}


def BAT_TH_159(puissance_thermique, zone=None, departement=None,
               secteur_activite=None, *, version_fiche=None):
    """BAT-TH-159 — Raccordement d'un bâtiment tertiaire à un réseau de
    froid (vA40-1).

    kWh cumac = montant(secteur) × facteur(zone) × P

    - montant (kWh cumac/kW) : datacenter 26 000 ;
      cafes_hotels_restaurants 10 400 ; sante 26 000 ;
      enseignement_recherche 4 900 ; sport_loisirs_culture 19 800 ;
      bureaux 7 800 ; commerces 11 300 ; autres 4 900 ;
    - facteur zone : H1 1 ; H2 1,3 ; H3 1,8 ;
    - P : puissance thermique souscrite dans le contrat de fourniture de
      froid (kW).

    Source : PDF vA40-1, section 5.
    Non vérifié : conditions de la section 3.
    """
    f = "BAT-TH-159"
    v = _version(f, version_fiche, ("A40-1",))
    m = choisir(_TH159, _cle(secteur_activite, "secteur_activite", f),
                "secteur_activite", f)
    z = zone_climatique(zone, departement)
    p = positif(puissance_thermique, "puissance_thermique", f)
    return _resultat(m * _TH159_ZONE[z] * p, zone=z, montant_unitaire=m,
                     version=v)


_TH161 = ((800, 1200, 167800, "[]"), (1200, None, 279600, "()"))


def BAT_TH_161(puissance_nominale, nombre_groupes=1, *, version_fiche=None):
    """BAT-TH-161 — Maintien en température des groupes électrogènes de
    secours par pompe à chaleur air/eau (vA62-1).

    kWh cumac = montant(P) × nombre de groupes (même tranche)

    - 800 kW <= P <= 1 200 kW : 167 800 kWh cumac par groupe ;
    - P > 1 200 kW : 279 600 kWh cumac par groupe ;
    - P : puissance nominale du groupe électrogène équipé (kW) ;
      P < 800 kW : hors tableau, ValueError. Des groupes de tranches
      différentes s'appellent séparément.

    Source : PDF vA62-1, section 5.
    Non vérifié : centre de données ou hôpital (section 1), section 3.
    """
    f = "BAT-TH-161"
    v = _version(f, version_fiche, ("A62-1",))
    p = positif(puissance_nominale, "puissance_nominale", f)
    m = tranche(p, _TH161, "puissance_nominale", f)
    n = positif(nombre_groupes, "nombre_groupes", f)
    if n != int(n):
        raise ValueError("%s : nombre_groupes = %r doit être entier."
                         % (f, nombre_groupes))
    return _resultat(m * n, montant_unitaire=m, version=v)


def _facteur_r_pac(f, coefficient_r, puissance_pac, puissance_chaufferie):
    """Facteur R des fiches PAC BAT-TH-162/163/164 : R = Ppac / Pchaufferie
    si Ppac < 40 % de Pchaufferie, sinon 1 ; ou R fourni directement."""
    par_puissance = puissance_chaufferie is not None
    if coefficient_r is not None and par_puissance:
        raise ValueError("%s : donner soit coefficient_r, soit "
                         "puissance_chaufferie, pas les deux." % f)
    if coefficient_r is not None:
        r = positif(coefficient_r, "coefficient_r", f)
        if r > 1:
            raise ValueError("%s : coefficient_r = %r > 1." % (f, r))
        return r
    if not par_puissance:
        raise ValueError("%s : fournir puissance_chaufferie (puissance utile "
                         "de la chaufferie après travaux, PAC incluses, "
                         "secours exclus) ou coefficient_r." % f)
    pc = positif(puissance_chaufferie, "puissance_chaufferie", f)
    if puissance_pac > pc:
        raise ValueError("%s : puissance de la PAC > puissance de la "
                         "chaufferie après travaux (qui l'inclut)." % f)
    return puissance_pac / pc if puissance_pac < 0.4 * pc else 1.0


def _pac(f, table_etas, table_cop, surface, puissance_thermique, etas, cop,
         zone, departement, secteur_activite, coefficient_r,
         puissance_chaufferie, usage=None):
    p = positif(_requis(puissance_thermique, "puissance_thermique", f),
                "puissance_thermique", f)
    if p <= 400:
        if etas is None:
            raise ValueError("%s : PAC <= 400 kW, fournir etas (%%)." % f)
        ligne = tranche(etas, table_etas, "etas (%)", f)
        classe = "etas"
    else:
        if cop is None:
            raise ValueError("%s : PAC > 400 kW, fournir cop (EN 14511-2)."
                             % f)
        ligne = tranche(cop, table_cop, "cop", f)
        classe = "cop"
    z = zone_climatique(zone, departement)
    m = ligne[z]
    if usage is not None:
        m = choisir(m, _cle(usage, "usage", f), "usage", f)
    fc = choisir(_SECTEURS_PAC, _cle(secteur_activite, "secteur_activite", f),
                 "secteur_activite", f)
    r = _facteur_r_pac(f, coefficient_r, p, puissance_chaufferie)
    s = positif(surface, "surface", f)
    return _resultat(m * s * fc * r, zone=z, critere=classe,
                     montant_unitaire=m, facteur_correctif=fc, R=r)


def _ch_ecs(ch, ecs):
    return {"chauffage": ch, "chauffage_ecs": ecs}


_TH162_ETAS = (
    (111, 126, {"H1": _ch_ecs(1400, 1600), "H2": _ch_ecs(1100, 1400),
                "H3": _ch_ecs(800, 1000)}, "[)"),
    (126, 175, {"H1": _ch_ecs(1500, 1800), "H2": _ch_ecs(1200, 1500),
                "H3": _ch_ecs(800, 1100)}, "[)"),
    (175, None, {"H1": _ch_ecs(1600, 1900), "H2": _ch_ecs(1300, 1600),
                 "H3": _ch_ecs(900, 1200)}, "[)"),
)
_TH162_COP = (
    (4, 5, {"H1": _ch_ecs(1500, 1800), "H2": _ch_ecs(1300, 1500),
            "H3": _ch_ecs(800, 1100)}, "[)"),
    (5, None, {"H1": _ch_ecs(1600, 1900), "H2": _ch_ecs(1300, 1600),
               "H3": _ch_ecs(900, 1200)}, "[)"),
)


#: BAT-TH-162, versions codées vA75-1 et vA81-2 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: vA81-2 ajoute la définition de la
#: « puissance thermique nominale » et la note sur la surface chauffée ;
#: tableaux Etas / COP et facteurs identiques (relus sur l'image).
_V_TH_162 = ("A75-1", "A81-2")


def BAT_TH_162(surface, puissance_thermique, usage=None, zone=None,
               departement=None, secteur_activite=None, etas=None, cop=None,
               puissance_chaufferie=None, coefficient_r=None, *,
               version_fiche=None):
    """BAT-TH-162 — Système géothermique (vA81-2).

    kWh cumac = montant(classe, zone, usage) × S × facteur(secteur) × R

    - PAC <= 400 kW, classe par Etas (%), chauffage / chauffage + ECS :
      111 <= Etas < 126 : H1 1 400 / 1 600 ; H2 1 100 / 1 400 ;
      H3 800 / 1 000 ;
      126 <= Etas < 175 : H1 1 500 / 1 800 ; H2 1 200 / 1 500 ;
      H3 800 / 1 100 ;
      Etas >= 175 : H1 1 600 / 1 900 ; H2 1 300 / 1 600 ; H3 900 / 1 200 ;
    - PAC > 400 kW, classe par COP (EN 14511-2) :
      4 <= COP < 5 : H1 1 500 / 1 800 ; H2 1 300 / 1 500 ; H3 800 / 1 100 ;
      COP >= 5 : H1 1 600 / 1 900 ; H2 1 300 / 1 600 ; H3 900 / 1 200 ;
    - usage : 'chauffage' ou 'chauffage_ecs' ;
    - facteur : hotellerie_restauration 0,7 ; sante 1,1 ;
      enseignement 0,8 ; bureaux 1,2 ; commerces 0,9 ; autres 0,7 ;
    - S : surface chauffée par le système géothermique (m²) ;
    - R : si Ppac < 40 % de la puissance utile de la chaufferie après
      travaux (PAC incluses, secours exclus), R = Ppac / Pchaufferie ;
      sinon R = 1. Donner `puissance_chaufferie` (R calculé avec
      puissance_thermique = somme des PAC installées) ou `coefficient_r`.
    Etas < 111 % ou COP < 4 : hors tableau, ValueError.

    PAC « différentes » (régimes ou classes différents) : la fiche impose
    le montant par m² le plus faible ; ce choix reste à l'appelant (appeler
    la fonction avec la PAC de plus faible montant).

    Source : PDF vA81-2, section 5.
    Non vérifié : qualifications RGE, étude de dimensionnement, EER/SEER
    (section 3), non-cumul avec BAT-TH-164.
    """
    f = "BAT-TH-162"
    v = _version(f, version_fiche, _V_TH_162)
    res = _pac(f, _TH162_ETAS, _TH162_COP, surface, puissance_thermique,
               etas, cop, zone, departement, secteur_activite, coefficient_r,
               puissance_chaufferie, usage=_requis(usage, "usage", f))
    res["version"] = v
    return res


_TH163_164_ETAS = (
    (111, 126, {"H1": 1100, "H2": 900, "H3": 600}, "[)"),
    (126, 175, {"H1": 1200, "H2": 1000, "H3": 700}, "[)"),
    (175, None, {"H1": 1300, "H2": 1000, "H3": 700}, "[)"),
)
_TH163_164_COP = (
    (3.4, 4.5, {"H1": 1100, "H2": 900, "H3": 600}, "[)"),
    (4.5, None, {"H1": 1200, "H2": 1000, "H3": 700}, "[)"),
)

_DOC_PAC = """
    kWh cumac = montant(classe, zone) × S × facteur(secteur) × R

    - PAC <= 400 kW, classe par Etas (%) : 111 <= Etas < 126 : H1 1 100 ;
      H2 900 ; H3 600 ; 126 <= Etas < 175 : H1 1 200 ; H2 1 000 ; H3 700 ;
      Etas >= 175 : H1 1 300 ; H2 1 000 ; H3 700 kWh cumac/m² ;
    - PAC > 400 kW, classe par COP (EN 14511-2) : 3,4 <= COP < 4,5 :
      H1 1 100 ; H2 900 ; H3 600 ; COP >= 4,5 : H1 1 200 ; H2 1 000 ;
      H3 700 ;
    - facteur : hotellerie_restauration 0,7 ; sante 1,1 ;
      enseignement 0,8 ; bureaux 1,2 ; commerces 0,9 ; autres 0,7 ;
    - S : surface totale chauffée par la (les) PAC installée(s) (m²) ;
    - R : si Ppac < 40 % de la puissance utile de la chaufferie après
      travaux (PAC incluses, secours exclus), R = Ppac / Pchaufferie ;
      sinon 1. Donner `puissance_chaufferie` ou `coefficient_r`.
    Etas < 111 % ou COP < 3,4 : hors tableau, ValueError. La fiche ne
    distingue pas chauffage seul et chauffage + ECS dans le montant.

    PAC « différentes » : montant par m² le plus faible (choix laissé à
    l'appelant).
"""


#: BAT-TH-163, versions codées vA75-1 et vA81-2 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: vA81-2 ajoute la définition de la
#: « puissance thermique nominale » et la note sur la surface chauffée ;
#: tableaux Etas / COP et facteurs identiques (relus sur l'image).
_V_TH_163 = ("A75-1", "A81-2")


def BAT_TH_163(surface, puissance_thermique, zone=None, departement=None,
               secteur_activite=None, etas=None, cop=None,
               puissance_chaufferie=None, coefficient_r=None, *,
               version_fiche=None):
    f = "BAT-TH-163"
    v = _version(f, version_fiche, _V_TH_163)
    res = _pac(f, _TH163_164_ETAS, _TH163_164_COP, surface,
               puissance_thermique, etas, cop, zone, departement,
               secteur_activite, coefficient_r, puissance_chaufferie)
    res["version"] = v
    return res


BAT_TH_163.__doc__ = ("BAT-TH-163 — Pompe à chaleur de type air/eau "
                      "(vA81-2).\n" + _DOC_PAC + """
    Source : PDF vA81-2, section 5 (tableaux relus sur le rendu image).
    Non vérifié : conditions de la section 3 (Etas / COP minimaux selon
    l'application, étude de dimensionnement...).
    """)


#: BAT-TH-164, versions codées vA75-1 et vA81-2 : section 5 reformulée,
#: coefficients identiques (vérifié sur l'image).
#: vA81-2 ajoute la définition de la
#: « puissance thermique nominale » et la note sur la surface chauffée ;
#: tableaux Etas / COP et facteurs identiques (relus sur l'image).
_V_TH_164 = ("A75-1", "A81-2")


def BAT_TH_164(surface, puissance_thermique, zone=None, departement=None,
               secteur_activite=None, etas=None, cop=None,
               puissance_chaufferie=None, coefficient_r=None, *,
               version_fiche=None):
    f = "BAT-TH-164"
    v = _version(f, version_fiche, _V_TH_164)
    res = _pac(f, _TH163_164_ETAS, _TH163_164_COP, surface,
               puissance_thermique, etas, cop, zone, departement,
               secteur_activite, coefficient_r, puissance_chaufferie)
    res["version"] = v
    return res


BAT_TH_164.__doc__ = ("BAT-TH-164 — Pompe à chaleur de type eau/eau ou eau "
                      "glycolée/eau (vA81-2).\n" + _DOC_PAC + """
    Source : PDF vA81-2, section 5 (tableaux identiques à ceux de
    BAT-TH-163, relus sur le rendu image).
    Non vérifié : conditions de la section 3, non-cumul avec BAT-TH-162.
    """)


# ---------------------------------------------------------------------------
# Registre
# ---------------------------------------------------------------------------

FICHES = {
    "BAT-EN-101": {"fonction": BAT_EN_101, "versions": _V_EN_101},
    "BAT-EN-102": {"fonction": BAT_EN_102, "versions": _V_EN_102},
    "BAT-EN-103": {"fonction": BAT_EN_103, "versions": _V_EN_103},
    "BAT-EN-104": {"fonction": BAT_EN_104, "versions": _V_EN_104},
    "BAT-EN-106": {"fonction": BAT_EN_106, "versions": _V_EN_106},
    "BAT-EN-107": {"fonction": BAT_EN_107, "versions": _V_EN_107},
    "BAT-EN-108": {"fonction": BAT_EN_108, "versions": ("A19-1",)},
    "BAT-EN-109": {"fonction": BAT_EN_109, "versions": ("A24-1",)},
    "BAT-EN-110": {"fonction": BAT_EN_110, "versions": ("A25-1",)},
    "BAT-EN-111": {"fonction": BAT_EN_111, "versions": ("A38-1",)},
    "BAT-EN-112": {"fonction": BAT_EN_112, "versions": ("A38-1",)},
    "BAT-EN-113": {"fonction": BAT_EN_113, "versions": ("A54-1",)},
    "BAT-EQ-117": {"fonction": BAT_EQ_117, "versions": ("A40-2",)},
    "BAT-EQ-123": {"fonction": BAT_EQ_123, "versions": ("A25-2",)},
    "BAT-EQ-124": {"fonction": BAT_EQ_124, "versions": ("A15-1",)},
    "BAT-EQ-125": {"fonction": BAT_EQ_125, "versions": ("A22-1",)},
    "BAT-EQ-129": {"fonction": BAT_EQ_129, "versions": ("A26-1",)},
    "BAT-EQ-130": {"fonction": BAT_EQ_130, "versions": ("A22-1",)},
    "BAT-EQ-131": {"fonction": BAT_EQ_131, "versions": ("A15-1",)},
    "BAT-EQ-134": {"fonction": BAT_EQ_134, "versions": ("A58-2",)},
    "BAT-EQ-135": {"fonction": BAT_EQ_135, "versions": ("A65-2",)},
    "BAT-SE-103": {"fonction": BAT_SE_103, "versions": ("A19-1",)},
    "BAT-SE-104": {"fonction": BAT_SE_104, "versions": ("A31-1",)},
    "BAT-SE-105": {"fonction": BAT_SE_105, "versions": ("A32-1",)},
    "BAT-TH-103": {"fonction": BAT_TH_103, "versions": ("A31-2",)},
    "BAT-TH-105": {"fonction": BAT_TH_105, "versions": ("A32-2",)},
    "BAT-TH-108": {"fonction": BAT_TH_108, "versions": ("A22-1",)},
    "BAT-TH-109": {"fonction": BAT_TH_109, "versions": _V_TH_109},
    "BAT-TH-110": {"fonction": BAT_TH_110, "versions": ("A15-1",)},
    "BAT-TH-111": {"fonction": BAT_TH_111, "versions": ("A17-1",)},
    "BAT-TH-112": {"fonction": BAT_TH_112, "versions": ("A22-2",)},
    "BAT-TH-115": {"fonction": BAT_TH_115, "versions": ("A15-2",)},
    "BAT-TH-116": {"fonction": BAT_TH_116, "versions": _V_TH_116},
    "BAT-TH-121": {"fonction": BAT_TH_121, "versions": ("A35-3",)},
    "BAT-TH-122": {"fonction": BAT_TH_122, "versions": ("A22-1",)},
    "BAT-TH-125": {"fonction": BAT_TH_125, "versions": ("A32-2",)},
    "BAT-TH-126": {"fonction": BAT_TH_126, "versions": ("A32-2",)},
    "BAT-TH-127": {"fonction": BAT_TH_127, "versions": ("A79-5",)},
    "BAT-TH-134": {"fonction": BAT_TH_134, "versions": ("A22-1",)},
    "BAT-TH-135": {"fonction": BAT_TH_135, "versions": ("A26-1",)},
    "BAT-TH-139": {"fonction": BAT_TH_139, "versions": ("A35-3",)},
    "BAT-TH-142": {"fonction": BAT_TH_142, "versions": _V_TH_142},
    "BAT-TH-143": {"fonction": BAT_TH_143, "versions": ("A16-1",)},
    "BAT-TH-145": {"fonction": BAT_TH_145, "versions": ("A23-1",)},
    "BAT-TH-153": {"fonction": BAT_TH_153, "versions": ("A28-1",)},
    "BAT-TH-154": {"fonction": BAT_TH_154, "versions": ("A28-1",)},
    "BAT-TH-156": {"fonction": BAT_TH_156, "versions": ("A31-1",)},
    "BAT-TH-157": {"fonction": BAT_TH_157, "versions": ("A50-2",)},
    "BAT-TH-158": {"fonction": BAT_TH_158, "versions": _V_TH_158},
    "BAT-TH-159": {"fonction": BAT_TH_159, "versions": ("A40-1",)},
    "BAT-TH-161": {"fonction": BAT_TH_161, "versions": ("A62-1",)},
    "BAT-TH-162": {"fonction": BAT_TH_162, "versions": _V_TH_162},
    "BAT-TH-163": {"fonction": BAT_TH_163, "versions": _V_TH_163},
    "BAT-TH-164": {"fonction": BAT_TH_164, "versions": _V_TH_164},
}

NON_CODEES = {
}
