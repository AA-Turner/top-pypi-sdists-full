"""Fiches CEE standardisées du secteur AGRICULTURE (AGRI-*).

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
* `version_fiche` (« A65-2 » ou « vA65-2 ») : `None` retient la version
  codée la plus récente, de même que `VERSION_ANCIENNE` (version en vigueur
  non codée : `CEE.py` émet alors `VersionFicheWarning`) ; toute autre
  version non codée lève `ValueError`.

Chaque fonction rend un dict dont `kWh_cumac` est la seule clé obligatoire.
"""

import unicodedata

from CEE._commun import (VERSION_ANCIENNE, choisir, positif, tranche,
                         zone_climatique)


def _version(fiche, version_fiche, versions):
    """Version codée retenue (dernière de `versions` si `version_fiche` est
    None), ou ValueError si la version demandée n'est pas codée."""
    if version_fiche is None or version_fiche == VERSION_ANCIENNE:
        return versions[-1]
    v = str(version_fiche).strip()
    if v[:1] in ("v", "V"):
        v = v[1:]
    v = v.upper()
    if v not in versions:
        raise ValueError("%s : version %r non codée. Versions codées : %s."
                         % (fiche, version_fiche, ", ".join(versions)))
    return v


def _cle(texte):
    """Normalise un libellé : minuscules, sans accents, espaces et tirets
    remplacés par des tirets bas."""
    if texte is None:
        return None
    t = unicodedata.normalize("NFKD", str(texte))
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.strip().lower().replace("-", "_").replace(" ", "_")
    return t


def _type_serre(type_serre, fiche):
    """'maraichere' ou 'horticole' (accents et pluriel tolérés)."""
    t = _cle(type_serre)
    if t is not None:
        if t.startswith("serres_"):
            t = t[len("serres_"):]
        elif t.startswith("serre_"):
            t = t[len("serre_"):]
        if t.endswith("s"):
            t = t[:-1]
    return choisir({"maraichere": "maraichere", "horticole": "horticole"},
                   t, "type_serre", fiche)


def _par_m2_de_serre(fiche, montants, type_serre, surface):
    ts = _type_serre(type_serre, fiche)
    unitaire = montants[ts]
    s = positif(surface, "surface", fiche)
    return {"kWh_cumac": unitaire * s, "type_serre": ts,
            "montant_unitaire_kWh_cumac_par_m2": unitaire, "surface_m2": s}


# ---------------------------------------------------------------------------
# AGRI-EQ : équipements
# ---------------------------------------------------------------------------

_V_EQ_101 = ("A14-1",)


def AGRI_EQ_101(type_serre, surface, version_fiche=None):
    """AGRI-EQ-101 — Module d'intégration de température installé sur un
    ordinateur climatique.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      Serres maraîchères : 83 ; serres horticoles : 70.
    S (m²) : surface de serre chauffée contrôlée par l'ordinateur climatique
    avec le module d'intégration de température.
    Non vérifié : éligibilité (section 3 : professionnel, preuve).
    """
    fiche = "AGRI-EQ-101"
    v = _version(fiche, version_fiche, _V_EQ_101)
    r = _par_m2_de_serre(fiche, {"maraichere": 83, "horticole": 70},
                         type_serre, surface)
    r["version_fiche"] = v
    return r


_V_EQ_102 = ("A65-2",)


def AGRI_EQ_102(type_serre, surface, version_fiche=None):
    """AGRI-EQ-102 — Double écran thermique.

    Version codée : vA65-2. Source : PDF vA65-2, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      Serres maraîchères : 290 ; serres horticoles : 240.
    S (m²) : surface de la serre équipée.
    Non vérifié : éligibilité (professionnel, pilotage automatique,
    engagement avant le 01/04/2030).
    """
    fiche = "AGRI-EQ-102"
    v = _version(fiche, version_fiche, _V_EQ_102)
    r = _par_m2_de_serre(fiche, {"maraichere": 290, "horticole": 240},
                         type_serre, surface)
    r["version_fiche"] = v
    return r


_V_EQ_104 = ("A62-2",)


def AGRI_EQ_104(type_serre, surface, version_fiche=None):
    """AGRI-EQ-104 — Écrans thermiques latéraux.

    Version codée : vA62-2. Source : PDF vA62-2, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      Serres maraîchères : 48 ; serres horticoles : 22.
    S (m²) : surface AU SOL de serre équipée.
    Non vérifié : éligibilité (professionnel, pilotage automatique,
    engagement avant le 01/01/2030).
    """
    fiche = "AGRI-EQ-104"
    v = _version(fiche, version_fiche, _V_EQ_104)
    r = _par_m2_de_serre(fiche, {"maraichere": 48, "horticole": 22},
                         type_serre, surface)
    r["version_fiche"] = v
    return r


_V_EQ_105 = ("A28-1",)


def AGRI_EQ_105(nombre_vehicules, version_fiche=None):
    """AGRI-EQ-105 — Stop & Start pour véhicules agricoles à moteur.

    Version codée : vA28-1. Source : PDF vA28-1, section 5.
    Formule : kWh cumac = 18 400 × N.
    N : nombre de véhicules concernés par l'opération (entier > 0).
    Non vérifié : éligibilité (véhicule neuf de catégorie T ou C,
    immatriculé en France, preuves).
    """
    fiche = "AGRI-EQ-105"
    v = _version(fiche, version_fiche, _V_EQ_105)
    n = positif(nombre_vehicules, "nombre_vehicules", fiche)
    if n != int(n):
        raise ValueError("%s : nombre_vehicules = %r doit être entier."
                         % (fiche, nombre_vehicules))
    return {"kWh_cumac": 18400 * n, "nombre_vehicules": int(n),
            "version_fiche": v}


_V_EQ_106 = ("A32-1",)
_EQ_106 = {"capteurs_thermiques": 10, "capteurs_thermiques_et_vitesse": 12}


