"""Période de validité réglementaire des fiches CEE.

UNE FICHE CEE A UNE DATE DE DÉBUT ET, SOUVENT, UNE DATE DE FIN
----------------------------------------------------------------
Une fiche d'opération standardisée ne s'applique qu'aux opérations
ENGAGÉES pendant sa période de validité. La date qui fait foi est la date
d'engagement de l'opération : acceptation du devis ou signature du bon de
commande. Hors de cette période, l'opération ne donne droit à AUCUN
certificat, et un calcul qui rendrait quand même un volume produirait un
montant plausible et faux.

`catalogue_fiches.json` porte, pour chacune des 276 fiches publiées depuis
le 1er janvier 2015 (en vigueur et abrogées) :
  - `date_debut` : premier jour d'engagement couvert ;
  - `date_fin`   : dernier jour d'engagement couvert (INCLUS), ou `None`
                   quand aucune fin n'est connue : la fiche vaut sans limite ;
  - `versions`   : chaque version et sa propre période.
Il est généré depuis les sources officielles par
`tools/cee/generer_catalogue_fiches.py`, qui documente ses sources et ce
qu'il ne sait pas faire. Le régénérer après chaque nouvel arrêté.

Les fiches des périodes 1 et 2 (arrêtés du 19/06/2006 au 21/02/2014,
numérotation à deux chiffres « BAR-EN-01 ») ne sont connues que par une
règle : l'arrêté du 22/12/2014 (art. 5-II) les abroge à compter du
01/01/2015.
"""

import datetime as dt
import json
import os
import re
import warnings

_CHEMIN = os.path.join(os.path.dirname(__file__), "catalogue_fiches.json")
_CATALOGUE = None

RE_CODE_ANCIEN = re.compile(r"^[A-Z]+-[A-Z]+-\d{2}$")


class FicheNonApplicableWarning(UserWarning):
    """La fiche ne couvre pas une opération engagée à la date donnée."""


class VersionFicheWarning(UserWarning):
    """Les coefficients codés ne sont pas ceux de la version en vigueur, ou
    les sources officielles se contredisent sur la version en vigueur."""


def catalogue():
    """Le catalogue complet (dict chargé une fois depuis le JSON livré)."""
    global _CATALOGUE
    if _CATALOGUE is None:
        with open(_CHEMIN, encoding="utf-8") as f:
            _CATALOGUE = json.load(f)
    return _CATALOGUE


def normaliser_code(fiche):
    """« ind_ut_134 », « IND UT 134 » -> « IND-UT-134 »."""
    if fiche is None:
        return None
    code = str(fiche).strip().upper().replace("_", "-").replace(" ", "-")
    return re.sub(r"-+", "-", code)


def normaliser_date(date_engagement=None):
    """Date d'engagement -> `datetime.date`. None -> date du jour (date de
    la simulation). Accepte date, datetime, « AAAA-MM-JJ », « JJ/MM/AAAA »."""
    if date_engagement is None:
        return dt.date.today()
    if isinstance(date_engagement, dt.datetime):
        return date_engagement.date()
    if isinstance(date_engagement, dt.date):
        return date_engagement
    texte = str(date_engagement).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(texte, fmt).date()
        except ValueError:
            pass
    raise ValueError(
        "date d'engagement %r illisible. Formats admis : date, datetime, "
        "'AAAA-MM-JJ', 'JJ/MM/AAAA'." % (date_engagement,))


def _d(iso):
    return dt.datetime.strptime(iso, "%Y-%m-%d").date() if iso else None


def _fr(d):
    return d.strftime("%d/%m/%Y") if d else "—"


def version_en_vigueur(fiche, date_engagement=None):
    """Version de la fiche applicable à la date, ou None."""
    info = catalogue()["fiches"].get(normaliser_code(fiche))
    if info is None:
        return None
    jour = normaliser_date(date_engagement)
    for v in info["versions"]:
        debut, fin = _d(v["debut"]), _d(v["fin"])
        if debut and jour >= debut and (fin is None or jour <= fin):
            return v["version"]
    return None


