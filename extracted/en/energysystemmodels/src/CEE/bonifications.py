"""Bonifications des certificats d'économies d'énergie (CEE).

SOURCES
-------
Arrêté du 29 décembre 2014 relatif aux modalités d'application du dispositif
des certificats d'économies d'énergie, VERSION CONSOLIDÉE AU 1er AVRIL 2026
publiée par le ministère (fichier docx). Chaque bonification du registre
cite son article et son alinéa.

Compléments relus le 10/12/2026 sur aida.ineris.fr (texte des arrêtés et
version consolidée de l'arrêté du 29/12/2014) :
  - arrêté du 05/11/2026 (JO du 10/11/2026), art. 3 et 4 : articles 3-5-2,
    3-6 et 3-9, engagements à compter du 16/11/2026 ;
  - arrêté du 06/11/2026 (JO du 10/11/2026, NOR ECOR2624880A), art. 2 et 4 :
    article 3-6 IV bis, engagements à compter du 17/11/2026 ;
  - arrêté du 12/11/2026 (JO du 14/11/2026, NOR ECOR2629714A) : article 5-1,
    ×3 au lieu de ×2, engagements du 15/11/2026 au 31/12/2026.
Les bonifications ainsi réécrites portent le suffixe « .v2026-11 » (la
numérotation de l'article 3-6 a changé) et trois catégories de ménage :
'tres_modeste' (art. 3-1 II bis), 'precaire' (II ter sans être très modeste)
et 'autre'. Les anciennes s'arrêtent au 15/11/2026.

Ce module est PUR : il n'importe pas `CEE.py`. Il part d'un volume de base
(kWh cumac, calculé par la fiche) et rend le volume bonifié. Il ne vérifie
PAS la validité de la fiche elle-même à la date d'engagement : c'est le rôle
de `validite.py`, à appeler d'abord.

MONTANT, PAS ÉLIGIBILITÉ
------------------------
Comme `CEE.py`, ce module calcule un MONTANT. Les paramètres exigés sont
ceux qui FIXENT la valeur (catégorie de ménage, énergie remplacée, masse du
véhicule...) ou une condition chiffrée écrite dans la phrase même de la
bonification (température de sortie de condenseur > 70 °C, coût ≤ 47 000 €
TTC...). Les autres conditions (signature de la charte, dépose de
l'équipement, rôle actif et incitatif, résidence principale, preuve de
réalisation...) sont listées dans `conditions` et rappelées dans les `notes`
du résultat : NON VÉRIFIÉES par le code.

⚠️ ÉCARTS CONNUS — DOCUMENTÉS, NON COMBLÉS
-----------------------------------------
1. DÉBUT NON DATÉ. Le texte consolidé ne fixe presque jamais la date à
   partir de laquelle une bonification s'applique ; il ne fixe souvent que la
   fin. La seule borne basse démontrée par la source est l'entrée en vigueur
   de l'arrêté lui-même, le 01/01/2015 (art. 9). Quand le texte ne date pas
   le début, `debut` vaut None, le calcul est accepté à partir du 01/01/2015,
   et une `DebutNonEtabliWarning` rappelle que la valeur est celle du texte
   consolidé au 01/04/2026 : une version antérieure de l'article a pu fixer
   une autre valeur (les « Coup de pouce » ont été modifiés à de nombreuses
   reprises). Une date antérieure au 01/01/2015 lève ValueError.

2. SOURCE ARRÊTÉE AU 01/04/2026. Des arrêtés postérieurs ont créé ou
   modifié des bonifications et NE SONT PAS dans la source (voir
   `LACUNES_POST_CONSOLIDATION`, et `LACUNES_COMBLEES` pour celles que les
   compléments ci-dessus couvrent depuis le 16/11/2026, `LACUNES_TARDIVES`
   pour TRA-EQ-128). Pour ces fiches, toute bonification
   demandée pour une date d'engagement POSTÉRIEURE au 01/04/2026 lève
   `SourcePerimeeError` (sous-classe de ValueError) qui nomme l'arrêté
   manquant — y compris depuis `bonifications_possibles`, car une liste qui
   omettrait sans le dire la bonification créée par l'arrêté manquant serait
   une retombée silencieuse. Choix : une ERREUR plutôt qu'un avertissement,
   parce que l'arrêté peut avoir changé le coefficient lui-même (TRA-EQ-117,
   BAR-TH-171...) : rendre l'ancien serait rendre un montant plausible et
   faux. `lacune_source(fiche, date)` permet de tester le cas sans exception.
   Pour les AUTRES fiches, une date postérieure au 01/04/2026 est acceptée,
   mais le résultat porte une note : une modification postérieure inconnue de
   l'appelant reste possible.

3. CUMUL. L'article 7 interdit le cumul des bonifications des articles 3-4
   à 6 entre elles ; plusieurs articles ajoutent l'article 6-1. Le texte ne
   dit JAMAIS comment combiner deux bonifications cumulables (produit ?
   somme ?) : `appliquer_bonification` n'en applique donc qu'une, et
   `verifier_cumul` dit seulement si la combinaison est interdite, ou non
   réglée par le texte.

4. DATE DE PRISE D'EFFET DE LA CHARTE. Les articles 3-4 II, 3-5-2 III,
   3-5-3 III et 3-6 II exigent une date d'engagement « postérieure » à la
   prise d'effet de la charte ; les chartes IV-7 et IV-8 écrivent « égale ou
   postérieure ». Le code suit l'ARTICLE (strictement postérieure) quand la
   date de prise d'effet est fournie.
"""

import datetime as dt
import math
import warnings

from ._commun import tranche
from .validite import normaliser_code, normaliser_date

SOURCE = ("Arrêté du 29 décembre 2014 relatif aux modalités d'application du "
          "dispositif des certificats d'économies d'énergie, version "
          "consolidée au 1er avril 2026 (ministère chargé de l'énergie)")

#: Date de la consolidation : rien de postérieur n'est dans la source.
DATE_CONSOLIDATION = dt.date(2026, 4, 1)

#: Art. 9 : « Le présent arrêté entre en vigueur le 1er janvier 2015. »
#: Seule borne basse démontrée quand l'article ne date pas son début.
ENTREE_EN_VIGUEUR = dt.date(2015, 1, 1)

#: Code conventionnel des opérations spécifiques (hors fiche standardisée),
#: pour les articles 4, 5 et 5-1 qui les visent.
OPERATION_SPECIFIQUE = "OPERATION-SPECIFIQUE"

ENERGIES_FOSSILES = ("charbon", "fioul", "gaz")

#: Arrêtés postérieurs au 01/04/2026, absents de la source, qui ont créé ou
#: modifié des bonifications (liste fournie avec la commande de ce module ;
#: la note du catalogue pour BAR-TH-174 confirme l'arrêté du 17/08/2026).
LACUNES_POST_CONSOLIDATION = {
    "IND-UT-141": "arrêtés des 1er et 18 septembre 2026",
    "TRA-EQ-133": "arrêté du 10 août 2026",
    "TRA-EQ-114": "arrêtés des 18 mai, 16 juillet et 10 août 2026",
    # Modifiée aussi par l'arrêté du 05/11/2026, art. 3 IV.
    "TRA-EQ-117": "arrêtés des 18 mai, 16 juillet et 10 août 2026",
    "BAR-TH-171": "arrêté du 29 mai 2026",
    "BAR-TH-172": "arrêté du 29 mai 2026",
    "BAR-TH-101": "arrêté du 17 août 2026",
    "BAR-TH-143": "arrêté du 17 août 2026",
    "BAR-TH-148": "arrêté du 17 août 2026",
    "BAR-TH-162": "arrêté du 17 août 2026",
    "BAR-TH-168": "arrêté du 17 août 2026",
    "BAR-TH-174": "arrêté du 17 août 2026",
    "BAR-TH-175": "arrêté du 17 août 2026",
}

#: Date à partir de laquelle le texte en vigueur est codé (arrêté du
#: 05/11/2026, art. 4) : la lacune ne court plus. BAR-TH-168 n'y est pas : la
#: fiche est supprimée depuis le 04/11/2026.
LACUNES_COMBLEES = {code: dt.date(2026, 11, 16) for code in (
    "BAR-TH-101", "BAR-TH-143", "BAR-TH-148", "BAR-TH-162", "BAR-TH-171",
    "BAR-TH-172", "BAR-TH-174", "BAR-TH-175")}

#: Fiches dont la bonification reste celle de la source jusqu'à une date
#: connue : {code: (premier jour de la lacune, arrêtés)}.
LACUNES_TARDIVES = {
    # JO du 24/09/2026, en vigueur par étapes : lendemain de la publication,
    # 01/10/2026, 01/11/2026 et 01/01/2027.
    "TRA-EQ-128": (dt.date(2026, 9, 25),
                   "arrêtés des 18 septembre et 18 novembre 2026"),
}


class SourcePerimeeError(ValueError):
    """La bonification dépend d'un arrêté postérieur au 01/04/2026, absent
    de la source consolidée."""


class CumulInterditError(ValueError):
    """Le texte interdit de cumuler ces bonifications."""


class DebutNonEtabliWarning(UserWarning):
    """Le texte consolidé ne date pas le début de la bonification : la valeur
    rendue est celle du texte au 01/04/2026."""


def _d(annee, mois, jour):
    return dt.date(annee, mois, jour)


def _fr(jour):
    return jour.strftime("%d/%m/%Y") if jour else "—"


# ---------------------------------------------------------------------------
# Lecture des paramètres
# ---------------------------------------------------------------------------