def AGRI_EQ_106(type_regulation, volume_cereales, version_fiche=None):
    """AGRI-EQ-106 — Régulation de la ventilation des silos et des
    installations de stockage en vrac de céréales.

    Version codée : vA32-1. Source : PDF vA32-1, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m³) × V.
      'capteurs_thermiques' (par capteurs thermiques seulement) : 10 ;
      'capteurs_thermiques_et_vitesse' (capteurs thermiques couplés à une
      régulation de vitesse) : 12.
    V (m³) : volume de grains ayant transité — année civile précédant
    l'engagement (silo existant) ou 12 mois suivant la preuve de réalisation
    (silo neuf). La période retenue n'est pas contrôlée.
    Non vérifié : éligibilité (étude préalable, compteur, non-cumul avec
    AGRI-UT-102, ventilation existante depuis plus de 4 ans).
    """
    fiche = "AGRI-EQ-106"
    v = _version(fiche, version_fiche, _V_EQ_106)
    t = _cle(type_regulation)
    unitaire = choisir(_EQ_106, t, "type_regulation", fiche)
    vol = positif(volume_cereales, "volume_cereales", fiche)
    return {"kWh_cumac": unitaire * vol, "type_regulation": t,
            "montant_unitaire_kWh_cumac_par_m3": unitaire,
            "volume_cereales_m3": vol, "version_fiche": v}


_V_EQ_107 = ("A38-1",)


def AGRI_EQ_107(type_serre, surface, version_fiche=None):
    """AGRI-EQ-107 — Isolation des parois de serre.

    Version codée : vA38-1. Source : PDF vA38-1, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      Serres maraîchères : 170 ; serres horticoles : 92.
    S (m²) : surface de la serre équipée.
    Non vérifié : éligibilité (nature des parois, U <= 3 W/m².K, totalité
    des parois équipée).
    """
    fiche = "AGRI-EQ-107"
    v = _version(fiche, version_fiche, _V_EQ_107)
    r = _par_m2_de_serre(fiche, {"maraichere": 170, "horticole": 92},
                         type_serre, surface)
    r["version_fiche"] = v
    return r


_V_EQ_108 = ("A58-2",)


def AGRI_EQ_108(surface, version_fiche=None):
    """AGRI-EQ-108 — Stockage d'eau pour une serre bioclimatique.

    Version codée : vA58-2. Source : PDF vA58-2, section 5.
    Formule : kWh cumac = 390 × S (un seul montant, sans distinction de
    type de serre).
    S (m²) : surface de la serre équipée.
    Non vérifié : éligibilité (>= 60 L/m², types de contenants, disposition,
    isolation de la serre, engagement jusqu'au 31/12/2028).
    """
    fiche = "AGRI-EQ-108"
    v = _version(fiche, version_fiche, _V_EQ_108)
    s = positif(surface, "surface", fiche)
    return {"kWh_cumac": 390 * s, "surface_m2": s, "version_fiche": v}


_V_EQ_109 = ("A38-1", "A58-2")
#: Groupe de tableau de la section 5 selon la paroi mise en place.
_EQ_109_GROUPE = {
    "double_paroi_etfe": "etfe_ou_simple_verre",
    "double_paroi_verre_etfe": "etfe_ou_simple_verre",
    "simple_paroi_verre": "etfe_ou_simple_verre",
    "double_paroi_verre": "double_verre",
}
_EQ_109 = {
    "etfe_ou_simple_verre": {"maraichere": 1060, "horticole": 490},
    "double_verre": {"maraichere": 1930, "horticole": 900},
}
#: vA38-1 (PDF vA38-1, section 5, relue sur l'image) : pas de simple paroi
#: verre (la section 3 ne vise que les doubles parois).
_EQ_109_A38_1 = {
    "etfe_ou_simple_verre": {"maraichere": 990, "horticole": 490},
    "double_verre": {"maraichere": 1800, "horticole": 900},
}


def AGRI_EQ_109(type_paroi, type_serre, surface, version_fiche=None):
    """AGRI-EQ-109 — Couverture performante de serre.

    Versions codées : vA38-1 et vA58-2. Sources : PDF de chaque version,
    section 5 (deux tableaux, relus sur l'image).
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      vA58-2 :
      Double paroi ETFE, double paroi verre-ETFE ou simple paroi verre
      ('double_paroi_etfe', 'double_paroi_verre_etfe', 'simple_paroi_verre') :
        maraîchère 1 060 ; horticole 490.
      Double paroi en verre ('double_paroi_verre') :
        maraîchère 1 930 ; horticole 900.
      vA38-1 (31/07/2021 - 31/01/2024) : double paroi ETFE ou verre-ETFE :
        maraîchère 990 ; horticole 490 ; double paroi en verre : maraîchère
        1 800 ; horticole 900. La simple paroi verre n'existe pas dans cette
        version (sections 3 et 5) : ValueError.
    S (m²) : surface de la serre équipée.
    Non vérifié : éligibilité (caractéristiques de paroi de la section 3).
    """
    fiche = "AGRI-EQ-109"
    v = _version(fiche, version_fiche, _V_EQ_109)
    tp = _cle(type_paroi)
    groupes = dict(_EQ_109_GROUPE)
    table = _EQ_109
    if v == "A38-1":
        del groupes["simple_paroi_verre"]
        table = _EQ_109_A38_1
    groupe = choisir(groupes, tp, "type_paroi", fiche + " v" + v)
    r = _par_m2_de_serre(fiche, table[groupe], type_serre, surface)
    r.update({"type_paroi": tp, "version_fiche": v})
    return r


_V_EQ_111 = ("A62-1",)


def AGRI_EQ_111(type_serre, surface, version_fiche=None):
    """AGRI-EQ-111 — Simple écran thermique.

    Version codée : vA62-1. Source : PDF vA62-1, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      Serre maraîchère : 360 ; serre horticole : 240.
    S (m²) : surface de la serre équipée.
    Non vérifié : éligibilité (section 3).
    """
    fiche = "AGRI-EQ-111"
    v = _version(fiche, version_fiche, _V_EQ_111)
    r = _par_m2_de_serre(fiche, {"maraichere": 360, "horticole": 240},
                         type_serre, surface)
    r["version_fiche"] = v
    return r