def validite_fiche(fiche, date_engagement=None):
    """Applicabilité d'une fiche à une date d'engagement.

    Rend un dict dont `applicable` vaut True, False, ou None quand elle ne
    peut pas être établie (fin tronquée dans la source officielle, fiche
    hors catalogue). `statut` nomme le cas, `message` l'explique.
    """
    code = normaliser_code(fiche)
    jour = normaliser_date(date_engagement)
    cat = catalogue()
    info = cat["fiches"].get(code)
    res = {"fiche": code, "date_engagement": jour.isoformat(), "titre": None,
           "date_debut": None, "date_fin": None, "version_en_vigueur": None,
           "notes": []}

    if info is None:
        if RE_CODE_ANCIEN.match(code or ""):
            p = cat["_meta"]["periodes_1_2"]
            debut, fin = _d(p["date_debut"]), _d(p["date_fin"])
            ok = debut <= jour <= fin
            res.update(date_debut=p["date_debut"], date_fin=p["date_fin"],
                       applicable=ok,
                       statut="applicable" if ok else "abrogee",
                       message=("fiche %s des périodes 1-2 : %s. %s"
                                % (code, "applicable" if ok else
                                   "plus applicable au %s" % _fr(jour),
                                   p["source"])))
            return res
        res.update(applicable=None, statut="hors_catalogue",
                   message=("fiche %s absente du catalogue officiel des "
                            "fiches depuis 2015 : applicabilité NON ÉTABLIE."
                            % code))
        return res

    debut, fin = _d(info["date_debut"]), _d(info["date_fin"])
    res.update(titre=info["titre"], date_debut=info["date_debut"],
               date_fin=info["date_fin"], notes=list(info["notes"]),
               source_fin=info["source_fin"],
               version_en_vigueur=version_en_vigueur(code, jour))
    nom = "%s (%s)" % (code, info["titre"])

    if debut and jour < debut:
        res.update(applicable=False, statut="pas_encore_applicable",
                   message=("la fiche %s n'est pas encore applicable au %s : "
                            "elle couvre les opérations engagées à partir du "
                            "%s." % (nom, _fr(jour), _fr(debut))))
    elif fin and jour > fin:
        res.update(applicable=False, statut="abrogee",
                   message=("la fiche %s n'est plus applicable au %s : elle "
                            "couvre les opérations engagées jusqu'au %s inclus "
                            "(%s)." % (nom, _fr(jour), _fr(fin),
                                        info["source_fin"])))
    elif info["date_fin_inconnue"]:
        derniere = info["versions"][-1]
        res.update(applicable=None, statut="fin_inconnue",
                   message=("applicabilité de la fiche %s au %s NON ÉTABLIE : "
                            "%s." % (nom, _fr(jour), info["source_fin"])))
        if derniere["debut"] and jour < _d(derniere["debut"]):
            res.update(applicable=True, statut="applicable", message=None)
    elif res["version_en_vigueur"] is None:
        res.update(applicable=False, statut="interrompue",
                   message=("la fiche %s n'est pas applicable au %s : aucune "
                            "version n'était en vigueur à cette date (fiche "
                            "interrompue entre deux versions)." % (nom, _fr(jour))))
    else:
        res.update(applicable=True, statut="applicable", message=None)
    return res


def fiches_applicables(date_engagement=None, secteur=None):
    """Codes des fiches applicables à la date (triés), éventuellement
    filtrés par secteur (« Industrie », « Résidentiel », ...)."""
    jour = normaliser_date(date_engagement)
    return sorted(
        code for code, info in catalogue()["fiches"].items()
        if (secteur is None or info["secteur"] == secteur)
        and validite_fiche(code, jour)["applicable"] is True)


def alerter(validite, stacklevel=3):
    """Émet l'alerte d'une fiche non applicable (ou non établie)."""
    if validite["applicable"] is not True:
        warnings.warn(validite["message"] + " Résultat forcé à 0 MWh cumac.",
                      FicheNonApplicableWarning, stacklevel=stacklevel)