def _choix(p, nom, admis, ident):
    if nom not in p or p[nom] is None:
        raise ValueError("bonification %s : paramètre %r requis (valeurs "
                         "admises : %s)." % (ident, nom,
                                             ", ".join(map(repr, admis))))
    v = p[nom]
    if isinstance(v, str):
        v = v.strip().lower()
    if v not in admis:
        raise ValueError("bonification %s : %s = %r hors du texte (valeurs "
                         "admises : %s)." % (ident, nom, p[nom],
                                             ", ".join(map(repr, admis))))
    return v


def _nombre(p, nom, ident, mini=None, maxi=None, mini_strict=False,
            maxi_strict=False):
    if nom not in p or p[nom] is None:
        raise ValueError("bonification %s : paramètre numérique %r requis."
                         % (ident, nom))
    try:
        x = float(p[nom])
    except (TypeError, ValueError):
        raise ValueError("bonification %s : %s = %r n'est pas un nombre."
                         % (ident, nom, p[nom])) from None
    if math.isnan(x) or math.isinf(x):
        raise ValueError("bonification %s : %s = %r n'est pas fini."
                         % (ident, nom, p[nom]))
    if mini is not None and (x < mini or (mini_strict and x == mini)):
        raise ValueError("bonification %s : %s = %r doit être %s %s."
                         % (ident, nom, p[nom], ">" if mini_strict else ">=",
                            mini))
    if maxi is not None and (x > maxi or (maxi_strict and x == maxi)):
        raise ValueError("bonification %s : %s = %r doit être %s %s."
                         % (ident, nom, p[nom], "<" if maxi_strict else "<=",
                            maxi))
    return x


def _vrai(p, nom, ident, texte):
    if p.get(nom) is not True:
        raise ValueError("bonification %s : %s doit valoir True (%s) ; reçu "
                         "%r." % (ident, nom, texte, p.get(nom)))


def _energie(p, ident, admis=ENERGIES_FOSSILES):
    return _choix(p, "energie_remplacee", admis, ident)


# ---------------------------------------------------------------------------
# Calculs, un par bonification : (base, fiche, jour, p) -> (kWh, coef,
# montant forfaitaire, notes). `coef` ou `montant` vaut None selon la nature.
# ---------------------------------------------------------------------------

def _coef(c):
    def calc(base, fiche, jour, p):
        return base * c, c, None, []
    return calc


def _c_3_4_biomasse(ident):
    # Art. 3-4 III 4° et 7° : « multiplié par un coefficient 3, lorsque la
    # chaudière biomasse installée vient en remplacement d'une chaudière au
    # gaz. Ce coefficient est porté à 4 [...] au charbon ou au fioul ».
    def calc(base, fiche, jour, p):
        c = 3 if _energie(p, ident) == "gaz" else 4
        return base * c, c, None, []
    return calc


def _c_3_4_fossile(ident, c):
    # Art. 3-4 III bis 1° à 3° : remplacement « d'une chaudière au charbon,
    # au fioul ou au gaz ».
    def calc(base, fiche, jour, p):
        _energie(p, ident)
        return base * c, c, None, []
    return calc


def _c_3_4_bar_th_137(base, fiche, jour, p):
    # Art. 3-4 III bis 4° a) et b).
    ident = "3-4.IIIbis.4"
    _energie(p, ident)
    n = _nombre(p, "nb_logements", ident, mini=1)
    if n != int(n):
        raise ValueError("bonification %s : nb_logements = %r doit être "
                         "entier." % (ident, p["nb_logements"]))
    if n <= 125:
        m, f = 24000 * n + 9000000, "a) 24 000 × N + 9 000 000 (N ≤ 125)"
    else:
        m, f = 54000 * n + 5200000, "b) 54 000 × N + 5 200 000 (N > 125)"
    return m, None, m, ["formule %s, N = %d logements." % (f, n),
                        "une seule bonification par sous-station raccordée."]


def _c_3_4_bat_th_127(base, fiche, jour, p):
    # Art. 3-4 III bis 5° a) et b).
    ident = "3-4.IIIbis.5"
    _energie(p, ident)
    s = _nombre(p, "surface_chauffee_m2", ident, mini=0, mini_strict=True)
    if s <= 7500:
        m, f = 200 * s + 9500000, "a) 200 × S + 9 500 000 (S ≤ 7 500 m²)"
    else:
        m, f = 800 * s + 5000000, "b) 800 × S + 5 000 000 (S > 7 500 m²)"
    return m, None, m, ["formule %s, S = %g m²." % (f, s),
                        "une seule bonification par sous-station raccordée."]


def _c_3_4_1(base, fiche, jour, p):
    ident = "3-4-1"
    _vrai(p, "france_metropolitaine", ident,
          "art. 3-4-1 : opérations engagées « en France métropolitaine »")
    nature = _choix(p, "nature_gtb", ("acquisition", "amelioration"), ident)
    c = 2 if nature == "acquisition" else 1.5
    return base * c, c, None, []


def _c_menage_modeste(ident, c):
    # Art. 3-5-2 IV et IV bis : coefficient « pour les actions au bénéfice
    # des ménages modestes mentionnés au II ter de l'article 3-1 » ; aucun
    # coefficient n'est écrit pour les autres ménages.
    def calc(base, fiche, jour, p):
        if _choix(p, "menage", ("modeste", "autre"), ident) != "modeste":
            raise ValueError("bonification %s : aucune bonification n'est "
                             "prévue pour un ménage non modeste." % ident)
        return base * c, c, None, []
    return calc


def _c_3_5_3(base, fiche, jour, p):
    ident = "3-5-3.IV"
    t = _choix(p, "travaux", ("remplacement_fossile_par_renouvelable",
                              "autres"), ident)
    c = 3 if t == "remplacement_fossile_par_renouvelable" else 2
    return base * c, c, None, []


def _c_forfait_menage(ident, modeste, autre, energies):
    def calc(base, fiche, jour, p):
        _energie(p, ident, energies)
        m = modeste if _choix(p, "menage", ("modeste", "autre"),
                              ident) == "modeste" else autre
        return m, None, m, []
    return calc


def _c_coef_menage(ident, modeste, autre, energies):
    def calc(base, fiche, jour, p):
        _energie(p, ident, energies)
        c = modeste if _choix(p, "menage", ("modeste", "autre"),
                              ident) == "modeste" else autre
        return base * c, c, None, []
    return calc


#: Catégories depuis le 16/11/2026 : art. 3-1 II bis (très modestes), II ter
#: (précarité énergétique, sans être très modeste), autres.
MENAGES_2026_11 = ("tres_modeste", "precaire", "autre")


def _c_menage_2026_11(ident, coefs, energies=None, sans_fossile=False,
                      exige=()):
    """Coefficient selon la catégorie de ménage ; `coefs[cat]` à None quand
    le texte n'en écrit aucun. `exige` : paramètres (nom, texte) à True."""
    def calc(base, fiche, jour, p):
        if energies:
            _energie(p, ident, energies)
        if sans_fossile:
            _vrai(p, "sans_equipement_fossile", ident,
                  "aucun équipement susceptible d'utiliser des combustibles "
                  "fossiles installé ou conservé")
        for nom, texte in exige:
            _vrai(p, nom, ident, texte)
        cat = _choix(p, "menage", MENAGES_2026_11, ident)
        c = coefs[MENAGES_2026_11.index(cat)]
        if c is None:
            raise ValueError("bonification %s : le texte n'écrit aucun "
                             "coefficient pour la catégorie %r."
                             % (ident, cat))
        return base * c, c, None, []
    return calc


def _c_offre_integree(base, fiche, jour, p):
    # Art. 3-6 IV bis 1° a) et b).
    ident = "3-6.IVbis.1.v2026-11"
    _energie(p, ident)
    _vrai(p, "agrement_pac", ident, _TXT_AGREMENT)
    if _choix(p, "menage", MENAGES_2026_11, ident) == "autre":
        raise ValueError("bonification %s : réservée aux ménages en situation "
                         "de précarité énergétique (art. 3-1 II ter)." % ident)
    usage = _choix(p, "usage_pac", ("chauffage", "chauffage_ecs"), ident)
    m = 760000 if usage == "chauffage" else 875000
    return m, None, m, []


_TXT_AGREMENT = ("modèle de PAC agréé à la date d'engagement, décret "
                 "n° 2026-413 du 29 mai 2026")


def _c_coef_energie(ident, c, energies=ENERGIES_FOSSILES):
    def calc(base, fiche, jour, p):
        _energie(p, ident, energies)
        return base * c, c, None, []
    return calc


def _c_3_6_1(base, fiche, jour, p):
    n = _nombre(p, "nb_logements", "3-6-1", mini=1)
    m = 27300 * n
    return m, None, m, ["27 300 kWh cumac × %g logement(s)." % n]


#: Art. 3-6-2 III, tableau des facteurs correctifs de surface.
FACTEUR_SURFACE_3_6_2 = (
    (None, 35, 0.5, "()"),
    (35, 60, 0.6, "[)"),
    (60, 70, 0.7, "[)"),
    (70, 90, 0.8, "[)"),
    (90, 110, 1.0, "[)"),
    (110, 130, 1.1, "[]"),
    (130, None, 1.2, "()"),
)


def _c_3_6_2(base, fiche, jour, p):
    ident = "3-6-2"
    _choix(p, "classe_regulation", ("a", "b"), ident)
    if "surface_chauffee_m2" not in p or p["surface_chauffee_m2"] is None:
        raise ValueError("bonification 3-6-2 : paramètre "
                         "'surface_chauffee_m2' requis (un nombre, ou une "
                         "liste : une surface par logement).")
    s = p["surface_chauffee_m2"]
    surfaces = list(s) if isinstance(s, (list, tuple)) else [s]
    if not surfaces:
        raise ValueError("bonification 3-6-2 : aucune surface fournie.")
    total, detail = 0.0, []
    for x in surfaces:
        x = _nombre({"surface_chauffee_m2": x}, "surface_chauffee_m2", ident,
                    mini=0, mini_strict=True)
        f = tranche(x, FACTEUR_SURFACE_3_6_2, "surface_chauffee_m2",
                    "bonification 3-6-2")
        total += 80000 * f
        detail.append("%g m² -> %g" % (x, f))
    return total, None, total, ["80 000 kWh cumac × facteur de surface par "
                                "logement : " + " ; ".join(detail)]