_V_EQ_112 = ("A73-3",)


def AGRI_EQ_112(type_serre, surface, version_fiche=None):
    """AGRI-EQ-112 — Double paroi gonflable sur serres maraîchères ou
    horticoles.

    Version codée : vA73-3. Source : PDF vA73-3, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      Serres maraîchères : 410 ; serres horticoles : 290.
    S (m²) : surface de la serre équipée.
    Non vérifié : éligibilité (section 3).
    """
    fiche = "AGRI-EQ-112"
    v = _version(fiche, version_fiche, _V_EQ_112)
    r = _par_m2_de_serre(fiche, {"maraichere": 410, "horticole": 290},
                         type_serre, surface)
    r["version_fiche"] = v
    return r


# ---------------------------------------------------------------------------
# AGRI-SE : services
# ---------------------------------------------------------------------------

_V_SE_101 = ("A19-1", "A40-2")
#: Tranches du tableau, en chevaux entiers : « de 0 à 78 », « de 79 à 133 »,
#: « à compter de 134 ». La fiche ne dit rien entre 78 et 79 ni entre 133
#: et 134 : une puissance non entière dans ces intervalles est refusée.
_SE_101 = (
    (0, 78, 8000, "[]"),
    (79, 133, 16800, "[]"),
    (134, None, 22400, "[)"),
)


def AGRI_SE_101(puissance_moteur_ch=None, version_fiche=None):
    """AGRI-SE-101 — Contrôle et préconisations de réglage du moteur d'un
    tracteur.

    Version codée : vA40-2. Source : PDF vA40-2, section 5.
    Montant en kWh cumac PAR TRACTEUR CONTRÔLÉ selon la puissance du moteur
    en chevaux : de 0 à 78 : 8 000 ; de 79 à 133 : 16 800 ;
    à compter de 134 : 22 400.
    vA19-1 (22/12/2015 - 31/03/2022, PDF vA19-1, section 5, relue sur
    l'image) : forfait unique de 11 400 kWh cumac par tracteur contrôlé,
    sans tranche de puissance (`puissance_moteur_ch` alors facultative et
    ignorée).
    La fiche ne multiplie par aucun nombre de tracteurs : un appel = un
    tracteur. Une puissance comprise strictement entre 78 et 79 ou entre 133
    et 134 ch n'est couverte par aucune ligne et lève ValueError.
    Non vérifié : éligibilité (banc d'essai mobile, contrôle précédent de
    plus de deux ans, rapport de contrôle).
    """
    fiche = "AGRI-SE-101"
    v = _version(fiche, version_fiche, _V_SE_101)
    if v == "A19-1":
        return {"kWh_cumac": 11400.0, "version_fiche": v}
    if puissance_moteur_ch is None:
        raise ValueError("%s v%s : puissance_moteur_ch (ch) requise."
                         % (fiche, v))
    p = positif(puissance_moteur_ch, "puissance_moteur_ch", fiche,
                strict=False)
    montant = tranche(p, _SE_101, "puissance_moteur_ch", fiche)
    return {"kWh_cumac": float(montant), "puissance_moteur_ch": p,
            "version_fiche": v}


# ---------------------------------------------------------------------------
# AGRI-TH : thermique
# ---------------------------------------------------------------------------

_V_TH_101 = ("A62-2",)


def AGRI_TH_101(surface, version_fiche=None):
    """AGRI-TH-101 — Dispositif de stockage d'eau chaude de type « Open
    Buffer » pour serres maraîchères.

    Version codée : vA62-2. Source : PDF vA62-2, section 5.
    Formule : kWh cumac = 96 × S.
    S (m²) : surface de serres chauffée par le dispositif.
    Non vérifié : éligibilité (serres maraîchères seulement, pas de
    réutilisation d'un ballon existant, engagement avant le 01/01/2030).
    """
    fiche = "AGRI-TH-101"
    v = _version(fiche, version_fiche, _V_TH_101)
    s = positif(surface, "surface", fiche)
    return {"kWh_cumac": 96 * s, "surface_m2": s, "version_fiche": v}


_V_TH_102 = ("A14-1",)


def AGRI_TH_102(surface, version_fiche=None):
    """AGRI-TH-102 — Dispositif de stockage d'eau chaude pour serres
    horticoles.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.
    Formule : kWh cumac = 130 × S.
    S (m²) : surface de serre chauffée par le dispositif.
    Non vérifié : éligibilité (serres horticoles seulement).
    """
    fiche = "AGRI-TH-102"
    v = _version(fiche, version_fiche, _V_TH_102)
    s = positif(surface, "surface", fiche)
    return {"kWh_cumac": 130 * s, "surface_m2": s, "version_fiche": v}


_V_TH_103 = ("A15-1",)


def AGRI_TH_103(production_laitiere, version_fiche=None):
    """AGRI-TH-103 — Pré-refroidisseur de lait.

    Version codée : vA15-1. Source : PDF vA15-1, section 5.
    Formule : kWh cumac = 0,113 × P.
    P (litres/an) : production laitière annuelle de l'exploitation.
    Non vérifié : éligibilité (exploitation laitière existante, position
    entre l'installation de traite et le tank).
    """
    fiche = "AGRI-TH-103"
    v = _version(fiche, version_fiche, _V_TH_103)
    p = positif(production_laitiere, "production_laitiere", fiche)
    return {"kWh_cumac": 0.113 * p, "production_laitiere_L_an": p,
            "version_fiche": v}


_V_TH_104 = ("A27-2", "A35-3")
#: vA27-2 (PDF vA27-2, section 5, tableau relu sur l'image) : montant en
#: kWh cumac par kW thermique récupéré, selon la filière.
_TH_104_A27_2 = {"aviculture": 86800, "maraichage": 71100,
                 "myciculture": 71100, "hydroponie": 71100,
                 "viticulture": 20600}