def _c_par_m2(ident, table, categories):
    def calc(base, fiche, jour, p):
        cat = _choix(p, "menage", categories, ident)
        s = _nombre(p, "surface_isolant_m2", ident, mini=0, mini_strict=True)
        u = table[fiche][cat]
        return u * s, None, u * s, ["%g kWh cumac/m² × %g m² d'isolant posé."
                                    % (u, s)]
    return calc


def _c_vul(ident):
    # Art. 3-7-3 III et IV, 1° à 3°.
    def calc(base, fiche, jour, p):
        if _choix(p, "type_vehicule", ("vul_neuf", "autre"),
                  ident) != "vul_neuf":
            raise ValueError("bonification %s : seules les catégories « "
                             "véhicule utilitaire léger neuf » sont "
                             "bonifiées." % ident)
        _vrai(p, "fabrication_eee_listee", ident,
              "site de fabrication dans l'EEE et véhicule sur la liste "
              "publiée, art. 3-7-3 IX")
        m = _nombre(p, "masse_t", ident, mini=0, mini_strict=True)
        c = tranche(m, ((None, 1.55, 3, "(]"), (1.55, 2, 5, "(]"),
                        (2, None, 7, "()")), "masse_t", "bonification " + ident)
        return base * c, c, None, ["masse %g t : la grandeur (PTAC, masse à "
                                   "vide...) n'est pas précisée par "
                                   "l'article ; voir la fiche." % m]
    return calc


def _c_3_7_3_vi_neuf(base, fiche, jour, p):
    ident = "3-7-3.VI.neuf"
    _vrai(p, "fabrication_eee_listee", ident,
          "site de fabrication dans l'EEE et véhicule sur la liste publiée, "
          "art. 3-7-3 IX 2° et 3°")
    cat = _choix(p, "categorie", ("camion_porteur", "tracteur_routier",
                                  "benne_ordures_menageres"), ident)
    if cat == "tracteur_routier":
        return base * 7, 7, None, ["6° : tracteur routier."]
    if cat == "benne_ordures_menageres":
        return base * 4, 4, None, ["7° : benne à ordures ménagères."]
    m = _nombre(p, "masse_t", ident, mini=0, mini_strict=True)
    c = tranche(m, (
        (3.5, 4.25, 7, "()"),    # 1° > 3,5 t et < 4,25 t
        (4.25, 7.5, 7, "[)"),    # 2° ≥ 4,25 t et < 7,5 t
        (7.5, 12, 7, "[]"),      # 3° ≥ 7,5 t et ≤ 12 t
        (12, 19, 9, "()"),       # 4° > 12 t et < 19 t
        (19, 26, 9, "[)"),       # 5° ≥ 19 t et < 26 t
        (26, None, 7, "[)"),     # 6° ≥ 26 t
    ), "masse_t", "bonification " + ident)
    return base * c, c, None, ["camion porteur de %g t." % m]


def _c_3_7_3_viii(ident, precaire, modeste, autre, eee_batterie):
    def calc(base, fiche, jour, p):
        if _choix(p, "type_vehicule", ("m1_neuf", "autre"),
                  ident) != "m1_neuf":
            raise ValueError("bonification %s : seule la catégorie « "
                             "véhicule léger neuf M1 » est bonifiée." % ident)
        _nombre(p, "cout_acquisition_ttc_eur", ident, mini=0, maxi=47000)
        _nombre(p, "masse_ordre_marche_kg", ident, mini=0, maxi=2400,
                maxi_strict=True)
        if eee_batterie:
            _vrai(p, "fabrication_et_batterie_eee_listees", ident,
                  "sites de fabrication du véhicule et de production de la "
                  "batterie dans l'EEE, liste publiée, art. 3-7-3 VIII 2° et "
                  "5°")
        cat = _choix(p, "menage", ("precaire", "modeste", "autre"), ident)
        c = {"precaire": precaire, "modeste": modeste, "autre": autre}[cat]
        return base * c, c, None, ["catégories de ménage au sens de "
                                   "l'art. 3-1 bis (plafonds Île-de-France)."]
    return calc


def _c_seuil(ident, nom, seuil, c, strict=False, texte=""):
    def calc(base, fiche, jour, p):
        x = _nombre(p, nom, ident)
        if x < seuil or (strict and x == seuil):
            raise ValueError("bonification %s : %s = %g, il faut %s %g (%s)."
                             % (ident, nom, x, ">" if strict else ">=",
                                seuil, texte))
        return base * c, c, None, []
    return calc


def _c_zni(base, fiche, jour, p):
    return base * 2, 2, None, []


#: Annexe III : facteurs d'émission (gCO2eq/kWh PCI) pour l'article 5. Le
#: CSR (de 55 à 230 selon la part de biomasse) n'a pas de valeur unique : il
#: faut fournir le facteur numérique.
FACTEURS_EMISSION_ANNEXE_III = {
    "lignite": 364,
    "charbon": 354,          # « Charbon (anthracite) »
    "biomasse": 0,
    "fioul domestique": 279,
    "gazole": 267,
    "gaz de petrole liquefie": 227,
    "gaz naturel": 202,
}


def _facteur(p, nom, ident):
    if nom not in p or p[nom] is None:
        raise ValueError("bonification %s : paramètre %r requis (gCO2eq/kWh "
                         "PCI, nombre ou combustible de l'annexe III : %s)."
                         % (ident, nom,
                            ", ".join(sorted(FACTEURS_EMISSION_ANNEXE_III))))
    v = p[nom]
    if isinstance(v, str):
        cle = v.strip().lower()
        if cle not in FACTEURS_EMISSION_ANNEXE_III:
            raise ValueError("bonification %s : %s = %r absent de l'annexe "
                             "III (le CSR n'y a qu'une plage 55-230 : fournir "
                             "le facteur justifié en nombre)." % (ident, nom, v))
        return float(FACTEURS_EMISSION_ANNEXE_III[cle])
    return _nombre(p, nom, ident, mini=0)


def _c_art5(base, fiche, jour, p):
    ident = "5"
    _vrai(p, "releve_D221_20", ident, "opération mentionnée à l'article "
          "D. 221-20 du code de l'énergie, hors substitution exclusive entre "
          "combustibles fossiles")
    fi = _facteur(p, "facteur_initial", ident)
    ff = _facteur(p, "facteur_final", ident)
    if ff >= fi:
        raise ValueError("bonification 5 : le combustible final (%g) doit "
                         "être moins émetteur que l'initial (%g)." % (ff, fi))
    part = _nombre(p, "part_substitution", ident, mini=0, maxi=1)
    c = 1.75 * (1 + (fi - ff) / 100)
    kwh = base * (1 - part) + base * part * c
    return kwh, c, None, ["C = 1,75 × (1 + (%g - %g)/100) = %.6g appliqué à "
                          "la part %g du volume." % (fi, ff, c, part)]


def _c_art5_1(base, fiche, jour, p):
    ident = "5-1"
    capex = _nombre(p, "depenses_investissement_ht_eur", ident, mini=0)
    autre = p.get("valorisation_autre_dispositif_eur_mwhc")
    notes = []
    if autre is None:
        valo = 6.5
        notes.append("valorisation 6,5 €/MWhc : aucune valeur d'un autre "
                     "dispositif national fournie.")
    else:
        valo = max(6.5, _nombre(p, "valorisation_autre_dispositif_eur_mwhc",
                                ident, mini=0, mini_strict=True))
    plafond = 0.65 * capex / valo * 1000.0      # MWh cumac -> kWh cumac
    # Arrêté du 12/11/2026, art. 1er III : « deux » remplacé par « trois ».
    c = 3 if jour >= dt.date(2026, 11, 15) else 2
    kwh = min(c * base, plafond)
    notes.append("plafond 65 %% × %g € / %g €/MWhc = %g kWh cumac%s."
                 % (capex, valo, plafond,
                    " (ATTEINT)" if plafond < c * base else ""))
    return kwh, c, None, notes


def _c_cpe(autres_annexes):
    def calc(base, fiche, jour, p):
        ident = "6.autres_annexes" if autres_annexes else "6.annexes_2_3"
        a = p.get("annexe_arrete_22_12_2014")
        if a is None:
            raise ValueError("bonification %s : paramètre "
                             "'annexe_arrete_22_12_2014' requis (numéro de "
                             "l'annexe de l'arrêté du 22/12/2014 qui porte la "
                             "fiche ; la source ne le donne pas)." % ident)
        try:
            a = int(a)
        except (TypeError, ValueError):
            raise ValueError("bonification %s : annexe_arrete_22_12_2014 = "
                             "%r illisible." % (ident, a)) from None
        if autres_annexes == (a in (2, 3)):
            raise ValueError("bonification %s : fiche de l'annexe %d, relève "
                             "de %s." % (ident, a, "6.annexes_2_3"
                                         if a in (2, 3) else
                                         "6.autres_annexes"))
        duree = _nombre(p, "duree_garantie_ans", ident, mini=5)
        e = _nombre(p, "niveau_economies_E", ident, mini=0.20, maxi=1)
        if duree < 10:
            c = 1 + (1 * e if autres_annexes else 2 * e)
        else:
            c = 1 + (1.1 * e if autres_annexes else 3 * e)
        return base * c, c, None, ["E = %g, garantie %g ans." % (e, duree)]
    return calc


def _c_6_1(base, fiche, jour, p):
    ident = "6-1"
    part = _nombre(p, "part_grande_precarite", ident, mini=0, maxi=1)
    if fiche in ("BAR-EN-101", "BAR-EN-103"):
        # « Il est mis fin à cette bonification pour [...] BAR-EN-101 [...]
        # et BAR-EN-103 [...] engagées à compter du 1er mai 2021 ou achevées
        # à compter du 30 septembre 2021. »
        if jour >= _d(2021, 5, 1):
            raise ValueError("bonification 6-1 : fin pour %s engagée à "
                             "compter du 01/05/2021." % fiche)
        fin = p.get("date_achevement")
        if fin is None:
            raise ValueError("bonification 6-1 : date_achevement requise "
                             "pour %s (fin si achevée à compter du "
                             "30/09/2021)." % fiche)
        if normaliser_date(fin) >= _d(2021, 9, 30):
            raise ValueError("bonification 6-1 : fin pour %s achevée à "
                             "compter du 30/09/2021." % fiche)
    return base * (1 + part), 2, None, ["×2 sur la part %g réalisée au "
                                        "bénéfice des ménages en grande "
                                        "précarité." % part]


# ---------------------------------------------------------------------------
# Registre
# ---------------------------------------------------------------------------

def _periode(debut=None, fin=None, achevement_min=None, achevement_max=None,
             achevement_requis=False, achevement_max_si=None):
    """`achevement_max_si` : suite de (engagee_au_plus_tard, achevement_max)
    qui remplace `achevement_max` selon la date d'engagement."""
    return dict(debut=debut, fin=fin, achevement_min=achevement_min,
                achevement_max=achevement_max,
                achevement_requis=achevement_requis,
                achevement_max_si=achevement_max_si or ())


BONIFICATIONS = {}


def _b(ident, article, fiches, nature, calcul, periodes=None, parametres=None,
       conditions=(), charte=None, abroge=False, resume="",
       fiches_exclues=()):
    BONIFICATIONS[ident] = dict(
        identifiant=ident, article=article, fiches=fiches,
        fiches_exclues=tuple(fiches_exclues), nature=nature,
        periodes=periodes or [_periode()], parametres=parametres or {},
        conditions=tuple(conditions), charte=charte, abroge=abroge,
        resume=resume, calcul=calcul)


_CH_3_4 = ("charte « Coup de pouce Chauffage des bâtiments résidentiels "
           "collectifs et tertiaires », annexes VIII, XII ou XII-1 (seule "
           "XII-1 peut être signée ; XII-1 pour les opérations engagées à "
           "compter du 01/01/2026)")
_COND_3_4 = ("signature de la charte et rôle actif et incitatif conforme "
             "(art. 3-4 I)",
             "engagement postérieur à la signature et à la prise d'effet de "
             "la charte (art. 3-4 II)",
             "copropriété immatriculée au registre (art. 3-4 I)",
             "dépose des équipements remplacés, sauf dérogations du VI "
             "(art. 3-4 IV)")
_E = {"energie_remplacee": ENERGIES_FOSSILES}

for _i, _f in (("4", "BAT-TH-157"), ("7", "BAR-TH-165")):
    _b("3-4.III." + _i, "3-4 III %s°" % _i, (_f,), "coefficient",
       _c_3_4_biomasse("3-4.III." + _i),
       periodes=[_periode(fin=_d(2025, 12, 31),
                          achevement_max=_d(2027, 12, 31))],
       parametres=_E, charte=_CH_3_4, conditions=_COND_3_4,
       resume="chaudière biomasse remplaçant une chaudière au gaz : ×3 ; au "
              "charbon ou au fioul : ×4")

for _i, _fs, _c in (("1", ("BAR-TH-178", "BAT-TH-162"), 5),
                    ("2", ("BAR-TH-179", "BAT-TH-163"), 3),
                    ("3", ("BAR-TH-180", "BAT-TH-164"), 4)):
    _b("3-4.IIIbis." + _i, "3-4 III bis %s°" % _i, _fs, "coefficient",
       _c_3_4_fossile("3-4.IIIbis." + _i, _c), parametres=_E,
       charte=_CH_3_4, conditions=_COND_3_4,
       resume="remplacement d'une chaudière au charbon, au fioul ou au gaz : "
              "×%d" % _c)

_COND_RESEAU = ("réseau de chaleur efficace au sens de l'article L. 711-4 du "
                "code de l'énergie (état actuel ou projet décidé)",
                "une seule bonification par sous-station raccordée")
_b("3-4.IIIbis.4", "3-4 III bis 4°", ("BAR-TH-137",), "formule",
   _c_3_4_bar_th_137,
   parametres=dict(_E, nb_logements="nombre total de logements raccordés à "
                   "la même sous-station"),
   charte=_CH_3_4, conditions=_COND_3_4 + _COND_RESEAU,
   resume="N ≤ 125 : 24 000 × N + 9 000 000 ; N > 125 : 54 000 × N + "
          "5 200 000 kWh cumac (remplace le volume de la fiche)")
_b("3-4.IIIbis.5", "3-4 III bis 5°", ("BAT-TH-127",), "formule",
   _c_3_4_bat_th_127,
   parametres=dict(_E, surface_chauffee_m2="surface chauffée totale des "
                   "bâtiments raccordés à la même sous-station (m²)"),
   charte=_CH_3_4, conditions=_COND_3_4 + _COND_RESEAU,
   resume="S ≤ 7 500 m² : 200 × S + 9 500 000 ; S > 7 500 m² : 800 × S + "
          "5 000 000 kWh cumac (remplace le volume de la fiche)")

_b("3-4-1", "3-4-1 (abrogé)", ("BAT-TH-116",), "coefficient", _c_3_4_1,
   periodes=[_periode(fin=_d(2024, 6, 30))], abroge=True,
   parametres={"nature_gtb": ("acquisition", "amelioration"),
               "france_metropolitaine": "True exigé"},
   resume="GTB : ×2 acquisition, ×1,5 amélioration d'un système existant")

#: Bonifications réécrites par l'arrêté du 05/11/2026 (art. 4 : engagements à
#: compter du 16/11/2026).
_P_AVANT_16_11 = [_periode(fin=_d(2026, 11, 15))]

_CH_3_5_2 = ("charte « Coup de pouce Rénovation d'ampleur des maisons et "
             "appartements individuels », annexes IV-5 ou IV-7 (seule IV-7 "
             "peut être signée)")
_b("3-5-2.IV", "3-5-2 IV", ("BAR-TH-174", "BAR-TH-175"), "coefficient",
   _c_menage_modeste("3-5-2.IV", 2), charte=_CH_3_5_2,
   periodes=_P_AVANT_16_11,
   parametres={"menage": ("modeste", "autre")},
   conditions=("demandeur signataire de la charte, rôle actif et incitatif "
               "conforme (art. 3-5-2 I)",
               "logement occupé à titre de résidence principale (IV)",
               "audit non sous-traité, visite physique (IV ter)",
               "AMO et solutions de financement proposées (V)"),
   resume="demandeur signataire de la charte : ×2 pour les ménages modestes")
_b("3-5-2.IVbis", "3-5-2 IV bis", ("BAR-TH-174", "BAR-TH-175"),
   "coefficient", _c_menage_modeste("3-5-2.IVbis", 4),
   periodes=_P_AVANT_16_11,
   parametres={"menage": ("modeste", "autre")},
   conditions=("demandeur : l'agence mentionnée à l'article L. 321-1 du CCH "
               "(Anah), rôle actif et incitatif selon II, IV bis, IV ter",
               "audit non sous-traité, visite physique (IV ter)"),
   resume="demandeur Anah : ×4 pour les ménages modestes")

_b("3-5-3.IV", "3-5-3 IV", ("BAR-TH-177",), "coefficient", _c_3_5_3,
   charte=("charte « Coup de pouce Rénovation performante de bâtiment "
           "résidentiel collectif », annexes IV-6 ou IV-8 (seule IV-8 peut "
           "être signée)"),
   parametres={"travaux": ("remplacement_fossile_par_renouvelable",
                           "autres")},
   conditions=("travaux sur parties communes ou d'intérêt collectif sur "
               "parties privatives (IV)",
               "bâtiment résidentiel collectif au sens du III (75 % / 65 %)",
               "raccordement à un réseau efficace prioritaire ; pas de "
               "charbon/fioul, gaz ≤ 30 % de couverture, pas de hausse des "
               "GES (III)",
               "audit non sous-traité (IV) ; AMO et financement (V)"),
   resume="×3 si tous les équipements au charbon, fioul ou gaz sont "
          "remplacés par un système renouvelable ; ×2 pour les autres travaux")

_CH_3_6 = ("charte « Coup de pouce Chauffage » : annexes V à V-4 pour le "
           "III, V-6 pour les IV et IV bis (seule V-6 peut être signée)")
_COND_3_6 = ("signature de la charte, rôle actif et incitatif conforme "
             "(art. 3-6 I)",
             "engagement postérieur à la signature et à la prise d'effet de "
             "la charte (art. 3-6 II)",
             "dépose de l'équipement existant sur la preuve de réalisation "
             "(art. 3-6 V)")
_P_3_6_III = [_periode(fin=_d(2025, 12, 31), achevement_max=_d(2026, 12, 31))]
_b("3-6.III.1", "3-6 III 1°", ("BAR-TH-113", "BAR-TH-159"), "forfait",
   _c_forfait_menage("3-6.III.1", 615400, 384600, ENERGIES_FOSSILES),
   periodes=_P_3_6_III, charte=_CH_3_6, conditions=_COND_3_6,
   parametres=dict(_E, menage=("modeste", "autre")),
   resume="remplacement d'une chaudière individuelle charbon/fioul/gaz : "
          "615 400 kWh cumac (ménage modeste), 384 600 (autres)")