def AGRI_TH_104(duree_besoins_ponderee=None,
                duree_fonctionnement_compresseurs=None,
                puissance_systeme_recuperation=None, puissance_a_couvrir=None,
                puissance_compresseurs=None, puissance_deja_recuperee=None,
                version_fiche=None, filiere=None):
    """AGRI-TH-104 — Récupération de chaleur sur un groupe de production de
    froid hors tank à lait.

    Version codée : vA35-3. Source : PDF vA35-3, section 5 (tableau relu sur
    l'image : facteur multiplicatif 9,9).
    Formule : M = D × 9,9 × Précupérée, Précupérée limitée à
      (2 × Pcompresseurs) − Pdéjà récupérée (Nota 2).
    D (h/an) = min(moyenne pondérée des durées annuelles des besoins de
      chaleur (d1·P1+…+dn·Pn)/(P1+…+Pn) ; durée moyenne de fonctionnement
      annuel des compresseurs).
    Précupérée (kW th) = min(puissance thermique du système de récupération ;
      somme des puissances thermiques à couvrir).
    Pcompresseurs (kW él.) : somme des puissances électriques nominales des
      compresseurs raccordés (règles du Nota 1 pour le bi-étagé : à appliquer
      par l'appelant).
    Pdéjà récupérée (kW th) : puissance déjà récupérée sur le groupe ; 0 s'il
      n'y en a aucune, mais elle doit être fournie explicitement.
    Si la limite (2 × Pcompresseurs) − Pdéjà récupérée est <= 0, la fiche
    n'écrit pas le résultat : ValueError plutôt qu'un montant nul ou négatif.

    vA27-2 (22/12/2017 - 30/09/2020, PDF vA27-2, section 5, relue sur
    l'image) : barème différent, sans durées :
      M = montant par kW (filière) × Précupérée, Précupérée limitée à
      (2,4 × Pcompresseurs) − Pdéjà récupérée.
      `filiere` (requis dans cette version seulement) : 'aviculture'
      86 800 ; 'maraichage', 'myciculture' ou 'hydroponie' 71 100 ;
      'viticulture' 20 600.
      Précupérée = `puissance_systeme_recuperation` (puissance thermique du
      système installé) ; `puissance_a_couvrir` et les durées ne servent pas.
    Un paramètre requis par la version retenue et absent lève ValueError.
    Non vérifié : éligibilité (étude de dimensionnement, température
    d'évaporation <= 18 °C, exclusions).
    """
    fiche = "AGRI-TH-104"
    v = _version(fiche, version_fiche, _V_TH_104)
    requis = (("puissance_systeme_recuperation",
               puissance_systeme_recuperation),
              ("puissance_compresseurs", puissance_compresseurs),
              ("puissance_deja_recuperee", puissance_deja_recuperee))
    if v == "A27-2":
        requis += (("filiere", filiere),)
    else:
        requis += (("duree_besoins_ponderee", duree_besoins_ponderee),
                   ("duree_fonctionnement_compresseurs",
                    duree_fonctionnement_compresseurs),
                   ("puissance_a_couvrir", puissance_a_couvrir))
    manquants = [nom for nom, val in requis if val is None]
    if manquants:
        raise ValueError("%s v%s : paramètre(s) requis manquant(s) : %s."
                         % (fiche, v, ", ".join(manquants)))
    if v == "A27-2":
        return _agri_th_104_a27_2(fiche, filiere,
                                  puissance_systeme_recuperation,
                                  puissance_compresseurs,
                                  puissance_deja_recuperee)
    d_besoins = positif(duree_besoins_ponderee, "duree_besoins_ponderee",
                        fiche)
    d_comp = positif(duree_fonctionnement_compresseurs,
                     "duree_fonctionnement_compresseurs", fiche)
    p_sys = positif(puissance_systeme_recuperation,
                    "puissance_systeme_recuperation", fiche)
    p_couv = positif(puissance_a_couvrir, "puissance_a_couvrir", fiche)
    p_comp = positif(puissance_compresseurs, "puissance_compresseurs", fiche)
    p_deja = positif(puissance_deja_recuperee, "puissance_deja_recuperee",
                     fiche, strict=False)
    d = min(d_besoins, d_comp)
    p_recup = min(p_sys, p_couv)
    limite = 2 * p_comp - p_deja
    if limite <= 0:
        raise ValueError("%s : limite (2 x Pcompresseurs) - Pdéjà récupérée "
                         "= %r kW <= 0 ; la fiche n'écrit pas de montant "
                         "dans ce cas." % (fiche, limite))
    p_retenue = min(p_recup, limite)
    return {"kWh_cumac": d * 9.9 * p_retenue,
            "duree_annuelle_h": d,
            "puissance_recuperee_kW": p_recup,
            "limite_kW": limite,
            "puissance_retenue_kW": p_retenue,
            "plafonnee": p_recup > limite,
            "version_fiche": v}


def _agri_th_104_a27_2(fiche, filiere, p_systeme, p_compresseurs, p_deja):
    """AGRI-TH-104 vA27-2 : montant par kW (filière) × Précupérée plafonnée
    à (2,4 × Pcompresseurs) − Pdéjà récupérée."""
    f = _cle(filiere)
    unitaire = choisir(_TH_104_A27_2, f, "filiere", fiche + " vA27-2")
    p_recup = positif(p_systeme, "puissance_systeme_recuperation", fiche)
    p_comp = positif(p_compresseurs, "puissance_compresseurs", fiche)
    p_deja = positif(p_deja, "puissance_deja_recuperee", fiche, strict=False)
    limite = 2.4 * p_comp - p_deja
    if limite <= 0:
        raise ValueError("%s vA27-2 : limite (2,4 x Pcompresseurs) - Pdéjà "
                         "récupérée = %r kW <= 0 ; la fiche n'écrit pas de "
                         "montant dans ce cas." % (fiche, limite))
    p_retenue = min(p_recup, limite)
    return {"kWh_cumac": unitaire * p_retenue, "filiere": f,
            "montant_kWh_cumac_par_kW": unitaire,
            "puissance_recuperee_kW": p_recup, "limite_kW": limite,
            "puissance_retenue_kW": p_retenue,
            "plafonnee": p_recup > limite, "version_fiche": "A27-2"}


_V_TH_105 = ("A16-1",)


def AGRI_TH_105(production_laitiere, version_fiche=None):
    """AGRI-TH-105 — Récupérateur de chaleur sur le groupe frigorifique du
    tank à lait.

    Version codée : vA16-1. Source : PDF vA16-1, section 5.
    Formule : kWh cumac = 0,138 × P.
    P (litres/an) : production laitière annuelle de l'année civile précédant
    la date d'engagement (non contrôlé).
    Non vérifié : éligibilité (section 3).
    """
    fiche = "AGRI-TH-105"
    v = _version(fiche, version_fiche, _V_TH_105)
    p = positif(production_laitiere, "production_laitiere", fiche)
    return {"kWh_cumac": 0.138 * p, "production_laitiere_L_an": p,
            "version_fiche": v}


_V_TH_108 = ("A35-2", "A90-4")
_TH_108_PETITE = (  # PAC <= 400 kW, efficacité saisonnière ηs en %
    (111, 126, {"maraichere": 800, "horticole": 380}, "[)"),
    (126, None, {"maraichere": 970, "horticole": 460}, "[)"),
)
_TH_108_GRANDE = (  # PAC > 400 kW, COP EN 14511-2 à 35 °C
    (3.4, 4, {"maraichere": 780, "horticole": 370}, "[)"),
    (4, None, {"maraichere": 1040, "horticole": 490}, "[)"),
)
_TH_108_SMIN = {"maraichere": 15, "horticole": 31}
_TH_108_TYPES_PAC = ("basse", "moyenne", "haute")
#: Version 90.4 (JO du 28/10/2026, texte 12, annexe A, section 6).
_TH_108_PETITE_90 = (
    (111, 140, {"maraichere": 2600, "horticole": 1200}, "[)"),
    (140, None, {"maraichere": 2900, "horticole": 1400}, "[)"),
)
_TH_108_GRANDE_90 = (
    (3.4, 4, {"maraichere": 2700, "horticole": 1300}, "[)"),
    (4, None, {"maraichere": 2800, "horticole": 1300}, "[)"),
)
_TH_108_SMIN_90 = {"maraichere": 20, "horticole": 18}


def _th_108_unitaire(fiche, p, ts, efficacite_saisonniere, type_pac, cop,
                     petite, grande):
    """Montant unitaire (kWh cumac/m²) d'une PAC de puissance `p`, et les
    performances retenues."""
    if p <= 400:
        if efficacite_saisonniere is None or type_pac is None:
            raise ValueError("%s : PAC <= 400 kW, fournir "
                             "efficacite_saisonniere (%%) et type_pac "
                             "('basse', 'moyenne' ou 'haute')." % fiche)
        tp = choisir({t: t for t in _TH_108_TYPES_PAC}, _cle(type_pac),
                     "type_pac", fiche)
        eta = float(efficacite_saisonniere)
        seuil = 126 if tp == "basse" else 111
        if eta < seuil:
            raise ValueError("%s : ηs = %r %% inférieure au minimum de %d %% "
                             "exigé par la fiche pour une PAC %s "
                             "température." % (fiche, eta, seuil, tp))
        ligne = tranche(eta, petite, "efficacite_saisonniere", fiche)
        return ligne[ts], {"type_pac": tp, "efficacite_saisonniere_pct": eta}
    if cop is None:
        raise ValueError("%s : PAC > 400 kW, fournir le cop." % fiche)
    c = float(cop)
    return tranche(c, grande, "cop", fiche)[ts], {"cop": c}


def _th_108_par_pac(valeur, n, nom, fiche):
    """Une valeur par PAC ; une valeur seule vaut pour toutes."""
    if not isinstance(valeur, (list, tuple)):
        return [valeur] * n
    if len(valeur) != n:
        raise ValueError("%s : %s a %d valeur(s) pour %d PAC."
                         % (fiche, nom, len(valeur), n))
    return list(valeur)