_b("3-6.III.4", "3-6 III 4°", ("BAR-TH-112",), "forfait",
   _c_forfait_menage("3-6.III.4", 123100, 76900, ("charbon",)),
   periodes=_P_3_6_III, charte=_CH_3_6, conditions=_COND_3_6,
   parametres={"energie_remplacee": ("charbon",),
               "menage": ("modeste", "autre")},
   resume="remplacement d'un chauffage principalement au charbon : "
          "123 100 kWh cumac (modeste), 76 900 (autres)")
_COND_RP = ("logement occupé à titre de résidence principale (art. 3-6 IV)",)
_b("3-6.IV.1", "3-6 IV 1°", ("BAR-TH-171", "BAR-TH-172"), "coefficient",
   _c_coef_energie("3-6.IV.1", 5), charte=_CH_3_6, periodes=_P_AVANT_16_11,
   conditions=_COND_3_6 + _COND_RP, parametres=_E,
   resume="PAC remplaçant une chaudière individuelle charbon/fioul/gaz : ×5")
_b("3-6.IV.2", "3-6 IV 2°", ("BAR-TH-143",), "coefficient",
   _c_coef_energie("3-6.IV.2", 2), charte=_CH_3_6, periodes=_P_AVANT_16_11,
   conditions=_COND_3_6 + _COND_RP, parametres=_E,
   resume="SSC remplaçant une chaudière individuelle charbon/fioul/gaz : ×2")
_b("3-6.IV.3", "3-6 IV 3°", ("BAR-TH-137",), "coefficient",
   _c_coef_menage("3-6.IV.3", 2, 1.5, ENERGIES_FOSSILES), charte=_CH_3_6,
   periodes=_P_AVANT_16_11,
   conditions=_COND_3_6 + _COND_RP + (
       "maison individuelle raccordée à un réseau de chaleur efficace "
       "(L. 711-4)",),
   parametres=dict(_E, menage=("modeste", "autre")),
   resume="maison individuelle raccordée à un réseau efficace : ×2 "
          "(modeste), ×1,5 (autres)")
_b("3-6.IVbis.1", "3-6 IV bis 1°", ("BAR-TH-112",), "coefficient",
   _c_coef_menage("3-6.IVbis.1", 5, 4, ("charbon",)), charte=_CH_3_6,
   periodes=_P_AVANT_16_11,
   conditions=_COND_3_6,
   parametres={"energie_remplacee": ("charbon",),
               "menage": ("modeste", "autre")},
   resume="appareil au bois remplaçant un chauffage principalement au "
          "charbon : ×5 (modeste), ×4 (autres)")
_b("3-6.IVbis.2", "3-6 IV bis 2°", ("BAR-TH-113",), "coefficient",
   _c_coef_energie("3-6.IVbis.2", 5), charte=_CH_3_6, conditions=_COND_3_6,
   parametres=_E, periodes=_P_AVANT_16_11,
   resume="chaudière biomasse remplaçant une chaudière individuelle "
          "charbon/fioul/gaz : ×5")

# --- Textes en vigueur depuis le 16/11/2026 (arrêtés des 05 et 06/11/2026) ---
_P_16_11 = [_periode(debut=_d(2026, 11, 16))]
_P_16_11_A_2027 = [_periode(debut=_d(2026, 11, 16), fin=_d(2026, 12, 31))]
_M = {"menage": MENAGES_2026_11}
_SF = {"sans_equipement_fossile": "True exigé"}
_AG = {"agrement_pac": "True exigé"}
_CH_V6 = ("charte « Coup de pouce Chauffage », annexes V, V-2, V-3, V-4 ou V-6 "
          "(seule V-6 peut être signée)")
_COND_RP_V = ("logement occupé à titre de résidence principale (art. 3-6)",)
_COND_AUDIT = "audit non sous-traité, visite physique (IV ter)"
_b("3-5-2.IV.v2026-11", "3-5-2 IV", ("BAR-TH-174",), "coefficient",
   _c_menage_2026_11("3-5-2.IV.v2026-11", (2, None, None), exige=(
       ("logement_social_ou_intermediaire",
        "art. 3-5-2 IV : logements sociaux et intermédiaires"),)),
   periodes=_P_16_11,
   charte=("charte « Coup de pouce Rénovation d'ampleur », annexes IV-5, IV-7 "
           "ou IV-9 (seule IV-9 peut être signée)"),
   parametres=dict(_M, logement_social_ou_intermediaire="True exigé"),
   conditions=("demandeur signataire de la charte, rôle actif et incitatif "
               "conforme à l'annexe IV-9 (art. 3-5-2 I)", _COND_AUDIT),
   resume="maison, logement social ou intermédiaire, demandeur signataire : "
          "×2 pour les ménages très modestes")
_b("3-5-2.IVbis.v2026-11", "3-5-2 IV bis", ("BAR-TH-174", "BAR-TH-175"),
   "coefficient", _c_menage_2026_11("3-5-2.IVbis.v2026-11", (4, 3, 2)),
   periodes=_P_16_11, parametres=_M,
   conditions=("demandeur : l'agence mentionnée à l'article L. 321-1 du CCH "
               "(Anah)", _COND_AUDIT),
   resume="demandeur Anah : ×4 (très modeste), ×3 (précaire), ×2 (autres)")
_b("3-6.III.1.v2026-11", "3-6 III 1°", ("BAR-TH-171", "BAR-TH-172"),
   "coefficient",
   _c_menage_2026_11("3-6.III.1.v2026-11", (5, 3, 5), ENERGIES_FOSSILES,
                     exige=(("agrement_pac", _TXT_AGREMENT),)),
   periodes=_P_16_11, charte=_CH_V6, parametres=dict(_E, **_M, **_AG),
   conditions=_COND_3_6 + _COND_RP_V,
   resume="PAC agréée remplaçant une chaudière individuelle charbon/fioul/"
          "gaz : ×5 (très modeste), ×3 (précaire), ×5 (autres)")
_b("3-6.III.2.v2026-11", "3-6 III 2°", ("BAR-TH-143",), "coefficient",
   _c_menage_2026_11("3-6.III.2.v2026-11", (5, 3, 4), sans_fossile=True),
   periodes=_P_16_11_A_2027, charte=_CH_V6, parametres=dict(_M, **_SF),
   conditions=_COND_3_6 + _COND_RP_V,
   resume="SSC sans équipement fossile : ×5 (très modeste), ×3 (précaire), "
          "×4 (autres)")
_b("3-6.III.3.v2026-11", "3-6 III 3°", ("BAR-TH-137",), "coefficient",
   _c_menage_2026_11("3-6.III.3.v2026-11", (2, None, 1.5), ENERGIES_FOSSILES),
   periodes=_P_16_11, charte=_CH_V6, parametres=dict(_E, **_M),
   conditions=_COND_3_6 + _COND_RP_V + (
       "maison individuelle raccordée à un réseau de chaleur efficace "
       "(L. 711-4), actuel ou en projet décidé",),
   resume="maison individuelle raccordée à un réseau efficace : ×2 (très "
          "modeste), ×1,5 (autres) ; rien d'écrit pour les précaires")
_b("3-6.IV.1.v2026-11", "3-6 IV 1°", ("BAR-TH-112",), "coefficient",
   _c_menage_2026_11("3-6.IV.1.v2026-11", (5, 3, 4), ("charbon",)),
   periodes=_P_16_11, charte=_CH_V6,
   parametres=dict(_M, energie_remplacee=("charbon",)), conditions=_COND_3_6,
   resume="appareil au bois remplaçant un chauffage principalement au "
          "charbon : ×5 (très modeste), ×3 (précaire), ×4 (autres)")
_b("3-6.IV.2.v2026-11", "3-6 IV 2°", ("BAR-TH-113",), "coefficient",
   _c_menage_2026_11("3-6.IV.2.v2026-11", (5, 3, 5), ENERGIES_FOSSILES),
   periodes=_P_16_11, charte=_CH_V6, parametres=dict(_E, **_M),
   conditions=_COND_3_6,
   resume="chaudière biomasse remplaçant une chaudière individuelle charbon/"
          "fioul/gaz : ×5 (très modeste), ×3 (précaire), ×5 (autres)")
_b("3-6.IVbis.1.v2026-11", "3-6 IV bis 1°", ("BAR-TH-171",), "forfait",
   _c_offre_integree, periodes=[_periode(debut=_d(2026, 11, 17))],
   parametres=dict(_E, **_M, **_AG, usage_pac=("chauffage", "chauffage_ecs")),
   conditions=_COND_RP_V + (
       "offre intégrée sélectionnée par l'ADEME, opération déclarée à l'ADEME",
       "aucune aide de l'Anah demandée pour les mêmes travaux, sauf refus "
       "notifié",
       "loi d'eau < 55 °C (radiateurs) ou < 35 °C (planchers) à Tbase",
       "note de dimensionnement par émetteur (engagements depuis le "
       "01/01/2027), pilotage (depuis le 01/03/2027)"),
   resume="offre intégrée PAC, ménage précaire ou très modeste : 760 000 kWh "
          "cumac (chauffage), 875 000 (chauffage et ECS)")
_b("3-9.I.v2026-11", "3-9 I", ("BAR-TH-101",), "coefficient",
   _c_menage_2026_11("3-9.I.v2026-11", (5, 3, 4), sans_fossile=True),
   periodes=_P_16_11_A_2027, parametres=dict(_M, **_SF),
   resume="chauffe-eau solaire sans équipement fossile : ×5 (très modeste), "
          "×3 (précaire), ×4 (autres)")