def AGRI_TH_108(type_serre, surface, puissance_thermique_nominale,
                efficacite_saisonniere=None, type_pac=None, cop=None,
                version_fiche=None):
    """AGRI-TH-108 — Pompe à chaleur pour serres.

    Versions codées : vA90-4 (air/eau seulement, engagements du 29/10/2026 au
    30/09/2031) et vA35-2 (air/eau ou eau/eau, du 01/10/2020 au 28/10/2026).
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × Smin.

    vA90-4. Source : arrêté du 26/10/2026, JO du 28/10/2026, texte 12, annexe
    A, sections 3, 4 et 6 (tableaux relus sur l'image).
      PAC <= 400 kW : 111 <= ηs < 140 : maraîchère 2 600, horticole 1 200 ;
                      140 <= ηs       : maraîchère 2 900, horticole 1 400.
      PAC > 400 kW :  3,4 <= COP < 4  : maraîchère 2 700, horticole 1 300 ;
                      4 <= COP        : maraîchère 2 800, horticole 1 300.
      Smin = min(S ; 20 × P) en serre maraîchère, min(S ; 18 × P) en serre
      horticole.
      Plusieurs PAC en parallèle : donner la LISTE des puissances (et, si
      elles diffèrent, celle des ηs, types ou COP). P est leur somme, le
      tableau se lit par PAC et le montant unitaire le plus faible est retenu.
      PAC en série : ne donner que la dernière, qui alimente le réseau.
      Chaque PAC fait au moins 300 kW, sinon ValueError.

    vA35-2. Source : PDF vA35-2, section 5 (tableaux relus sur l'image).
    Une seule PAC.
      PAC <= 400 kW, selon ηs (en %, règlement UE 813/2013) :
        111 <= ηs < 126 : maraîchère 800, horticole 380 ;
        126 <= ηs       : maraîchère 970, horticole 460.
      PAC > 400 kW, selon le COP (EN 14511-2, sortie 35 °C) :
        3,4 <= COP < 4  : maraîchère 780, horticole 370 ;
        4 <= COP        : maraîchère 1 040, horticole 490.
      Smin = min(S ; 15 × P) en serre maraîchère, min(S ; 31 × P) en serre
      horticole ; S (m²) surface chauffée par la PAC, P (kW) puissance
      thermique nominale.
    PAC <= 400 kW : `efficacite_saisonniere` (%) et `type_pac` ('basse',
    'moyenne', 'haute' température) sont exigés, car la section 3.1 impose
    ηs >= 126 % aux PAC basse température (et non 111 %) : une PAC basse
    température à 111 <= ηs < 126 lève ValueError au lieu de prendre la
    ligne 111-126. PAC > 400 kW : `cop` est exigé. Ces deux règles valent
    aussi pour la vA90-4 (sections 4.1 et 4.2).
    Non vérifié : autres conditions (PAC en relève d'une chaudière haute
    performance exclue, électrification totale, ballon de 150 m³/ha, puissance
    souscrite, preuves).
    """
    fiche = "AGRI-TH-108"
    # Avant le 01/10/2020 (version non codée) : barème vA35-2, le plus proche.
    v = (_V_TH_108[0] if version_fiche == VERSION_ANCIENNE
         else _version(fiche, version_fiche, _V_TH_108))
    ts = _type_serre(type_serre, fiche)
    s = positif(surface, "surface", fiche)
    liste = isinstance(puissance_thermique_nominale, (list, tuple))
    puissances = [positif(x, "puissance_thermique_nominale", fiche)
                  for x in (puissance_thermique_nominale if liste
                            else [puissance_thermique_nominale])]
    if not puissances:
        raise ValueError("%s : aucune puissance de PAC fournie." % fiche)
    if v == "A35-2":
        if liste:
            raise ValueError("%s vA35-2 : une seule PAC, donner un nombre et "
                             "non une liste de puissances." % fiche)
        petite, grande, ratio = _TH_108_PETITE, _TH_108_GRANDE, _TH_108_SMIN
    else:
        petite, grande, ratio = (_TH_108_PETITE_90, _TH_108_GRANDE_90,
                                 _TH_108_SMIN_90)
        if min(puissances) < 300:
            raise ValueError("%s : PAC de %g kW ; chaque PAC doit faire au "
                             "moins 300 kW (section 3)."
                             % (fiche, min(puissances)))
    n, p = len(puissances), sum(puissances)
    lignes = [_th_108_unitaire(fiche, *x, petite=petite, grande=grande)
              for x in zip(
                  puissances, [ts] * n,
                  _th_108_par_pac(efficacite_saisonniere, n,
                                  "efficacite_saisonniere", fiche),
                  _th_108_par_pac(type_pac, n, "type_pac", fiche),
                  _th_108_par_pac(cop, n, "cop", fiche))]
    unitaire, perf = min(lignes, key=lambda x: x[0])
    smin = min(s, ratio[ts] * p)
    r = {"type_serre": ts, "surface_m2": s, "puissance_kW": p,
         "version_fiche": v}
    r.update(perf)
    if n > 1:
        r["nb_pac"] = n
    r.update({"kWh_cumac": unitaire * smin, "smin_m2": smin,
              "montant_unitaire_kWh_cumac_par_m2": unitaire})
    return r


_V_TH_109 = ("A54-2",)


def AGRI_TH_109(type_serre, surface, version_fiche=None):
    """AGRI-TH-109 — Récupérateur de chaleur à condensation sur une
    chaudière existante de serre.

    Version codée : vA54-2. Source : PDF vA54-2, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × S.
      Serre horticole : 86 ; serre maraîchère : 9.
    S (m²) : surface de serre chauffée par la chaudière équipée.
    Non vérifié : éligibilité (non-cumul avec AGRI-TH-110, engagement
    jusqu'au 30/06/2028).
    """
    fiche = "AGRI-TH-109"
    v = _version(fiche, version_fiche, _V_TH_109)
    r = _par_m2_de_serre(fiche, {"maraichere": 9, "horticole": 86},
                         type_serre, surface)
    r["version_fiche"] = v
    return r


_V_TH_110 = ("A35-2", "A54-3")


def AGRI_TH_110(type_serre, surface, puissance_thermique_nominale,
                version_fiche=None):
    """AGRI-TH-110 — Chaudière à haute performance énergétique pour serres.

    Version codée : vA54-3. Source : PDF vA54-3, section 5.
    Formule : kWh cumac = montant unitaire (kWh cumac/m²) × Smin.
      Serre horticole : 150 ; serre maraîchère : 19.
      Smin = min(S ; 31 × P) en serre horticole, min(S ; 5,9 × P) en serre
      maraîchère ; S (m²) surface chauffée par la chaudière, P (kW)
      puissance thermique nominale.
    La dénomination limite la fiche aux chaudières de puissance > 400 kW :
    P <= 400 kW lève ValueError.
    vA35-2 (24/07/2020 - 31/12/2023, PDF vA35-2, section 5, relue sur
    l'image) : serres HORTICOLES seulement (section 1) ; 240 kWh cumac/m² ×
    Smin, Smin = min(S ; 31 × P). Une serre maraîchère lève ValueError.
    Non vérifié : autres conditions (performance de la chaudière, non-cumul
    avec AGRI-TH-109, engagement jusqu'au 30/06/2028).
    """
    fiche = "AGRI-TH-110"
    v = _version(fiche, version_fiche, _V_TH_110)
    ts = _type_serre(type_serre, fiche)
    s = positif(surface, "surface", fiche)
    p = positif(puissance_thermique_nominale, "puissance_thermique_nominale",
                fiche)
    if p <= 400:
        raise ValueError("%s : puissance thermique nominale %r kW ; la fiche "
                         "ne vise que les chaudières de plus de 400 kW."
                         % (fiche, p))
    if v == "A35-2" and ts != "horticole":
        raise ValueError("%s vA35-2 : la fiche ne vise que les serres "
                         "horticoles (section 1) ; type_serre = %r."
                         % (fiche, type_serre))
    unitaire = {"maraichere": 19,
                "horticole": 240 if v == "A35-2" else 150}[ts]
    smin = min(s, {"maraichere": 5.9, "horticole": 31}[ts] * p)
    return {"kWh_cumac": unitaire * smin, "type_serre": ts, "surface_m2": s,
            "puissance_kW": p, "smin_m2": smin,
            "montant_unitaire_kWh_cumac_par_m2": unitaire,
            "version_fiche": v}