_b("3-9.II.v2026-11", "3-9 II", ("BAR-TH-148",), "coefficient",
   _c_menage_2026_11("3-9.II.v2026-11", (7, 4, 4), sans_fossile=True, exige=(
       ("france_metropolitaine", "art. 3-9 II : France métropolitaine"),)),
   periodes=_P_16_11_A_2027,
   parametres=dict(_M, **_SF, france_metropolitaine="True exigé"),
   resume="chauffe-eau thermodynamique sans équipement fossile : ×7 (très "
          "modeste), ×4 (tous les autres)")
_b("3-9.III.v2026-11", "3-9 III", ("BAR-TH-162",), "coefficient",
   _c_menage_2026_11("3-9.III.v2026-11", (5, 3, 4), sans_fossile=True),
   periodes=_P_16_11_A_2027, parametres=dict(_M, **_SF),
   resume="capteurs hybrides à eau sans équipement fossile : ×5 (très "
          "modeste), ×3 (précaire), ×4 (autres)")

_b("3-6-1", "3-6-1 (abrogé)", ("BAR-TH-118",), "forfait", _c_3_6_1,
   periodes=[_periode(fin=_d(2021, 12, 31), achevement_max=_d(2022, 4, 30))],
   abroge=True, parametres={"nb_logements": "nombre de logements"},
   charte="charte « Coup de pouce Thermostat avec régulation performante », "
          "annexe V-1",
   conditions=("régulation de classe VI, VII ou VIII (avec boucle d'eau "
               "chaude) ou régulation automatique par pièce (sans) (III)",),
   resume="27 300 kWh cumac par logement")
_b("3-6-2", "3-6-2 (abrogé)", ("BAR-TH-173",), "forfait", _c_3_6_2,
   periodes=[_periode(fin=_d(2024, 12, 31))], abroge=True,
   parametres={"classe_regulation": ("a", "b"),
               "surface_chauffee_m2": "surface par logement (nombre ou "
                                      "liste)"},
   charte="charte « Coup de pouce Pilotage connecté du chauffage pièce par "
          "pièce », annexe V-5",
   conditions=("récupération en temps réel du signal EcoWatt ou EcoGaz et "
               "restitution à l'utilisateur (III)",),
   resume="80 000 kWh cumac × facteur de surface, par logement")

_CAT_37 = ("precaire", "grande_precarite", "autre")
_b("3-7", "3-7 (abrogé)", ("BAR-EN-101", "BAR-EN-103"), "forfait",
   _c_par_m2("3-7", {
       "BAR-EN-101": {"precaire": 3600, "grande_precarite": 3600,
                      "autre": 1800},
       "BAR-EN-103": {"precaire": 5500, "grande_precarite": 5500,
                      "autre": 3600}}, _CAT_37),
   periodes=[_periode(fin=_d(2020, 8, 31))], abroge=True,
   parametres={"menage": _CAT_37, "surface_isolant_m2": "m² d'isolant posé"},
   charte="charte « Coup de pouce Isolation », annexe VI",
   resume="par m² d'isolant : BAR-EN-101 3 600 (précarité) / 1 800 ; "
          "BAR-EN-103 5 500 / 3 600")
_b("3-7-1", "3-7-1 (abrogé)", ("BAR-EN-101", "BAR-EN-103"), "forfait",
   _c_par_m2("3-7-1", {f: {"modeste": 3600, "autre": 1800}
                       for f in ("BAR-EN-101", "BAR-EN-103")},
             ("modeste", "autre")),
   periodes=[_periode(debut=_d(2020, 9, 1), fin=_d(2021, 6, 30),
                      achevement_max=_d(2021, 12, 31),
                      achevement_max_si=((_d(2021, 2, 8), _d(2022, 2, 8)),))],
   abroge=True,
   parametres={"menage": ("modeste", "autre"),
               "surface_isolant_m2": "m² d'isolant posé"},
   charte="charte « Coup de pouce Isolation », annexes VII ou VII-1",
   resume="3 600 kWh cumac/m² (ménage modeste), 1 800 (autres)")
_b("3-7-2", "3-7-2 (abrogé)", ("BAR-EN-101", "BAR-EN-103"), "forfait",
   _c_par_m2("3-7-2", {f: {"precaire": 1600, "autre": 1400}
                       for f in ("BAR-EN-101", "BAR-EN-103")},
             ("precaire", "autre")),
   periodes=[_periode(debut=_d(2021, 7, 1), fin=_d(2022, 6, 30),
                      achevement_max=_d(2022, 9, 30)),
             _periode(debut=_d(2020, 9, 1), fin=_d(2021, 6, 30),
                      achevement_min=_d(2022, 1, 1),
                      achevement_max=_d(2022, 9, 30),
                      achevement_requis=True)],
   abroge=True,
   parametres={"menage": ("precaire", "autre"),
               "surface_isolant_m2": "m² d'isolant posé"},
   charte="charte « Coup de pouce Isolation », annexe VII-2",
   resume="1 600 kWh cumac/m² (précarité, art. 3-1 II bis), 1 400 (autres)")

_b("3-7-3.I", "3-7-3 I", ("TRA-SE-116",), "coefficient", _coef(4),
   resume="fret ferroviaire : ×4")
_b("3-7-3.II", "3-7-3 II", ("TRA-SE-117",), "coefficient", _coef(4),
   resume="fret fluvial : ×4")
_P_2029 = [_periode(fin=_d(2029, 6, 29))]      # « engagées avant le 30 juin 2029 »
_COND_VUL = ("opération figurant dans la liste des opérations engagées et "
             "achevées transmise dans le point d'avancement mensuel",)
for _i, _f in (("III", "TRA-EQ-114"), ("IV", "TRA-EQ-117")):
    _b("3-7-3." + _i, "3-7-3 %s" % _i, (_f,), "coefficient",
       _c_vul("3-7-3." + _i), periodes=_P_2029, conditions=_COND_VUL,
       parametres={"type_vehicule": ("vul_neuf", "autre"),
                   "fabrication_eee_listee": "True exigé",
                   "masse_t": "masse du VUL neuf (t)"},
       resume="VUL neuf fabriqué dans l'EEE : ≤ 1,55 t ×3 ; > 1,55 et ≤ 2 t "
              "×5 ; > 2 t ×7")
_b("3-7-3.V", "3-7-3 V", ("TRA-EQ-128",), "coefficient", _coef(4),
   resume="autocar ou autobus électrique : ×4")
_b("3-7-3.VI.neuf", "3-7-3 VI 1° à 7°", ("TRA-EQ-129",), "coefficient",
   _c_3_7_3_vi_neuf, periodes=_P_2029, conditions=_COND_VUL,
   parametres={"categorie": ("camion_porteur", "tracteur_routier",
                             "benne_ordures_menageres"),
               "masse_t": "masse du camion porteur (t)",
               "fabrication_eee_listee": "True exigé"},
   resume="véhicule lourd neuf fabriqué dans l'EEE : ×7 ou ×9 selon la "
          "masse, tracteur ×7, BOM ×4")
_b("3-7-3.VI.retrofit", "3-7-3 VI dernier alinéa", ("TRA-EQ-129",),
   "coefficient", _coef(4), resume="véhicule lourd issu d'un rétrofit : ×4")
_b("3-7-3.VII", "3-7-3 VII", ("TRA-EQ-130",), "coefficient", _coef(2),
   resume="quadricycle électrique neuf : ×2")
_COND_VPE = ("condition du 3° de l'article D. 251-1 du code de l'énergie "
             "(score environnemental) (VIII 1°)",
             "demandeur signataire de la charte, rôle actif et incitatif "
             "conforme (VIII 1°)",
             "non cumulable avec le bonus écologique ni avec les autres "
             "incitations CEE, notamment PRO-INNO-85 (VIII 3°)")
_P_VPE = {"type_vehicule": ("m1_neuf", "autre"),
          "cout_acquisition_ttc_eur": "≤ 47 000 € TTC, batterie incluse",
          "masse_ordre_marche_kg": "< 2 400 kg",
          "menage": ("precaire", "modeste", "autre")}
_CH_VPE = "charte « Coup de pouce Véhicule Particulier Electrique », annexe XIV"
_b("3-7-3.VIII.1", "3-7-3 VIII 1°", ("TRA-EQ-117",), "coefficient",
   _c_3_7_3_viii("3-7-3.VIII.1", 9, 12, 9, False), charte=_CH_VPE,
   conditions=_COND_VPE, parametres=_P_VPE,
   resume="VP neuf M1 : ×9 (précaire), ×12 (modeste non précaire), ×9 "
          "(autres)")
_b("3-7-3.VIII.2", "3-7-3 VIII 2°", ("TRA-EQ-117",), "coefficient",
   _c_3_7_3_viii("3-7-3.VIII.2", 12, 15, 12, True), charte=_CH_VPE,
   conditions=_COND_VPE,
   parametres=dict(_P_VPE, fabrication_et_batterie_eee_listees="True exigé"),
   resume="VP neuf M1, véhicule et batterie produits dans l'EEE : ×12 "
          "(précaire), ×15 (modeste non précaire), ×12 (autres)")
_b("3-7-4", "3-7-4 (abrogé)", ("TRA-SE-114",), "coefficient",
   _c_seuil("3-7-4", "nb_trajets_3_mois", 2, 2,
            texte="au moins deux trajets sur les 3 mois suivant "
                  "l'achèvement"),
   periodes=[_periode(fin=_d(2023, 12, 31), achevement_max=_d(2024, 1, 31))],
   abroge=True, parametres={"nb_trajets_3_mois": ">= 2"},
   charte="charte « Coup de pouce CEE Covoiturage longue distance », "
          "annexe X", resume="covoiturage longue distance : ×2")