_V_TH_118 = ("A14-1",)


def AGRI_TH_118(surface, version_fiche=None):
    """AGRI-TH-118 — Double tube de chauffage pour serres.

    Version codée : vA14-1 (seule version au catalogue). Source : PDF
    AGRI-TH-118 (annexe « v. A14.1 »), copie Wayback du 30/06/2024 de
    ecologie.gouv.fr/sites/default/files/documents/AGRI-TH-118.pdf,
    section 5 relue sur l'image.
    Formule : 370 kWh cumac/m² de serre équipée × S (m²).
    Secteur : serres maraîchères, neuves ou existantes (section 1) ; la
    fiche n'a qu'un montant, aucun paramètre de type de serre.
    Non vérifié : éligibilité (tubes métalliques, au moins deux tubes par
    rangée, installation basse température < 60 °C).
    """
    fiche = "AGRI-TH-118"
    v = _version(fiche, version_fiche, _V_TH_118)
    s = positif(surface, "surface", fiche)
    return {"kWh_cumac": 370 * s, "surface_m2": s, "version_fiche": v}


_V_TH_113 = ("A14-1",)


def AGRI_TH_113(surface, version_fiche=None):
    """AGRI-TH-113 — Échangeur-récupérateur de chaleur air/air dans un
    bâtiment d'élevage de volailles.

    Version codée : vA14-1. Source : PDF vA14-1, section 5.
    Formule : kWh cumac = 250 × S.
    S (m²) : surface de bâtiment équipé.
    Non vérifié : éligibilité (bâtiment chauffé, section 3).
    """
    fiche = "AGRI-TH-113"
    v = _version(fiche, version_fiche, _V_TH_113)
    s = positif(surface, "surface", fiche)
    return {"kWh_cumac": 250 * s, "surface_m2": s, "version_fiche": v}


# ---------------------------------------------------------------------------
# AGRI-UT : utilités
# ---------------------------------------------------------------------------

_V_UT_101 = ("A24-2",)
_UT_101 = {
    "pompage_irrigation": 2100,
    "ventilation_batiments_elevage": 18300,
    "ventilation_serre": 14900,
    "pompe_vide_traite": 2100,
    "chaufferie_serre": 6400,
    "autres": 4500,
}


def AGRI_UT_101(application, puissance_nominale, version_fiche=None):
    """AGRI-UT-101 — Moto-variateur synchrone à aimants permanents ou à
    réluctance.

    Version codée : vA24-2. Source : PDF vA24-2, section 5 (valeurs AGRI,
    distinctes d'IND-UT-114).
    Formule : kWh cumac = montant (kWh cumac/kW) × P.
      'pompage_irrigation' 2 100 ; 'ventilation_batiments_elevage' 18 300 ;
      'ventilation_serre' 14 900 ; 'pompe_vide_traite' 2 100 ;
      'chaufferie_serre' (pompe, ventilateur brûleur) 6 400 ; 'autres' 4 500.
    P (kW) : puissance nominale plaque ; pour plusieurs moto-variateurs
    identiques, somme par type d'application (un appel par application).
    La dénomination limite la fiche à P <= 1 MW par moto-variateur : P total
    > 1 000 kW lève ValueError (pour plusieurs appareils, appeler par
    appareil ou vérifier soi-même).
    Non vérifié : exclusions (moteurs EC, pas à pas, à réluctance variable).
    """
    fiche = "AGRI-UT-101"
    v = _version(fiche, version_fiche, _V_UT_101)
    a = _cle(application)
    unitaire = choisir(_UT_101, a, "application", fiche)
    p = positif(puissance_nominale, "puissance_nominale", fiche)
    if p > 1000:
        raise ValueError("%s : puissance_nominale = %r kW > 1 MW, hors du "
                         "champ de la fiche." % (fiche, p))
    return {"kWh_cumac": unitaire * p, "application": a,
            "montant_unitaire_kWh_cumac_par_kW": unitaire,
            "puissance_nominale_kW": p, "version_fiche": v}


_V_UT_102 = ("A22-2",)
_UT_102 = {
    "pompe_irrigation": 1600,
    "ventilateur_batiments_elevage": 19600,
    "ventilation_serre": 11500,
    "pompe_vide_traite": 2800,
    "chauffage_serre": 7700,
    "autres": 2300,
}


def AGRI_UT_102(application, puissance_nominale, version_fiche=None):
    """AGRI-UT-102 — Variation électronique de vitesse sur un moteur
    asynchrone.

    Version codée : vA22-2. Source : PDF vA22-2, section 5 (valeurs AGRI,
    distinctes d'IND-UT-102).
    Formule : kWh cumac = montant (kWh cumac/kW) × P.
      'pompe_irrigation' 1 600 ; 'ventilateur_batiments_elevage' 19 600 ;
      'ventilation_serre' 11 500 ; 'pompe_vide_traite' 2 800 ;
      'chauffage_serre' (pompe, ventilateur d'un brûleur) 7 700 ;
      'autres' 2 300.
    P (kW) : puissance nominale plaque du moteur ; pour plusieurs moteurs
    identiques, somme par type d'application.
    La dénomination limite la fiche aux moteurs <= 3 MW : P > 3 000 kW lève
    ValueError.
    Non vérifié : exclusion des moteurs IE2 selon leur date d'achat.
    """
    fiche = "AGRI-UT-102"
    v = _version(fiche, version_fiche, _V_UT_102)
    a = _cle(application)
    unitaire = choisir(_UT_102, a, "application", fiche)
    p = positif(puissance_nominale, "puissance_nominale", fiche)
    if p > 3000:
        raise ValueError("%s : puissance_nominale = %r kW > 3 MW, hors du "
                         "champ de la fiche." % (fiche, p))
    return {"kWh_cumac": unitaire * p, "application": a,
            "montant_unitaire_kWh_cumac_par_kW": unitaire,
            "puissance_nominale_kW": p, "version_fiche": v}


_V_UT_103 = ("A19-1",)


def AGRI_UT_103(puissance_electrique_nominale, version_fiche=None):
    """AGRI-UT-103 — Régulation d'un groupe de froid en basse pression
    flottante.

    Version codée : vA19-1. Source : PDF vA19-1, section 5 (valeur AGRI,
    distincte d'IND-UT-115).
    Formule : kWh cumac = 830 × P.
    P (kW) : puissance électrique nominale plaque du groupe de froid.
    Non vérifié : éligibilité (section 3).
    """
    fiche = "AGRI-UT-103"
    v = _version(fiche, version_fiche, _V_UT_103)
    p = positif(puissance_electrique_nominale,
                "puissance_electrique_nominale", fiche)
    return {"kWh_cumac": 830 * p, "puissance_electrique_nominale_kW": p,
            "version_fiche": v}


_V_UT_104 = ("A23-1",)
_UT_104 = {
    "H1": {"atmosphere": 10600, "eau_seule": 6200},
    "H2": {"atmosphere": 10600, "eau_seule": 6200},
    "H3": {"atmosphere": 9700, "eau_seule": 5400},
}


def AGRI_UT_104(type_condensation, puissance_electrique_nominale, zone=None,
                departement=None, version_fiche=None):
    """AGRI-UT-104 — Régulation d'un groupe de froid en haute pression
    flottante.

    Version codée : vA23-1. Source : PDF vA23-1, section 5 (tableau à double
    entrée relu sur l'image).
    Formule : kWh cumac = montant (kWh cumac/kW) × P.
                    condensation / atmosphère   condensation à eau seule
      H1 ou H2              10 600                       6 200
      H3                     9 700                       5 400
    type_condensation : 'atmosphere' (air sec, évaporatif, tours, aéro...)
    ou 'eau_seule' (eau de nappe ou de cours d'eau).
    P (kW) : puissance électrique nominale totale du groupe, hors
    compresseurs de secours.
    Zone : `zone` (H1/H2/H3) ou `departement`.
    Non vérifié : éligibilité (étude technique préalable).
    """
    fiche = "AGRI-UT-104"
    v = _version(fiche, version_fiche, _V_UT_104)
    z = zone_climatique(zone=zone, departement=departement)
    tc = _cle(type_condensation)
    unitaire = choisir(_UT_104[z], tc, "type_condensation", fiche)
    p = positif(puissance_electrique_nominale,
                "puissance_electrique_nominale", fiche)
    return {"kWh_cumac": unitaire * p, "zone": z, "type_condensation": tc,
            "montant_unitaire_kWh_cumac_par_kW": unitaire,
            "puissance_electrique_nominale_kW": p, "version_fiche": v}


# ---------------------------------------------------------------------------
# Registre
# ---------------------------------------------------------------------------

FICHES = {
    "AGRI-EQ-101": {"fonction": AGRI_EQ_101, "versions": _V_EQ_101},
    "AGRI-EQ-102": {"fonction": AGRI_EQ_102, "versions": _V_EQ_102},
    "AGRI-EQ-104": {"fonction": AGRI_EQ_104, "versions": _V_EQ_104},
    "AGRI-EQ-105": {"fonction": AGRI_EQ_105, "versions": _V_EQ_105},
    "AGRI-EQ-106": {"fonction": AGRI_EQ_106, "versions": _V_EQ_106},
    "AGRI-EQ-107": {"fonction": AGRI_EQ_107, "versions": _V_EQ_107},
    "AGRI-EQ-108": {"fonction": AGRI_EQ_108, "versions": _V_EQ_108},
    "AGRI-EQ-109": {"fonction": AGRI_EQ_109, "versions": _V_EQ_109},
    "AGRI-EQ-111": {"fonction": AGRI_EQ_111, "versions": _V_EQ_111},
    "AGRI-EQ-112": {"fonction": AGRI_EQ_112, "versions": _V_EQ_112},
    "AGRI-SE-101": {"fonction": AGRI_SE_101, "versions": _V_SE_101},
    "AGRI-TH-101": {"fonction": AGRI_TH_101, "versions": _V_TH_101},
    "AGRI-TH-102": {"fonction": AGRI_TH_102, "versions": _V_TH_102},
    "AGRI-TH-103": {"fonction": AGRI_TH_103, "versions": _V_TH_103},
    "AGRI-TH-104": {"fonction": AGRI_TH_104, "versions": _V_TH_104},
    "AGRI-TH-105": {"fonction": AGRI_TH_105, "versions": _V_TH_105},
    "AGRI-TH-108": {"fonction": AGRI_TH_108, "versions": _V_TH_108},
    "AGRI-TH-109": {"fonction": AGRI_TH_109, "versions": _V_TH_109},
    "AGRI-TH-110": {"fonction": AGRI_TH_110, "versions": _V_TH_110},
    "AGRI-TH-113": {"fonction": AGRI_TH_113, "versions": _V_TH_113},
    "AGRI-TH-118": {"fonction": AGRI_TH_118, "versions": _V_TH_118},
    "AGRI-UT-101": {"fonction": AGRI_UT_101, "versions": _V_UT_101},
    "AGRI-UT-102": {"fonction": AGRI_UT_102, "versions": _V_UT_102},
    "AGRI-UT-103": {"fonction": AGRI_UT_103, "versions": _V_UT_103},
    "AGRI-UT-104": {"fonction": AGRI_UT_104, "versions": _V_UT_104},
}

NON_CODEES = {}