_b("3-7-5", "3-7-5 (abrogé)", ("TRA-SE-115",), "coefficient",
   _c_seuil("3-7-5", "nb_trajets_classe_C_3_mois", 9, 2,
            texte="au moins neuf trajets de classe C sur les 3 mois suivant "
                  "l'achèvement"),
   periodes=[_periode(fin=_d(2024, 12, 31), achevement_max=_d(2025, 1, 31))],
   abroge=True, parametres={"nb_trajets_classe_C_3_mois": ">= 9"},
   charte="charte « Coup de pouce CEE Covoiturage courte distance », "
          "annexes XI ou XIII", resume="covoiturage courte distance : ×2")
_b("3-7-6.I", "3-7-6 I", ("IND-UT-137",), "coefficient",
   _c_seuil("3-7-6.I", "temperature_sortie_condenseur_C", 70, 2,
            strict=True, texte="température de sortie de condenseur "
                               "supérieure à 70 °C"),
   parametres={"temperature_sortie_condenseur_C": "> 70"},
   resume="PAC sur chaleur fatale, sortie condenseur > 70 °C : ×2")
_b("3-7-6.II", "3-7-6 II", ("IND-UT-138",), "coefficient", _coef(2),
   resume="conversion de chaleur fatale en électricité ou air comprimé : ×2")
_b("3-7-6.III", "3-7-6 III", ("IND-UT-139",), "coefficient", _coef(2),
   resume="stockage de chaleur fatale : ×2")

_b("4", "4", "*", "coefficient", _c_zni, fiches_exclues=("RES-EC-104",),
   conditions=("action réalisée dans une zone non interconnectée au réseau "
               "métropolitain continental",),
   resume="zones non interconnectées : ×2 (sauf RES-EC-104)")
_b("5", "5", "*", "formule", _c_art5,
   periodes=[_periode(fin=_d(2021, 12, 31), achevement_max=_d(2027, 12, 31))],
   parametres={"releve_D221_20": "True exigé",
               "facteur_initial": "gCO2eq/kWh PCI ou combustible annexe III",
               "facteur_final": "gCO2eq/kWh PCI ou combustible annexe III",
               "part_substitution": "part du volume accompagnée du "
                                    "changement de combustible (0 à 1)"},
   resume="C = 1,75 × (1 + (Finitial − Ffinal)/100) sur la part avec "
          "substitution de combustible")
_b("5-1", "5-1", (OPERATION_SPECIFIQUE,), "formule", _c_art5_1,
   periodes=[_periode(fin=_d(2026, 9, 30), achevement_max=_d(2033, 12, 31)),
             # Arrêté du 12/11/2026 : rien entre le 01/10 et le 14/11/2026.
             _periode(debut=_d(2026, 11, 15), fin=_d(2026, 12, 31),
                      achevement_max=_d(2033, 12, 31))],
   parametres={"depenses_investissement_ht_eur": "€ HT (guide art. 8-15)",
               "valorisation_autre_dispositif_eur_mwhc":
                   "optionnel ; 6,5 €/MWhc au minimum"},
   conditions=("opération spécifique du secteur industriel",
               "preuve d'engagement et du rôle actif et incitatif transmises "
               "au PNCEE au plus tard le 15/10/2026 ; depuis le 31/07/2026, "
               "dans les trente jours suivant l'engagement",
               "remplacement d'un vecteur fossile par un vecteur n'émettant "
               "pas directement de CO2 (sauf production d'électricité ou "
               "d'hydrogène), installation soumise à L. 229-5 du code de "
               "l'environnement, marchandises de l'annexe I du règlement (UE) "
               "2023/956"),
   resume="×2 (×3 du 15/11 au 31/12/2026), plafonné à 65 % × dépenses HT / "
          "valorisation (≥ 6,5 €/MWhc)")
_COND_CPE = ("CPE conforme au II et à l'annexe IX (objectif ≥ 20 %, "
             "garantie ≥ 5 ans, situation de référence contrôlée, plan de "
             "M&V, pénalité ≥ 66 %)",
             "hors contrats de conduite et contrats de maintenance, "
             "exploitation et optimisation des installations de chauffage")
_P_CPE = {"annexe_arrete_22_12_2014": "numéro d'annexe de la fiche",
          "duree_garantie_ans": ">= 5",
          "niveau_economies_E": "fraction garantie, 0,20 à 1"}
_b("6.annexes_2_3", "6 I a) et b), 1er tiret", "standardisees", "formule",
   _c_cpe(False), conditions=_COND_CPE, parametres=_P_CPE,
   resume="CPE, fiches des annexes 2 et 3 de l'arrêté du 22/12/2014 : "
          "1 + 2E (garantie < 10 ans), 1 + 3E (≥ 10 ans)")
_b("6.autres_annexes", "6 I a) et b), 2e tiret", "standardisees", "formule",
   _c_cpe(True), periodes=[_periode(fin=_d(2021, 12, 31))],
   conditions=_COND_CPE, parametres=_P_CPE,
   resume="CPE, fiches des autres annexes : 1 + E (< 10 ans), 1 + 1,1E "
          "(≥ 10 ans)")
_b("6-1", "6-1 (abrogé)", "*", "coefficient", _c_6_1,
   periodes=[_periode(fin=_d(2021, 12, 31), achevement_max=_d(2022, 8, 31))],
   abroge=True,
   parametres={"part_grande_precarite": "fraction (0 à 1) du volume au "
                                        "bénéfice des ménages en grande "
                                        "précarité (art. 3-1)"},
   conditions=("la définition de la « grande précarité énergétique » n'est "
               "plus dans le texte consolidé (l'art. 3-1 ne porte plus que "
               "II bis et II ter)",),
   resume="×2 sur la part au bénéfice des ménages en grande précarité")


#: Bonifications ou dispositions de la source NON codées, et pourquoi.
NON_CODEES = {
    "3-4.III (BAT-TH-113, BAR-TH-166, BAR-TH-150, BAT-TH-140, BAT-TH-141)": (
        "art. 3-4 I les déclare bonifiées (jusqu'au 31/12/2025 ou au "
        "31/08/2025), mais le III consolidé ne garde que les 4° (BAT-TH-157) "
        "et 7° (BAR-TH-165) : leur coefficient n'est plus dans la source."),
    "3-5": ("citée par les art. 3-1 III (« articles 3-5 à 6 »), 3-5-2 II et "
            "les chartes IV-1 et IV-4, mais la consolidation ne contient "
            "aucun texte d'article 3-5."),
    "3-5-1": ("abrogé sans texte conservé ; les chartes IV-2 et IV-3 y "
              "renvoient encore (écrêtement du 2° du IV bis)."),
    "3-2.I": ("pas une bonification : pour la location, la durée de location "
              "remplace la durée de vie dans le calcul de l'art. 3 — relève "
              "du calcul du volume de base de la fiche."),
    "3-1 et annexes I, I bis, I ter": (
        "pas des bonifications : elles fixent la FRACTION du volume "
        "réputée au bénéfice des ménages précaires ou modestes (type de "
        "certificat), par département ; elles ne changent pas le volume."),
    "6 (opérations spécifiques)": (
        "l'art. 6 I vise les opérations standardisées OU spécifiques, mais "
        "ses coefficients ne sont donnés que par annexe de fiche "
        "standardisée : rien pour une opération spécifique."),
    "post-01/04/2026": (
        "bonifications créées ou modifiées par des arrêtés absents de la "
        "source (IND-UT-141, TRA-EQ-133, TRA-EQ-114, TRA-EQ-117, TRA-EQ-128 "
        "depuis le 25/09/2026, BAR-TH-168 ; BAR-TH-171, 172, 101, 143, 148, "
        "162, 174 et 175 jusqu'au 15/11/2026 seulement) : voir "
        "LACUNES_POST_CONSOLIDATION et SourcePerimeeError."),
}


# ---------------------------------------------------------------------------
# Règles de cumul
# ---------------------------------------------------------------------------

#: Articles qui déclarent explicitement leurs bonifications non cumulables
#: avec « celles prévues aux articles 4 à 6-1 » (donc AVEC l'art. 6-1, que
#: l'art. 7 — « articles 3-4 à 6 » — ne couvre pas).
_NON_CUMUL_AVEC_6_1 = {"3-4", "3-5-2", "3-5-3", "3-6-1", "3-6-2", "3-7",
                       "3-7-1", "3-7-2"}


def _num_article(ident):
    return BONIFICATIONS[ident]["article"].split()[0]


def verifier_cumul(identifiants):
    """Cumul de bonifications au regard du texte.

    Lève `CumulInterditError` si le texte interdit la combinaison. Sinon rend
    {'cumulable': None, 'motif': ...} : le texte ne l'interdit pas, mais ne
    dit pas non plus COMMENT combiner (aucune règle de composition n'est
    écrite) — ce module n'en calcule donc aucune.

    Règles codées :
      - art. 7 : « Les bonifications prévues aux articles 3-4 à 6 ne sont
        pas cumulables entre elles » (3-4 à 3-7-6, 4, 5, 5-1, 6) ;
      - art. 3-4 III, 3-5-2 II, 3-5-3 II, 3-6-1 I, 3-6-2 I, 3-7 I, 3-7-1 I,
        3-7-2 I : non cumulables avec « 4 à 6-1 », donc aussi avec 6-1 ;
      - art. 3-7-3 VIII 3° : 1° et 2° non cumulables (déjà couvert par 7).
    """
    ids = list(dict.fromkeys(identifiants))
    for i in ids:
        if i not in BONIFICATIONS:
            raise ValueError("bonification %r inconnue." % (i,))
    for k, a in enumerate(ids):
        for b in ids[k + 1:]:
            na, nb = _num_article(a), _num_article(b)
            if na != "6-1" and nb != "6-1":
                raise CumulInterditError(
                    "%s et %s ne sont pas cumulables : art. 7 (« Les "
                    "bonifications prévues aux articles 3-4 à 6 ne sont pas "
                    "cumulables entre elles »)." % (a, b))
            autre = nb if na == "6-1" else na
            if autre in _NON_CUMUL_AVEC_6_1:
                raise CumulInterditError(
                    "%s et %s ne sont pas cumulables : l'art. %s exclut le "
                    "cumul avec les articles 4 à 6-1." % (a, b, autre))
    if len(ids) < 2:
        return {"cumulable": True, "motif": "une seule bonification."}
    return {"cumulable": None,
            "motif": ("combinaison non interdite par le texte, mais aucune "
                      "règle de composition n'est écrite : non calculée.")}


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def lacune_source(fiche, date_engagement=None):
    """Arrêté(s) manquant(s) pour cette fiche à cette date, ou None."""
    code = normaliser_code(fiche)
    jour = normaliser_date(date_engagement)
    comblee = LACUNES_COMBLEES.get(code)
    if (jour > DATE_CONSOLIDATION and code in LACUNES_POST_CONSOLIDATION
            and not (comblee and jour >= comblee)):
        return LACUNES_POST_CONSOLIDATION[code]
    debut, arretes = LACUNES_TARDIVES.get(code, (None, None))
    if debut and jour >= debut:
        return arretes
    return None


def _lever_si_lacune(code, jour):
    manque = lacune_source(code, jour)
    if manque:
        raise SourcePerimeeError(
            "%s engagée le %s : les bonifications de cette fiche ont été "
            "créées ou modifiées par l'%s, POSTÉRIEUR à la source consolidée "
            "au %s. Aucun coefficient n'est présumé : intégrer ce texte "
            "avant de calculer." % (code, _fr(jour), manque,
                                    _fr(DATE_CONSOLIDATION)))


def _fiche_concernee(b, code):
    if code in b["fiches_exclues"]:
        return False
    if b["fiches"] == "*":
        return True
    if b["fiches"] == "standardisees":
        return code != OPERATION_SPECIFIQUE
    return code in b["fiches"]


def _periode_du_jour(b, jour):
    for per in b["periodes"]:
        debut = per["debut"] or ENTREE_EN_VIGUEUR
        if debut <= jour and (per["fin"] is None or jour <= per["fin"]):
            return per
    return None


def _texte_periodes(b):
    return " ou ".join(
        "du %s au %s" % (_fr(p["debut"]) if p["debut"] else
                         "(début non daté ; au plus tôt %s)"
                         % _fr(ENTREE_EN_VIGUEUR),
                         _fr(p["fin"]) if p["fin"] else "(sans fin écrite)")
        for p in b["periodes"])


def bonifications_possibles(fiche, date_engagement=None):
    """Identifiants des bonifications dont la fiche et la date d'engagement
    correspondent (rien n'est calculé, aucune condition n'est vérifiée).

    Lève `SourcePerimeeError` pour une fiche de `LACUNES_POST_CONSOLIDATION`
    engagée après le 01/04/2026 : la liste serait incomplète sans le dire.
    Une contribution à un programme (code « PRO-... ») rend [] : art. 3-3,
    « Les pondérations prévues aux articles 3-4 à 6 ne s'appliquent pas aux
    contributions aux programmes ».
    """
    code = normaliser_code(fiche)
    jour = normaliser_date(date_engagement)
    if code.startswith("PRO-"):
        return []
    _lever_si_lacune(code, jour)
    return [i for i, b in BONIFICATIONS.items()
            if _fiche_concernee(b, code) and _periode_du_jour(b, jour)]


def appliquer_bonification(identifiant, fiche, kwh_cumac_base,
                           date_engagement=None, **parametres):
    """Volume bonifié d'UNE bonification.

    Paramètres communs optionnels : `date_achevement` (vérifiée si fournie
    contre la limite d'achèvement du texte ; exigée quand le texte en fait
    une condition de rattachement), `date_prise_effet_charte` (si fournie,
    la date d'engagement doit lui être strictement postérieure).

    Rend {kWh_cumac_bonifie, kWh_cumac_base, coefficient, montant_forfaitaire,
    identifiant, article, nature, debut_etabli, notes}. ValueError si la
    bonification est inconnue, la fiche non concernée, la date hors période,
    un paramètre manquant ou hors du texte.
    """
    if identifiant not in BONIFICATIONS:
        raise ValueError("bonification %r inconnue. Codées : %s. Non codées : "
                         "%s." % (identifiant, ", ".join(BONIFICATIONS),
                                  ", ".join(NON_CODEES)))
    b = BONIFICATIONS[identifiant]
    code = normaliser_code(fiche)
    jour = normaliser_date(date_engagement)
    if code.startswith("PRO-"):
        raise ValueError("%s : contribution à un programme, les pondérations "
                         "des articles 3-4 à 6 ne s'appliquent pas (art. 3-3)."
                         % code)
    _lever_si_lacune(code, jour)
    if not _fiche_concernee(b, code):
        raise ValueError("bonification %s (art. %s) : la fiche %s n'est pas "
                         "concernée (fiches : %s%s)." % (
                             identifiant, b["article"], code,
                             b["fiches"] if isinstance(b["fiches"], str)
                             else ", ".join(b["fiches"]),
                             "" if not b["fiches_exclues"] else
                             ", sauf " + ", ".join(b["fiches_exclues"])))
    try:
        base = float(kwh_cumac_base)
    except (TypeError, ValueError):
        raise ValueError("kwh_cumac_base = %r n'est pas un nombre."
                         % (kwh_cumac_base,)) from None
    if not math.isfinite(base) or base < 0:
        raise ValueError("kwh_cumac_base = %r doit être un nombre fini >= 0."
                         % (kwh_cumac_base,))

    admis = set(b["parametres"]) | {"date_achevement",
                                    "date_prise_effet_charte"}
    inconnus = set(parametres) - admis
    if inconnus:
        raise ValueError("bonification %s : paramètre(s) %s inconnu(s). "
                         "Admis : %s." % (identifiant,
                                          ", ".join(sorted(inconnus)),
                                          ", ".join(sorted(admis))))

    per = _periode_du_jour(b, jour)
    if per is None:
        raise ValueError("bonification %s (art. %s) : opération engagée le %s "
                         "hors période ; le texte couvre les opérations "
                         "engagées %s." % (identifiant, b["article"], _fr(jour),
                                           _texte_periodes(b)))
    notes = []
    ach = parametres.get("date_achevement")
    ach_max = per["achevement_max"]
    for engagee_max, limite in per["achevement_max_si"]:
        if jour <= engagee_max:
            ach_max = limite
    if ach is None:
        if per["achevement_requis"]:
            raise ValueError("bonification %s : date_achevement requise pour "
                             "une opération engagée le %s (achèvement exigé "
                             "entre le %s et le %s)." % (
                                 identifiant, _fr(jour),
                                 _fr(per["achevement_min"]), _fr(ach_max)))
        if ach_max:
            notes.append("condition d'achèvement NON VÉRIFIÉE : achevée au "
                         "plus tard le %s." % _fr(ach_max))
    else:
        a = normaliser_date(ach)
        if a < jour:
            raise ValueError("date_achevement %s antérieure à l'engagement %s."
                             % (_fr(a), _fr(jour)))
        if ach_max and a > ach_max:
            raise ValueError("bonification %s : achevée le %s, après la "
                             "limite du %s." % (identifiant, _fr(a),
                                                _fr(ach_max)))
        if per["achevement_min"] and a < per["achevement_min"]:
            raise ValueError("bonification %s : pour cette période "
                             "d'engagement, l'achèvement doit intervenir à "
                             "partir du %s (reçu %s)." % (
                                 identifiant, _fr(per["achevement_min"]),
                                 _fr(a)))
    charte = parametres.get("date_prise_effet_charte")
    if charte is not None:
        if b["charte"] is None:
            raise ValueError("bonification %s : aucune charte en jeu, "
                             "date_prise_effet_charte sans objet."
                             % identifiant)
        c = normaliser_date(charte)
        if jour <= c:
            raise ValueError("bonification %s : engagement le %s, non "
                             "postérieur à la prise d'effet de la charte le "
                             "%s." % (identifiant, _fr(jour), _fr(c)))
    elif b["charte"]:
        notes.append("date de prise d'effet de la charte NON VÉRIFIÉE (%s)."
                     % b["charte"])

    kwh, coef, montant, n = b["calcul"](base, code, jour, parametres)
    notes.extend(n)
    notes.extend("condition NON VÉRIFIÉE : " + c for c in b["conditions"])

    debut_etabli = per["debut"] is not None
    if not debut_etabli:
        msg = ("bonification %s (art. %s) : le texte consolidé au %s ne date "
               "pas son début ; valeur du texte consolidé, qu'une version "
               "antérieure de l'article a pu fixer autrement." % (
                   identifiant, b["article"], _fr(DATE_CONSOLIDATION)))
        notes.append(msg)
        warnings.warn(msg, DebutNonEtabliWarning, stacklevel=2)
    if per["debut"] and per["debut"] > DATE_CONSOLIDATION:
        notes.append("texte en vigueur depuis le %s, relu le 10/12/2026 : une "
                     "modification ultérieure reste possible."
                     % _fr(per["debut"]))
    elif jour > DATE_CONSOLIDATION:
        notes.append("engagement postérieur à la source consolidée au %s : "
                     "une modification ultérieure de l'article reste "
                     "possible." % _fr(DATE_CONSOLIDATION))
    return {
        "kWh_cumac_bonifie": kwh,
        "kWh_cumac_base": base,
        "coefficient": coef,
        "montant_forfaitaire": montant,
        "identifiant": identifiant,
        "article": "arrêté du 29/12/2014, art. " + b["article"],
        "nature": b["nature"],
        "debut_etabli": debut_etabli,
        "notes": notes,
    }
