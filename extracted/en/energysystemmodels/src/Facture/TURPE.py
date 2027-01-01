import copy
import logging
from datetime import date, timedelta
import json
import os
import warnings
from dateutil.parser import parse
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np  # nécessaire pour cos, sin, deg2rad
from Facture.df_utils import add_row, build_section_df, format_number, set_display_options

logger = logging.getLogger(__name__)


def _trace(*morceaux):
    """Trace de calcul (niveau DEBUG), à la place des anciens print()."""
    if logger.isEnabledFor(logging.DEBUG):
        logger.debug(" ".join(str(m) for m in morceaux))

current_directory = os.path.dirname(os.path.abspath(__file__))
coefficients_file_path = os.path.join(current_directory, 'coefficients_elec.json')
#print("coefficients_file_path =",coefficients_file_path )


class GrilleTURPEIntrouvableError(LookupError):
    """Aucune grille de ``coefficients_elec.json`` ne couvre toute la période facturée.

    Levée par :meth:`TurpeCalculator.calculate_turpe` à la place de l'ancien
    ``AttributeError: 'NoneType' object has no attribute 'get'`` (corrigé le
    28/09/2026). Le message liste les grilles disponibles pour la combinaison
    domaine de tension / version d'utilisation / cadre contractuel et, pour une
    facture à cheval sur deux grilles, la date à laquelle la découper.

    Depuis le 26/10/2026, une facture BT > 36 kVA à cheval sur deux grilles est
    découpée à la date d'effet de la nouvelle (kWh au prorata des jours, comme
    le fournisseur) : voir ``TurpeCalculator._segments_tarifaires``. Les autres
    domaines lèvent toujours cette erreur.
    """


class GrilleTURPEAmbigueError(LookupError):
    """Plusieurs grilles couvrent la période et entrent en vigueur le même jour.

    Quand des grilles se chevauchent, la plus récente (``start_date`` la plus
    tardive) l'emporte : une décision tarifaire remplace la précédente à sa
    date d'effet. Deux grilles de même date d'effet ne peuvent pas être
    départagées : on refuse plutôt que de prendre la première du fichier.
    """


#: Tarifs NORMAUX de l'accise sur l'électricité (€/MWh), majoration ZNI comprise
#: (article L312-37-1 du CIBS, à compter du 01/08/2025), par catégorie fiscale.
#: Source : DGFiP, tableau « Accise sur l'électricité » (codes E01 à E31, tarifs
#: normaux, article L312-37 du CIBS), https://www.impots.gouv.fr/sites/default/files/
#: media/1_metier/2_professionnel/mrrpr/table_accise_electricite_2026.pdf, relu le
#: 09/12/2026. Révision chaque 1er février : aucun tarif publié après le 31/01/2027.
ACCISE_SOURCE = ("DGFiP, tableau « Accise sur l'électricité » 2026 (impots.gouv.fr) : tarifs "
                 "normaux art. L312-37 du CIBS, majoration ZNI L312-37-1 comprise ; tarifs réduits "
                 "art. L312-65 et suivants")
ACCISE_TARIFS_NORMAUX = [
    # (début, fin, {catégorie: €/MWh})
    ("2024-02-01", "2025-01-31", {"ménages et assimilés": 21.00, "PME": 20.50, "haute puissance": 20.50}),
    ("2025-02-01", "2025-07-31", {"ménages et assimilés": 33.70, "PME": 26.23, "haute puissance": 22.50}),
    ("2025-08-01", "2026-01-31", {"ménages et assimilés": 29.98, "PME": 25.79, "haute puissance": 25.79}),
    ("2026-02-01", "2026-07-31", {"ménages et assimilés": 30.85, "PME": 26.58, "haute puissance": 26.58}),
    ("2026-08-01", "2027-01-31", {"ménages et assimilés": 30.62, "PME": 26.35, "haute puissance": 26.35}),
]
#: Les grilles TURPE 7 (à partir du 01/08/2025) ne portent que 0,0005 EUR/kWh, taux réduit
#: électro-intensif recopié de l'époque du bouclier : appliqué par défaut, il sous-estimait
#: l'accise d'un site au taux normal d'un facteur ~50 (constaté le 09/12/2026 sur une facture
#: HTA de 31,7 GWh : 15 866 €). Pour une facture qui finit à partir de cette date, le taux non
#: saisi est donc le tarif NORMAL de la table ci-dessus ; un site au taux réduit (certificat)
#: saisit input_Tarif(c_euro_kwh_CSPE_TICFE=0.0005). Avant : comportement historique.
ACCISE_TABLE_DEPUIS = "2025-08-01"


def categorie_accise(domaine_tension):
    """Catégorie fiscale par défaut : BT ≤ 36 kVA → « ménages et assimilés », sinon « PME ».
    Depuis le 01/08/2025, PME et haute puissance ont le même tarif normal (tableau DGFiP) :
    le seuil de 250 kVA ne change pas le montant sur cette période."""
    d = str(domaine_tension or "").replace(" ", "")
    return "ménages et assimilés" if ("<36" in d or "≤36" in d or "<=36" in d) else "PME"


#: Tarifs RÉDUITS de l'accise sur l'électricité (€/MWh), même tableau DGFiP (section
#: « Tarifs réduits », articles L312-65 et L312-71 / L312-72 du CIBS ; condition
#: d'intensité énergétique en valeur ajoutée). Option ``input_Contrat(tarif_reduit_accise=...)``.
#: Les profils « électro-sensible » (E24) et « grand consommateur » (E23) n'existent qu'à
#: compter du 1er janvier 2026 ; avant, les tarifs réduits industriels (E08 à E14) valaient
#: tous 0,50 €/MWh.
ACCISE_TARIFS_REDUITS = {
    "électro-intensif": [          # intensité énergétique ≥ 6,75 %
        ("2024-02-01", "2025-12-31", 0.50, "E08, L312-65 / L312-71"),
        ("2026-01-01", "2027-01-31", 0.50, "E25, L312-65 / L312-71"),
    ],
    "concurrence internationale": [  # secteurs exposés, intensité ≥ 0,5 %
        ("2024-02-01", "2025-12-31", 0.50, "E11 à E13, L312-65 / L312-72"),
        ("2026-01-01", "2027-01-31", 0.50, "E30, L312-65 / L312-72"),
    ],
    "électro-sensible": [          # intensité énergétique ≥ 2,25 %
        ("2026-01-01", "2027-01-31", 3.00, "E24, L312-65 / L312-71"),
    ],
    "grand consommateur": [        # activités grandes consommatrices, intensité ≥ 0,5 %
        ("2026-01-01", "2027-01-31", 5.50, "E23, L312-65 / L312-71"),
    ],
}
_ALIAS_ACCISE_REDUIT = {
    "electro-intensif": "électro-intensif", "electro_intensif": "électro-intensif",
    "hyper-electro-intensif": "électro-intensif", "hyper électro-intensif": "électro-intensif",
    "exposé à la concurrence internationale": "concurrence internationale",
    "electro-sensible": "électro-sensible", "electro_sensible": "électro-sensible",
    "grand consommateur d'électricité": "grand consommateur",
    "grand_consommateur": "grand consommateur",
}


def profil_accise_reduit(profil):
    """Nom canonique d'un profil de tarif réduit (ValueError si inconnu)."""
    cle = str(profil).strip().lower()
    cle = _ALIAS_ACCISE_REDUIT.get(cle, cle)
    if cle not in ACCISE_TARIFS_REDUITS:
        raise ValueError("tarif_reduit_accise %r inconnu : %s." % (
            profil, ", ".join(sorted(ACCISE_TARIFS_REDUITS))))
    return cle


ACCISE_PROLONGE = " (dernier tarif publié prolongé, non officiel)"


def _prorata_accise(debut, fin, periodes, quoi):
    """Taux moyen (EUR/kWh) au prorata des jours ; periodes = [(début, fin, €/MWh, libellé)]."""
    from datetime import date as _d, timedelta as _td
    def _p(x):
        return x if isinstance(x, _d) else parse(str(x)).date()
    debut, fin = _p(debut), _p(fin)
    total, jours, morceaux = 0.0, 0, []
    for d0, d1, taux, lib in periodes:
        a, b = max(debut, _p(d0)), min(fin, _p(d1))
        if a > b:
            continue
        n = (b - a).days + 1
        total += n * taux
        jours += n
        morceaux.append((a, b, taux, lib))
    # Au-delà du dernier tarif publié (révision du 1er février non encore publiée) : le
    # dernier tarif est PROLONGÉ, avec AcciseNonVerifieeWarning et la mention
    # ACCISE_PROLONGE dans le libellé (colonne Source de .df). Un taux saisi l'emporte.
    d_last, t_last, lib_last = _p(periodes[-1][1]), periodes[-1][2], periodes[-1][3]
    if fin > d_last:
        a = max(debut, d_last + _td(days=1))
        n = (fin - a).days + 1
        total += n * t_last
        jours += n
        morceaux.append((a, fin, t_last, lib_last + ACCISE_PROLONGE))
        warnings.warn(
            "Accise électricité : aucun tarif {} publié après le {} ; le dernier tarif "
            "({:.2f} €/MWh) est prolongé du {} au {} (hypothèse, non officiel). Saisissez le "
            "taux de la facture dès qu'il est connu : input_Tarif(c_euro_kwh_CSPE_TICFE=...).".format(
                quoi, d_last, t_last, a, fin),
            AcciseNonVerifieeWarning, stacklevel=5)
    if jours != (fin - debut).days + 1:
        couvert = ", ".join("{} au {}".format(p[0], p[1]) for p in periodes)
        raise ValueError(
            "Accise électricité : aucun tarif {} publié pour toute la période {} au {} "
            "(tableau DGFiP : {}). Saisissez le taux de la facture : "
            "input_Tarif(c_euro_kwh_CSPE_TICFE=...).".format(quoi, debut, fin, couvert))
    return total / jours / 1000.0, morceaux


def accise_normale_EUR_kWh(debut, fin, categorie):
    """Taux d'accise NORMAL moyen (EUR/kWh) sur [debut, fin], au prorata des jours de chaque
    tarif (consommation supposée uniforme sur la période)."""
    return _prorata_accise(debut, fin, [(d0, d1, t[categorie], categorie)
                                        for d0, d1, t in ACCISE_TARIFS_NORMAUX],
                           "normal « %s »" % categorie)


def accise_reduite_EUR_kWh(debut, fin, profil):
    """Taux d'accise RÉDUIT moyen (EUR/kWh) du profil sur [debut, fin], au prorata des jours."""
    profil = profil_accise_reduit(profil)
    return _prorata_accise(debut, fin, ACCISE_TARIFS_REDUITS[profil],
                           "réduit « %s »" % profil)


class AcciseNonVerifieeWarning(UserWarning):
    """L'accise sur l'électricité est prise dans la grille TURPE, non saisie.

    Les taux ``c_euro_kwh_CSPE_TICFE`` de ``coefficients_elec.json`` ne sont
    pas sourcés et se contredisent d'une grille à l'autre pour une même période
    (0,0005 / 0,0225 / 0,0337 EUR/kWh en 2025). L'accise dépend de la catégorie
    fiscale du site (ménages et assimilés, PME, haute puissance), pas de la
    grille TURPE : saisissez le taux de la facture dans
    ``input_Tarif(c_euro_kwh_CSPE_TICFE=...)``.
    """


#: Tarifs normaux d'accise sur l'électricité au 1er février 2025, cités dans le
#: message d'avertissement (non appliqués automatiquement : la catégorie fiscale
#: du site n'est pas une donnée du contrat). Source : impots.gouv.fr, « Accise
#: sur les gaz naturels et l'électricité : informations sur les nouveaux tarifs
#: applicables en 2025 » — 33,70 EUR/MWh (ménages et assimilés), 26,23 EUR/MWh
#: (PME), 22,50 EUR/MWh (haute puissance).
ACCISE_ELEC_TARIFS_NORMAUX_2025_02 = {
    "menages_et_assimiles": 0.03370,
    "PME": 0.02623,
    "haute_puissance": 0.02250,
}

#: Taux de la CTA sur la part fixe d'acheminement des réseaux de DISTRIBUTION,
#: par date d'effet. Le taux suit la date, pas la grille TURPE : il a changé au
#: 01/02/2026 en cours de grille. Sources : arrêté du 28 janvier 2026 modifiant
#: l'arrêté du 20 juillet 2021 (21,93 % -> 15 %) ; CRE, communiqué de presse du
#: 20 janvier 2026 sur les TRVE au 01/02/2026. Avant la première date, le taux
#: de la grille (``coef_CTA``) s'applique.
TAUX_CTA_DISTRIBUTION = [
    (date(2021, 8, 1), 0.2193),
    (date(2026, 2, 1), 0.15),
]

#: Longueur moyenne d'un mois (365,25 / 12) : une période facturée « au mois »
#: est reconnue à ±3 jours près d'un nombre entier de mois.
JOURS_PAR_MOIS = 365.25 / 12

#: Domaines où le découpage d'une facture entre deux grilles est établi par une
#: facture réelle (BT > 36 kVA, août 2026). Ailleurs : refus explicite.
DOMAINES_DECOUPAGE_ENTRE_GRILLES = ("BT > 36 kVA",)

#: Facturation des composantes fixes (gestion, comptage, soutirage fixe, CACS),
#: propre au FOURNISSEUR, pas au domaine de tension — deux factures BT > 36 kVA
#: CU le montrent : l'une (mai 2018) les facture au jour (« 30 c.j x 48,76
#: c€/c.j »), l'autre (août 2026) au mois (« du 1 août au 31 août (1 mois) »).
#: ``input_Facture(facturation_fixe=...)`` : "jour", "mois", ou None = règle
#: historique (CG et CC au douzième de 28 à 31 jours, le reste au jour).
FACTURATIONS_FIXES = (None, "jour", "mois")
TOLERANCE_MOIS_JOURS = 3


#: Énergie réactive soutirée en HTA (CER) : (début, fin, tg φ max, EUR/kvarh). Pointe et heures
#: pleines de saison haute seulement : gratuit jusqu'à tg φ max, facturé au-delà.
#: Source : CRE, délibération n° 2025-78 du 13 mars 2025 (TURPE 7 HTA-BT), § 5.2.1.15 p. 165,
#: grille au 01/08/2025, relue le 23/12/2026. Au 1er août suivant le prix est multiplié par le
#: coefficient Y_N (§ 5.2.2 p. 167), non détenu : hors de ces dates, le calcul est refusé.
CER_SOUTIRAGE_HTA = [
    (date(2025, 8, 1), date(2026, 7, 31), 0.4, 0.0244),
]
#: TURPE 7 : plus de CER au soutirage en BT (même délibération, p. 127 ; le tableau de la
#: p. 165 n'a qu'une ligne, HTA).
CER_BT_SUPPRIMEE_DEPUIS = date(2025, 8, 1)


class CERNonCalculableError(ValueError):
    """Énergie réactive saisie, mais aucun prix de CER sourcé pour ce domaine et ces dates."""


class PuissancesDecroissantesWarning(UserWarning):
    """Puissances souscrites décroissantes : contrat contraire à la règle P(i+1) ≥ P(i).

    Pointe ≤ HPH ≤ HCH ≤ HPB ≤ HCB (CRE, délibération n° 2025-78 : HTA p. 150,
    BT > 36 kVA p. 154). La formule CS = b1·P1 + Σ bi·(Pi − Pi−1) reçoit alors un
    terme négatif : la part fixe calculée est trop basse.
    """


def taux_CTA(jour, coeff):
    """Taux de CTA distribution en vigueur le ``jour`` (taux de la grille avant 2021-08-01)."""
    taux = coeff.get("coef_CTA")
    for debut, valeur in TAUX_CTA_DISTRIBUTION:
        if jour >= debut:
            taux = valeur
    return taux




class input_Facture:
    def __init__(self, start,end,depassement_PS_pointe=0, depassement_PS_HPH=0, depassement_PS_HCH=0, depassement_PS_HPB=0, depassement_PS_HCB=0, heures_depassement=0,kWh_pointe=0,kWh_HPH=0,
        kWh_HCH=0,    kWh_HPB=0,        kWh_HCB=0, facturation_fixe=None, kvarh_pointe_HPH=0):
        """``facturation_fixe`` : "jour", "mois" ou None (règle historique) — voir
        ``FACTURATIONS_FIXES``. C'est une pratique du fournisseur : certains
        facturent les composantes fixes au jour, d'autres au mois.

        ``kvarh_pointe_HPH`` : énergie réactive soutirée pendant la pointe et les
        heures pleines de saison haute (HTA), franchise non déduite — voir
        ``TurpeCalculator.calculate_euro_CER``."""

        # Si start n'est pas déjà un objet date, le convertir en date
        if not isinstance(start, date):
            start = parse(start).date()

        # Si end n'est pas déjà un objet date, le convertir en date
        if not isinstance(end, date):
            end = parse(end).date()

        self.start = start
        self.end = end


        self.depassement_PS_pointe = depassement_PS_pointe
        self.depassement_PS_HPH = depassement_PS_HPH
        self.depassement_PS_HCH = depassement_PS_HCH
        self.depassement_PS_HPB = depassement_PS_HPB
        self.depassement_PS_HCB = depassement_PS_HCB
        self.heures_depassement = heures_depassement
        self.kWh_pointe=kWh_pointe
        self.kWh_HPH=kWh_HPH
        self.kWh_HCH=kWh_HCH
        self.kWh_HPB=kWh_HPB
        self.kWh_HCB=kWh_HCB
        self.facturation_fixe = facturation_fixe
        self.kvarh_pointe_HPH = kvarh_pointe_HPH

class input_Tarif:
    def __init__(self, 
                 c_euro_kWh_pointe=0.0, 
                 c_euro_kWh_HPB=0.0, 
                 c_euro_kWh_HCB=0.0, 
                 c_euro_kWh_HPH=0.0, 
                 c_euro_kWh_HCH=0.0, 
                 c_euro_kwh_CSPE_TICFE=None, 
                 c_euro_kWh_certif_capacite_pointe=0.0, 
                 c_euro_kWh_certif_capacite_HPH=0.0, 
                 c_euro_kWh_certif_capacite_HCH=0.0, 
                 c_euro_kWh_certif_capacite_HPB=0.0, 
                 c_euro_kWh_certif_capacite_HCB=0.0, 
                 c_euro_kWh_ENR=0.0, 
                 c_euro_kWh_ARENH=0.0):
        self.c_euro_kWh_pointe = c_euro_kWh_pointe
        self.c_euro_kWh_HPB = c_euro_kWh_HPB
        self.c_euro_kWh_HCB = c_euro_kWh_HCB
        self.c_euro_kWh_HPH = c_euro_kWh_HPH
        self.c_euro_kWh_HCH = c_euro_kWh_HCH
        # Accise sur l'électricité (€/kWh). None : tarif normal officiel (DGFiP) aux dates de
        # la facture, ou tarif réduit si input_Contrat(tarif_reduit_accise=...) ; au-delà du
        # dernier tarif publié (31/01/2027), celui-ci est prolongé avec un avertissement et la
        # mention « non officiel » dans .df. Un nombre impose le taux et
        # l'emporte sur tout : celui de la facture, 0.0 si exonéré, ou une hypothèse au-delà
        # des tarifs publiés (ex. 0.02635). Factures finies avant le 01/08/2025 : taux de la
        # grille si None (avec AcciseNonVerifieeWarning).
        self.c_euro_kwh_CSPE_TICFE = c_euro_kwh_CSPE_TICFE
        self.c_euro_kWh_certif_capacite_pointe=c_euro_kWh_certif_capacite_pointe
        self.c_euro_kWh_certif_capacite_HPH=c_euro_kWh_certif_capacite_HPH
        self.c_euro_kWh_certif_capacite_HCH=c_euro_kWh_certif_capacite_HCH
        self.c_euro_kWh_certif_capacite_HPB=c_euro_kWh_certif_capacite_HPB
        self.c_euro_kWh_certif_capacite_HCB=c_euro_kWh_certif_capacite_HCB
        self.c_euro_kWh_ENR = c_euro_kWh_ENR
        self.c_euro_kWh_ARENH = c_euro_kWh_ARENH


class input_Contrat:
    def __init__(self, depassement_PS_pointe=None, domaine_tension=None, heures_depassement=None, PS_pointe=None, PS_HPH=None, PS_HCH=None, PS_HPB=None, PS_HCB=None, version_utilisation=None,pourcentage_ENR=None,abonnement_annuel=0,cadre_contractuel="contrat unique",nb_cellules_secours=0,km_secours_aerien=0,km_secours_souterrain=0,hausse_PS_kW=0,tarif_reduit_accise=None):
        self.domaine_tension = domaine_tension
        self.PS_pointe = PS_pointe
        self.PS_HPH = PS_HPH
        self.PS_HCH = PS_HCH
        self.PS_HPB = PS_HPB
        self.PS_HCB = PS_HCB
        self.version_utilisation = version_utilisation
        # Part de l'énergie couverte par l'option ENR (garanties d'origine), en %.
        # None (défaut) : l'option couvre toute la consommation — c'est ce que
        # la bibliothèque facturait avant le 28/09/2026 quel que soit le
        # pourcentage ; une valeur explicite (0 à 100) est désormais appliquée.
        if pourcentage_ENR is not None and not (0 <= pourcentage_ENR <= 100):
            raise ValueError(
                "pourcentage_ENR doit être compris entre 0 et 100 (reçu {!r})".format(pourcentage_ENR))
        self.pourcentage_ENR=pourcentage_ENR
        self.abonnement_annuel = abonnement_annuel
        self.cadre_contractuel = cadre_contractuel
        self.nb_cellules_secours=nb_cellules_secours
        self.km_secours_aerien=km_secours_aerien
        self.km_secours_souterrain=km_secours_souterrain
        # Changement de puissance souscrite simulé avec chaque facture (kW ajoutés à
        # toutes les plages ; négatif = baisse ; 0 = contrat actuel). Repris par
        # TurpeCalculator.calculate_turpe() quand il ne reçoit pas hausse_PS_kW.
        self.hausse_PS_kW = hausse_PS_kW
        # Profil fiscal du site pour l'accise sur l'électricité : None (défaut, tarif normal
        # de la catégorie), « électro-intensif » ou « concurrence internationale » (0,50 €/MWh),
        # « électro-sensible » (3,00), « grand consommateur » (5,50) au 01/01/2026 — le calcul
        # prend le taux en vigueur aux dates de la facture (ACCISE_TARIFS_REDUITS, tableau
        # DGFiP). Un taux saisi dans input_Tarif(c_euro_kwh_CSPE_TICFE=...) l'emporte.
        self.tarif_reduit_accise = (None if tarif_reduit_accise is None
                                    else profil_accise_reduit(tarif_reduit_accise))


#: calculate_turpe() sans hausse_PS_kW : la valeur du contrat (0 par défaut).
_HAUSSE_DU_CONTRAT = object()


class TurpeCalculator:
    def __init__(self,contrat,tarif,facture, coefficients_file="coefficients.json"):
        self.contrat = contrat
        self.tarif=tarif
        self.facture=facture
       
        self.coefficients_file = os.path.join(current_directory, coefficients_file)
       

        self.coefficients = None
        self.ajustables = []
        self.euro_CS_fixe=None

        self.euro_an_CACS=0.0 # intégrer après dans le calcul
        self.euro_an_CR=0.0# intégrer après dans le calcul
        self.euro_an_CER=0.0 # intégrer après dans le calcul
        self.euro_an_CI=0.0 # intégrer après dans le calcul
        self.euro_CER=0.0  # énergie réactive de la période (calculate_euro_CER)
        self.kvarh_factures=0.0
        self.euro_CTA=0.0
        self.euro_an_CTA=0.0
        self.euro_CSPE_TICFE=0.0
        self.euro_abonnement= 0.0
      



    @staticmethod
    def _charger_grilles():
        with open(coefficients_file_path, 'r', encoding='utf-8') as fichier:
            return json.load(fichier)["coefficients"]

    @staticmethod
    def _grilles_de_la_combinaison(grilles, version_utilisation, domaine_tension, cadre_contractuel):
        return [g for g in grilles
                if g["version_utilisation"] == version_utilisation
                and g["domaine_tension"] == domaine_tension
                and g.get("cadre_contractuel", cadre_contractuel) == cadre_contractuel]

    def get_TURPE_coef(self, facture, version_utilisation, domaine_tension,cadre_contractuel="contrat unique"):
        """Grille couvrant toute la période ``facture.start`` → ``facture.end``.

        Renvoie ``None`` si aucune grille ne la couvre (``calculate_turpe`` lève
        alors :class:`GrilleTURPEIntrouvableError`). Si plusieurs grilles la
        couvrent, la plus récente l'emporte (``start_date`` la plus tardive :
        une décision tarifaire remplace la précédente à sa date d'effet) ; les
        grilles écartées sont gardées dans ``self.grilles_ecartees``. Deux
        grilles de même date d'effet lèvent :class:`GrilleTURPEAmbigueError`.

        Corrigé le 28/09/2026 : la première grille du fichier l'emportait.
        """
        candidates = []
        for coefficient in self._grilles_de_la_combinaison(
                self._charger_grilles(), version_utilisation, domaine_tension, cadre_contractuel):
            start_date = parse(coefficient["start_date"]).date()
            expiration_date = parse(coefficient["expiration_date"]).date()
            if (start_date <= facture.start <= expiration_date and
                start_date <= facture.end <= expiration_date):
                candidates.append((start_date, coefficient))

        self.grilles_ecartees = []
        if not candidates:
            return None
        plus_recente = max(d for d, _ in candidates)
        retenues = [g for d, g in candidates if d == plus_recente]
        if len(retenues) > 1:
            raise GrilleTURPEAmbigueError(
                "{} grilles {} / {} / {} entrent en vigueur le même jour ({}) et couvrent "
                "la période {} au {} : {}. Impossible de les départager.".format(
                    len(retenues), domaine_tension, version_utilisation, cadre_contractuel,
                    plus_recente, facture.start, facture.end,
                    ", ".join("{} {}→{}".format(g.get("TURPE", "?"), g["start_date"], g["expiration_date"])
                              for g in retenues)))
        self.grilles_ecartees = [g for d, g in candidates if d != plus_recente]
        return retenues[0]

    def _grille_ou_erreur(self):
        """Comme :meth:`get_TURPE_coef`, mais lève une erreur explicite au lieu de ``None``."""
        c = self.contrat
        coeff = self.get_TURPE_coef(self.facture, c.version_utilisation, c.domaine_tension, c.cadre_contractuel)
        if coeff is not None:
            return coeff
        grilles = sorted(
            self._grilles_de_la_combinaison(self._charger_grilles(), c.version_utilisation,
                                            c.domaine_tension, c.cadre_contractuel),
            key=lambda g: g["start_date"])
        debut, fin = self.facture.start, self.facture.end
        if not grilles:
            detail = "aucune grille n'existe pour cette combinaison."
        else:
            detail = "grilles disponibles : " + ", ".join(
                "{} du {} au {}".format(g.get("TURPE", "?"), g["start_date"], g["expiration_date"])
                for g in grilles) + "."
            couvre_debut = [g for g in grilles
                            if parse(g["start_date"]).date() <= debut <= parse(g["expiration_date"]).date()]
            couvre_fin = [g for g in grilles
                          if parse(g["start_date"]).date() <= fin <= parse(g["expiration_date"]).date()]
            if couvre_debut and couvre_fin:
                coupure = max(parse(g["expiration_date"]).date() for g in couvre_debut)
                detail += (" La facture est à cheval sur deux grilles : la bibliothèque ne "
                           "proratise pas entre grilles, découpez-la en {} → {} et {} → {}.".format(
                               debut, coupure, coupure + timedelta(days=1), fin))
        raise GrilleTURPEIntrouvableError(
            "Aucune grille TURPE {} / {} / {} ne couvre toute la période du {} au {} ; {}".format(
                c.domaine_tension, c.version_utilisation, c.cadre_contractuel, debut, fin, detail))

    def _segments_tarifaires(self):
        """Découpe la période facturée par grille en vigueur : ``[(début, fin, grille), ...]``.

        Une facture à cheval sur deux grilles (relevé du 09/07 au 09/08, grille
        indexée au 01/08) est découpée à la date d'effet de la nouvelle grille,
        comme le fait le fournisseur. Ajouté le 26/10/2026 ; avant, une telle
        facture levait :class:`GrilleTURPEIntrouvableError`. Si une grille couvre
        toute la période, le comportement est inchangé (un seul segment, même
        choix de grille que :meth:`get_TURPE_coef`). Un jour sans grille lève
        toujours l'erreur explicite.
        """
        c = self.contrat
        unique = self.get_TURPE_coef(self.facture, c.version_utilisation, c.domaine_tension, c.cadre_contractuel)
        if unique is not None:
            return [(self.facture.start, self.facture.end, unique)]
        if c.domaine_tension not in DOMAINES_DECOUPAGE_ENTRE_GRILLES:
            # Hors BT > 36 kVA, aucune facture réelle ne fixe encore la règle de
            # découpage : refus explicite, comme avant (invariant n° 2).
            self._grille_ou_erreur()
        grilles = [(parse(g["start_date"]).date(), parse(g["expiration_date"]).date(), g)
                   for g in self._grilles_de_la_combinaison(
                       self._charger_grilles(), c.version_utilisation, c.domaine_tension, c.cadre_contractuel)]
        segments, jour = [], self.facture.start
        while jour <= self.facture.end:
            couvrantes = [(d, f, g) for d, f, g in grilles if d <= jour <= f]
            if not couvrantes:
                self._grille_ou_erreur()  # lève l'erreur détaillée
            d, f, g = max(couvrantes, key=lambda x: x[0])
            fin = min(f, self.facture.end)
            # Une grille plus récente prend effet en cours de segment : elle le coupe.
            relais = [d2 for d2, _, _ in grilles if jour < d2 <= fin]
            if relais:
                fin = min(relais) - timedelta(days=1)
            segments.append((jour, fin, g))
            jour = fin + timedelta(days=1)
        return segments

    def _mois_factures(self, composante="CG"):
        """Nombre de mois si la composante fixe est facturée « au mois », sinon ``None``.

        Selon ``facture.facturation_fixe`` (voir ``FACTURATIONS_FIXES``) :

        - ``"jour"`` : toutes les composantes fixes au prorata des jours ;
        - ``"mois"`` : toutes au douzième par mois facturé ; une période
          de 28 à 33 jours (relevé du 09/07 au 09/08, bornes incluses : 32 jours)
          est un mois ;
        - ``None`` (défaut) : règle historique, inchangée — CG et CC au douzième
          de 28 à 31 jours, soutirage fixe et CACS au jour.
        """
        if not self.nb_jour:
            return None
        mode = getattr(self.facture, "facturation_fixe", None)
        if mode not in FACTURATIONS_FIXES:
            raise ValueError("facturation_fixe = {!r} : attendu {}.".format(mode, FACTURATIONS_FIXES))
        if mode == "jour":
            return None
        if mode is None:
            return 1 if composante in ("CG", "CC") and 28 <= self.nb_jour <= 31 else None
        mois = round(self.nb_jour / JOURS_PAR_MOIS)
        if mois >= 1 and abs(self.nb_jour - mois * JOURS_PAR_MOIS) <= TOLERANCE_MOIS_JOURS:
            return mois
        return None

    def _fixe(self, annuel_de_la_grille, composante):
        """Montant d'une composante fixe sur la période.

        Au mois : douzième(s) de la grille en vigueur à la fin de la période (le
        mois facturé). Sinon : prorata des jours, grille par grille.
        """
        mois = self._mois_factures(composante)
        if mois:
            return round(annuel_de_la_grille(self.segments[-1][2]) * mois / 12.0, 2)
        return round(sum(annuel_de_la_grille(g) * ((f - d).days + 1) / 365.0
                         for d, f, g in self.segments), 2)



# Example usage:
    def calculate_taxes_contrib(self,coeff):
        # L'accise est calculée ICI, une seule fois, au taux saisi s'il existe,
        # sinon au taux de la grille (avec AcciseNonVerifieeWarning). Avant le
        # 28/09/2026, le total des taxes prenait le taux de la grille et
        # calculate_montant recalculait ensuite l'accise au taux saisi : les
        # sections ne se sommaient plus au Total HTVA.
        self.calculate_euro_CTA(coeff)
        self.calculate_euro_CSPE_TICFE(coeff)
        self.euro_taxes_contrib=round(self.euro_CTA+self.euro_CSPE_TICFE,2)
        #print("euro_taxes_contrib = ",self.euro_taxes_contrib)

    def calculate_turpe(self, hausse_PS_kW=_HAUSSE_DU_CONTRAT, courbe_10min=None):
        """Calcule la facture, puis la même facture avec les puissances souscrites
        augmentées de ``hausse_PS_kW`` kW sur toutes les plages (une baisse est une
        valeur négative, ex. ``-200``). Sans argument : la valeur déclarée dans
        ``input_Contrat(hausse_PS_kW=...)``, 0 kW par défaut ; l'argument l'emporte.

        Résultats de la facture : inchangés (``df``, ``euro_TURPE``…). Résultats de
        la simulation : ``df_simulation_PS``, ``df_comparaison_PS`` (avant, après,
        Δ € et Δ % par composante) et ``df_postes_PS`` (Δ fixe annuel en €/an,
        Δ prix variable en €/MWh par poste). Avec 0 kW, le scénario est le contrat
        actuel lui-même : aucun recalcul, tous les écarts sont nuls.
        ``courbe_10min`` : voir :meth:`simuler_puissances_souscrites`.
        ``hausse_PS_kW=None`` : pas de simulation (calcul de la facture seule).
        """
        if hausse_PS_kW is _HAUSSE_DU_CONTRAT:
            hausse_PS_kW = getattr(self.contrat, "hausse_PS_kW", 0)
        self._calculer_facture()
        self.hausse_PS_kW = hausse_PS_kW
        if hausse_PS_kW is not None:
            self.simuler_puissances_souscrites(variations=(), hausses_kW=(hausse_PS_kW,),
                                               courbe_10min=courbe_10min)

    def _calculer_facture(self):
        self.df=None
        self.euro_an_CS=None
        self.euro_an_TURPE_CTA=None
        self.calculate_nb_jour()
        # Une grille par segment de la période ; la dernière est celle du mois
        # facturé (composantes fixes, CMDPS, affichage).
        self.segments = self._segments_tarifaires()
        coeff = self.segments[-1][2]
        self.coeff = coeff
        self._signaler_puissances_decroissantes(coeff)
        self.kWh_Total = self.facture.kWh_HPH +self.facture.kWh_HCH + self.facture.kWh_HPB + self.facture.kWh_HCB + self.facture.kWh_pointe
        #print("kWh_Total = " ,self.kWh_Total )

        if self.contrat.domaine_tension == "HTA":
            self.calculate_euro_an_CS_fixe(coeff, self.contrat)
            self._calculate_CS_variable_par_segment()
      
     
            self.euro_mois_CMDPS = self.calculate_euro_mois_CMDPS(coeff, self.facture)

        elif self.contrat.domaine_tension == "BT > 36 kVA":
            self.calculate_euro_an_CS_fixe(coeff, self.contrat)
            self._calculate_CS_variable_par_segment()
            self.euro_mois_CMDPS = self.calculate_euro_mois_CMDPS(coeff, self.facture)

        elif self.contrat.domaine_tension == "BT < 36 kVA":
            self.calculate_euro_an_CS_fixe(coeff, self.contrat)
            self._calculate_CS_variable_par_segment()
            self.euro_mois_CMDPS = 0.0
        
        # self.euro_CS_fixe = self.calculate_euro_CS_fixe(self.euro_an_CS_fixe, self.facture)
        
        self.calculate_nb_jour()  # Appel de la méthode pour calculer le nombre de jours
        self.calculate_euro_CS_fixe()
        self.calculate_euro_CC(coeff)
        self.calculate_euro_CG(coeff)
        self.calculate_euro_CACS(coeff)
        self.calculate_euro_CER()
        self.calculate_taxes_contrib(coeff)
        self.calculate_euro_TURPE()
        self.calculate_euro_an_TURPE()
        # self.calculate_euro_total()
        self.calculate_montant(coeff)
        


        self.euro_an_CS=self.euro_an_CS_fixe + self.euro_CS_variable
        self.euro_CS= self.euro_CS_fixe + self.euro_CS_variable
        self.euro_an_TURPE_CTA=self.euro_an_TURPE + self.euro_an_CTA

        # --- DataFrames auditables (Option B) ---
        self._build_df_contrat()
        self._build_df_fourniture()
        self._build_df_acheminement(coeff)
        self._build_df_taxes(coeff)
        self._build_df_totaux()
        self._build_df_global()

    def _signaler_puissances_decroissantes(self, coeff):
        """Avertit (sans refuser : de vrais contrats passent par ce module) si P(i+1) < P(i)
        sur les postes que la grille lit."""
        if self.contrat.domaine_tension not in ("HTA", "BT > 36 kVA"):
            return
        nb = len(coeff.get("b") or [])
        postes = self.POSTES_PS if nb == 5 else self.POSTES_PS[1:] if nb == 4 else ()
        lues = [(p, getattr(self.contrat, p, None)) for p in postes]
        lues = [(p, v) for p, v in lues if v is not None]
        fautes = ["{} = {:g} > {} = {:g}".format(p, v, p2, v2)
                  for (p, v), (p2, v2) in zip(lues, lues[1:]) if v2 < v]
        if fautes:
            warnings.warn(
                "Puissances souscrites décroissantes ({}) : le TURPE exige Pointe ≤ HPH ≤ HCH ≤ "
                "HPB ≤ HCB (CRE, délibération n° 2025-78, p. 150 et 154). La part fixe calculée "
                "est trop basse ; vérifiez les puissances du contrat.".format(" ; ".join(fautes)),
                PuissancesDecroissantesWarning, stacklevel=4)

    def calculate_euro_CER(self):
        """Composante de l'énergie réactive de la période (``euro_CER``), au soutirage.

        HTA : ``max(0 ; kvarh_pointe_HPH − tg φmax × (kWh_pointe + kWh_HPH)) × prix``
        (``CER_SOUTIRAGE_HTA``). BT depuis le TURPE 7 : 0, la composante est supprimée.
        Autre date ou domaine : ``CERNonCalculableError``. Sans kvarh saisi : 0, rien ne change.

        LIMITES : franchise appliquée à la période entière (à saisir mois par mois, la
        franchise d'un mois ne se reporte pas sur un autre) ; injection de réactif en heures
        creuses de saison basse non calculée (gabarit propre au gestionnaire de réseau) ;
        ``euro_CER`` n'entre pas dans les montants annuels (``euro_an_TURPE``).
        """
        self.euro_CER = 0.0
        self.kvarh_factures = 0.0
        kvarh = getattr(self.facture, "kvarh_pointe_HPH", 0) or 0
        if not kvarh:
            return
        if kvarh < 0:
            raise ValueError("kvarh_pointe_HPH négatif ({:g}) : seul le réactif soutiré est "
                             "calculé.".format(kvarh))
        domaine, debut, fin = self.contrat.domaine_tension, self.facture.start, self.facture.end
        if domaine != "HTA":
            if debut >= CER_BT_SUPPRIMEE_DEPUIS:
                return
            raise CERNonCalculableError(
                "Énergie réactive en {} avant le {} : aucun prix sourcé dans la bibliothèque "
                "(CER supprimée en BT par le TURPE 7).".format(domaine, CER_BT_SUPPRIMEE_DEPUIS))
        for d, f, tg, prix in CER_SOUTIRAGE_HTA:
            if d <= debut and fin <= f:
                libre = tg * (self.facture.kWh_pointe + self.facture.kWh_HPH)
                self.kvarh_factures = max(0.0, kvarh - libre)
                self.euro_CER = round(self.kvarh_factures * prix, 2)
                return
        raise CERNonCalculableError(
            "Énergie réactive HTA du {} au {} : aucun prix de CER sourcé (disponibles : {}). "
            "Le réactif n'est pas compté à 0 en silence ; ajoutez la ligne de la facture à la "
            "main et laissez kvarh_pointe_HPH à 0.".format(
                debut, fin, ", ".join("{} au {}".format(d, f) for d, f, _t, _p in CER_SOUTIRAGE_HTA)))

    # ------------------------------------------------------------------
    # DataFrames auditables — Option B
    # ------------------------------------------------------------------

    def _build_df_contrat(self):
        """Construire le DataFrame des paramètres contractuels."""
        coeff = getattr(self, "coeff", None)
        turpe_version = coeff.get("TURPE", "") if coeff else ""
        start_date = coeff.get("start_date", "") if coeff else ""
        exp_date = coeff.get("expiration_date", "") if coeff else ""

        rows = []
        add_row(rows, "Domaine de tension", entrees=self.contrat.domaine_tension or "")
        add_row(rows, "Version d'utilisation", entrees=self.contrat.version_utilisation or "")
        add_row(rows, "Cadre contractuel", entrees=self.contrat.cadre_contractuel or "")
        add_row(rows, "Grille tarifaire", entrees=turpe_version,
                coefficient="{} au {}".format(start_date, exp_date))
        add_row(rows, "Période facturée",
                entrees="{} au {}".format(self.facture.start, self.facture.end),
                coefficient="{} jours".format(self.nb_jour))

        # Puissances souscrites
        ps_fields = [
            ("PS Pointe (kW)", self.contrat.PS_pointe),
            ("PS HPH (kW)", self.contrat.PS_HPH),
            ("PS HCH (kW)", self.contrat.PS_HCH),
            ("PS HPB (kW)", self.contrat.PS_HPB),
            ("PS HCB (kW)", self.contrat.PS_HCB),
        ]
        for label, val in ps_fields:
            if val:
                add_row(rows, label, entrees=format_number(val, 0, "kW"))

        # Consommations
        kWh_fields = [
            ("kWh Pointe", self.facture.kWh_pointe),
            ("kWh HPH", self.facture.kWh_HPH),
            ("kWh HCH", self.facture.kWh_HCH),
            ("kWh HPB", self.facture.kWh_HPB),
            ("kWh HCB", self.facture.kWh_HCB),
        ]
        for label, val in kWh_fields:
            if val:
                add_row(rows, label, entrees=format_number(val, 0, "kWh"))

        add_row(rows, "kWh Total", entrees=format_number(self.kWh_Total, 0, "kWh"),
                formule="Somme postes horaires")
        add_row(rows, "MWh Total", entrees=format_number(self.kWh_Total / 1000.0, 2, "MWh"),
                formule="kWh / 1000")

        self.df_contrat = build_section_df(rows)

    def _build_df_fourniture(self):
        """Construire le DataFrame détaillé de la fourniture avec formules."""
        rows = []

        # Énergie par poste horaire
        postes = [
            ("Pointe", self.facture.kWh_pointe, self.tarif.c_euro_kWh_pointe,
             getattr(self, "euro_pointe", 0)),
            ("Heures Pleines Hiver (HPH)", self.facture.kWh_HPH,
             self.tarif.c_euro_kWh_HPH, getattr(self, "euro_HPH", 0)),
            ("Heures Creuses Hiver (HCH)", self.facture.kWh_HCH,
             self.tarif.c_euro_kWh_HCH, getattr(self, "euro_HCH", 0)),
            ("Heures Pleines Été (HPB)", self.facture.kWh_HPB,
             self.tarif.c_euro_kWh_HPB, getattr(self, "euro_HPB", 0)),
            ("Heures Creuses Été (HCB)", self.facture.kWh_HCB,
             self.tarif.c_euro_kWh_HCB, getattr(self, "euro_HCB", 0)),
        ]

        for label, kwh, prix, montant in postes:
            if kwh:
                add_row(rows, label,
                        formule="kWh x prix",
                        entrees=format_number(kwh, 0, "kWh"),
                        coefficient=format_number(prix, 5, "EUR/kWh"),
                        resultat=montant)

        # Certificats de capacité
        caps = [
            ("Capacité Pointe", self.facture.kWh_pointe,
             self.tarif.c_euro_kWh_certif_capacite_pointe,
             getattr(self, "euro_capacite_pointe", 0)),
            ("Capacité HPH", self.facture.kWh_HPH,
             self.tarif.c_euro_kWh_certif_capacite_HPH,
             getattr(self, "euro_capacite_HPH", 0)),
            ("Capacité HCH", self.facture.kWh_HCH,
             self.tarif.c_euro_kWh_certif_capacite_HCH,
             getattr(self, "euro_capacite_HCH", 0)),
            ("Capacité HPB", self.facture.kWh_HPB,
             self.tarif.c_euro_kWh_certif_capacite_HPB,
             getattr(self, "euro_capacite_HPB", 0)),
            ("Capacité HCB", self.facture.kWh_HCB,
             self.tarif.c_euro_kWh_certif_capacite_HCB,
             getattr(self, "euro_capacite_HCB", 0)),
        ]
        has_caps = any(prix for _, _, prix, _ in caps)
        if has_caps:
            for label, kwh, prix, montant in caps:
                if kwh and prix:
                    add_row(rows, label,
                            formule="kWh x certif_capacité",
                            entrees=format_number(kwh, 0, "kWh"),
                            coefficient=format_number(prix, 5, "EUR/kWh"),
                            resultat=montant)
            add_row(rows, "= Total Capacité",
                    formule="Somme certificats",
                    resultat=getattr(self, "euro_capacite", 0))

        # ENR
        euro_ENR = getattr(self, "euro_ENR", 0)
        if euro_ENR:
            add_row(rows, "Énergie Renouvelable (ENR)",
                    formule="kWh_ENR x prix_ENR",
                    entrees=format_number(getattr(self, "kWh_ENR", 0), 0, "kWh"),
                    coefficient=format_number(self.tarif.c_euro_kWh_ENR, 5, "EUR/kWh"),
                    resultat=euro_ENR)

        # ARENH
        euro_ARENH = getattr(self, "euro_ARENH", 0)
        if euro_ARENH:
            add_row(rows, "ARENH",
                    formule="kWh x prix_ARENH",
                    entrees=format_number(self.kWh_Total, 0, "kWh"),
                    coefficient=format_number(self.tarif.c_euro_kWh_ARENH, 5, "EUR/kWh"),
                    resultat=euro_ARENH)

        # Abonnement
        euro_abonnement = getattr(self, "euro_abonnement", 0)
        if euro_abonnement:
            add_row(rows, "Abonnement fournisseur",
                    formule="abon_annuel / 365 x nb_jour",
                    entrees=format_number(self.contrat.abonnement_annuel, 2, "EUR/an"),
                    coefficient="{} jours".format(self.nb_jour),
                    resultat=euro_abonnement)

        # Total fourniture
        add_row(rows, "= TOTAL FOURNITURE",
                formule="Postes + Capacité + ENR + ARENH + Abon",
                resultat=self.euro_fourniture)

        self.df_fourniture_detail = build_section_df(rows)

    def _formule_fixe(self, nom):
        """Libellé de la règle appliquée à une composante fixe (mois ou prorata, grilles)."""
        mois = self._mois_factures(nom)
        segments = getattr(self, "segments", None) or []
        if mois:
            grille = segments[-1][2] if segments else {}
            return "{}_annuel x {}/12 (grille {} du {})".format(
                nom, mois, grille.get("TURPE", ""), grille.get("start_date", ""))
        if len(segments) > 1:
            return " + ".join("{}_annuel({}) x {} j / 365".format(nom, g.get("start_date", ""), (f - d).days + 1)
                              for d, f, g in segments)
        return "{}_annuel x nb_jour / 365".format(nom)

    def _build_df_acheminement(self, coeff):
        """Construire le DataFrame détaillé de l'acheminement TURPE avec formules CRE."""
        rows = []
        b = coeff.get("b", [])
        c = coeff.get("c", [])
        turpe_version = coeff.get("TURPE", "")

        # --- Composante de Gestion (CG) ---
        add_row(rows, "Composante de Gestion (CG)",
                formule=self._formule_fixe("CG"),
                entrees=format_number(self.euro_an_CG, 2, "EUR/an"),
                coefficient="{} jours".format(self.nb_jour),
                resultat=self.euro_CG,
                annuel=self.euro_an_CG)

        # --- Composante de Comptage (CC) ---
        add_row(rows, "Composante de Comptage (CC)",
                formule=self._formule_fixe("CC"),
                entrees=format_number(self.euro_an_CC, 2, "EUR/an"),
                coefficient="{} jours".format(self.nb_jour),
                resultat=self.euro_CC,
                annuel=self.euro_an_CC)

        # --- CS Fixe (Part Puissance) ---
        if len(b) == 1:
            ps_val = getattr(self.contrat, 'PS_pointe', 0) or getattr(self.contrat, 'PS_HPH', 0) or 0
            add_row(rows, "CS Fixe (puissance)",
                    formule="b x PS x nb_jour / 365",
                    entrees=format_number(ps_val, 0, "kW"),
                    coefficient=format_number(b[0], 4, "EUR/kW/an") + " ({})".format(turpe_version),
                    resultat=self.euro_CS_fixe,
                    annuel=self.euro_an_CS_fixe)
        elif len(b) < 5:
            postes_b = [
                ("CS Fixe HPH", "b0 x PS_HPH", self.contrat.PS_HPH, b[0]),
                ("CS Fixe HCH-HPH", "b1 x (PS_HCH - PS_HPH)", self.contrat.PS_HCH - self.contrat.PS_HPH, b[1]),
                ("CS Fixe HPB-HCH", "b2 x (PS_HPB - PS_HCH)", self.contrat.PS_HPB - self.contrat.PS_HCH, b[2]),
                ("CS Fixe HCB-HPB", "b3 x (PS_HCB - PS_HPB)", self.contrat.PS_HCB - self.contrat.PS_HPB, b[3]),
            ]
            # Montants ANNUELS des tranches de puissance : colonne « Annuel »
            # (ils figuraient dans « Résultat » à côté du montant proratisé).
            for label, formule, ps, coef_b in postes_b:
                add_row(rows, label, formule=formule,
                        entrees=format_number(ps, 0, "kW"),
                        coefficient=format_number(coef_b, 4, "EUR/kW/an"),
                        annuel=round(coef_b * ps, 2))
            add_row(rows, "= CS Fixe (proratisé)",
                    formule=self._formule_fixe("CS"),
                    entrees=format_number(self.euro_an_CS_fixe, 2, "EUR/an"),
                    coefficient="{} jours".format(self.nb_jour),
                    resultat=self.euro_CS_fixe, annuel=self.euro_an_CS_fixe)
        else:
            postes_b = [
                ("CS Fixe Pointe", "b0 x PS_Pointe", self.contrat.PS_pointe, b[0]),
                ("CS Fixe HPH-Pointe", "b1 x (PS_HPH - PS_Pointe)", self.contrat.PS_HPH - self.contrat.PS_pointe, b[1]),
                ("CS Fixe HCH-HPH", "b2 x (PS_HCH - PS_HPH)", self.contrat.PS_HCH - self.contrat.PS_HPH, b[2]),
                ("CS Fixe HPB-HCH", "b3 x (PS_HPB - PS_HCH)", self.contrat.PS_HPB - self.contrat.PS_HCH, b[3]),
                ("CS Fixe HCB-HPB", "b4 x (PS_HCB - PS_HPB)", self.contrat.PS_HCB - self.contrat.PS_HPB, b[4]),
            ]
            for label, formule, ps, coef_b in postes_b:
                add_row(rows, label, formule=formule,
                        entrees=format_number(ps, 0, "kW"),
                        coefficient=format_number(coef_b, 4, "EUR/kW/an") + " ({})".format(turpe_version),
                        annuel=round(coef_b * ps, 2))
            add_row(rows, "= CS Fixe (proratisé)",
                    formule=self._formule_fixe("CS"),
                    entrees=format_number(self.euro_an_CS_fixe, 2, "EUR/an"),
                    coefficient="{} jours".format(self.nb_jour),
                    resultat=self.euro_CS_fixe,
                    annuel=self.euro_an_CS_fixe)

        # --- CS Variable (Part Énergie) ---
        detail = getattr(self, "cs_variable_detail", None)
        if detail:
            labels = ["Pointe", "HPH", "HCH", "HPB", "HCB"]
            for debut, fin, grille, morceau, montants in detail:
                c_seg = grille.get("c", [])
                decalage = 1 if len(c_seg) < 5 else 0
                for i, coef_c in enumerate(c_seg):
                    poste = labels[i + decalage]
                    attribut = "pointe" if poste == "Pointe" else poste
                    kwh = getattr(morceau, "kWh_" + attribut, 0)
                    if kwh:
                        add_row(rows, "CS Variable {} ({} au {})".format(poste, debut, fin),
                                formule="c_{} x kWh_{} x jours / {}".format(poste, poste, self.nb_jour),
                                entrees=format_number(kwh, 0, "kWh"),
                                coefficient=format_number(coef_c, 5, "EUR/kWh") + " ({} {})".format(
                                    grille.get("TURPE", ""), grille.get("start_date", "")),
                                resultat=montants["euro_CS_variable_" + attribut])
            add_row(rows, "= CS Variable total", formule="Somme c x kWh, grille par grille",
                    resultat=self.euro_CS_variable)
        elif len(c) == 1:
            add_row(rows, "CS Variable (énergie)",
                    formule="c x kWh_total",
                    entrees=format_number(self.kWh_Total, 0, "kWh"),
                    coefficient=format_number(c[0], 5, "EUR/kWh") + " ({})".format(turpe_version),
                    resultat=self.euro_CS_variable)
        else:
            postes_c_labels = ["Pointe", "HPH", "HCH", "HPB", "HCB"]
            postes_c_kwh = [
                self.facture.kWh_pointe, self.facture.kWh_HPH, self.facture.kWh_HCH,
                self.facture.kWh_HPB, self.facture.kWh_HCB,
            ]
            postes_c_euro = [
                getattr(self, "euro_CS_variable_pointe", 0),
                getattr(self, "euro_CS_variable_HPH", 0),
                getattr(self, "euro_CS_variable_HCH", 0),
                getattr(self, "euro_CS_variable_HPB", 0),
                getattr(self, "euro_CS_variable_HCB", 0),
            ]
            if len(c) < 5:
                # Grille à 4 postes : c[0] est HPH (libellés décalés d'un cran
                # avant le 28/09/2026 : « Pointe » portait le coefficient HPH).
                postes_c_labels = postes_c_labels[1:]
                postes_c_kwh = postes_c_kwh[1:]
                postes_c_euro = postes_c_euro[1:]
            for i, coef_c in enumerate(c):
                if i < len(postes_c_labels) and postes_c_kwh[i]:
                    add_row(rows, "CS Variable {}".format(postes_c_labels[i]),
                            formule="c_{} x kWh_{}".format(postes_c_labels[i], postes_c_labels[i]),
                            entrees=format_number(postes_c_kwh[i], 0, "kWh"),
                            coefficient=format_number(coef_c, 5, "EUR/kWh") + " ({})".format(turpe_version),
                            resultat=postes_c_euro[i])
            add_row(rows, "= CS Variable total", formule="Somme c x kWh",
                    resultat=self.euro_CS_variable)

        # --- CMDPS (Dépassement Puissance Souscrite) ---
        add_row(rows, "Dépassement PS (CMDPS)",
                formule="CMDPS mensuel",
                resultat=self.euro_mois_CMDPS)

        # --- CACS (Alimentation Complémentaire de Secours) ---
        euro_cacs = getattr(self, "euro_CACS", 0)
        if euro_cacs:
            add_row(rows, "Alimentation secours (CACS)",
                    formule="CACS_annuel x nb_jour / 365",
                    entrees=format_number(self.euro_an_CACS, 2, "EUR/an"),
                    resultat=euro_cacs,
                    annuel=self.euro_an_CACS)

        # --- CER (énergie réactive), seulement si elle est facturée ---
        if self.euro_CER:
            add_row(rows, "Énergie réactive (CER)",
                    formule="(kvarh - tg_max x (kWh_Pointe + kWh_HPH)) x prix",
                    entrees=format_number(self.kvarh_factures, 0, "kvarh"),
                    resultat=self.euro_CER)

        # --- TOTAL TURPE ---
        add_row(rows, "= TOTAL TURPE (acheminement)",
                formule="CG + CC + CS_fixe + CS_var + CMDPS + CACS" + (" + CER" if self.euro_CER else ""),
                resultat=self.euro_TURPE,
                annuel=self.euro_an_TURPE)

        self.df_acheminement = build_section_df(rows)

    def _build_df_taxes(self, coeff):
        """Construire le DataFrame des taxes et contributions."""
        rows = []
        coef_CTA = getattr(self, "taux_CTA_applique", None) or coeff.get("coef_CTA", 0)
        c_cspe = getattr(self, "c_euro_kwh_CSPE_TICFE_applique", coeff.get("c_euro_kwh_CSPE_TICFE", 0))

        # CTA
        add_row(rows, "CTA (Contribution Tarifaire d'Acheminement)",
                formule="Assiette_CTA x taux_CTA",
                entrees=format_number(getattr(self, "euro_eligible_CTA", 0), 2, "EUR"),
                coefficient=format_number(coef_CTA * 100, 2) + "%",
                resultat=self.euro_CTA,
                annuel=self.euro_an_CTA)

        # CSPE / TICFE
        add_row(rows, "TICFE / CSPE (accise électricité)",
                formule="kWh_total x taux_TICFE",
                entrees=format_number(self.kWh_Total, 0, "kWh"),
                coefficient=format_number(c_cspe, 5, "EUR/kWh") + " ({})".format(getattr(self, "source_accise", "")),
                resultat=self.euro_CSPE_TICFE,
                annuel=getattr(self, "euro_an_CSPE_TICFE", ""))

        # Total taxes
        add_row(rows, "= TOTAL TAXES ET CONTRIBUTIONS",
                formule="CTA + TICFE",
                resultat=self.euro_taxes_contrib)

        self.df_taxes = build_section_df(rows)

    def _build_df_totaux(self):
        """Construire le DataFrame synthèse et coûts unitaires."""
        rows = []
        MWh = self.kWh_Total / 1000.0 if self.kWh_Total else 0

        add_row(rows, "Fourniture", resultat=self.euro_fourniture)
        add_row(rows, "Acheminement (TURPE)", resultat=self.euro_TURPE)
        add_row(rows, "Taxes et contributions", resultat=self.euro_taxes_contrib)
        add_row(rows, "= Total HTVA",
                formule="Fourniture + TURPE + Taxes",
                resultat=self.euro_total)
        add_row(rows, "TVA 20%",
                formule="Total_HTVA x 20%",
                resultat=round(self.euro_total * 0.2, 2) if self.euro_total else "")
        add_row(rows, "= Total TTC",
                formule="HTVA + TVA",
                resultat=round(self.euro_total * 1.2, 2) if self.euro_total else "")

        # Coûts unitaires EUR/MWh
        if MWh > 0:
            add_row(rows, "Coût HTVA (EUR/MWh)",
                    formule="Total_HTVA / MWh",
                    entrees=format_number(MWh, 2, "MWh"),
                    resultat=round(self.euro_total / MWh, 2))
            add_row(rows, "Coût fourniture (EUR/MWh)",
                    formule="Fourniture / MWh",
                    resultat=round(self.euro_fourniture / MWh, 2))
            add_row(rows, "Coût distribution (EUR/MWh)",
                    formule="TURPE / MWh",
                    resultat=round(self.euro_TURPE / MWh, 2))
            add_row(rows, "Coût taxes (EUR/MWh)",
                    formule="Taxes / MWh",
                    resultat=round(self.euro_taxes_contrib / MWh, 2))

        self.df_totaux = build_section_df(rows)

    def _build_df_global(self):
        """Construire ``self.df`` : toutes les sections dans un seul tableau.

        Colonne ``Section`` en tête, puis les colonnes standard
        (Ligne, Formule, Entrée(s), Coefficient, Résultat, Annuel). La
        dernière section, « Annuel », reprend le TURPE annuel, la CTA
        annuelle et leur somme.
        """
        import pandas as pd
        sections = [
            ("Contrat", self.df_contrat),
            ("Fourniture", self.df_fourniture_detail),
            ("Acheminement (TURPE)", self.df_acheminement),
            ("Taxes et contributions", self.df_taxes),
            ("Totaux", self.df_totaux),
        ]
        rows = []
        add_row(rows, "Composante de soutirage annuelle (CS)",
                formule="CS_fixe_annuel + CS_variable",
                annuel=self.euro_an_CS)
        add_row(rows, "TURPE annuel",
                formule="CG + CC + CS_fixe + 12 x (CS_var + CMDPS) + CACS (annuels)",
                annuel=self.euro_an_TURPE)
        add_row(rows, "CTA annuelle", annuel=self.euro_an_CTA)
        add_row(rows, "= TURPE + CTA annuel",
                formule="TURPE_annuel + CTA_annuelle",
                annuel=self.euro_an_TURPE_CTA)
        sections.append(("Annuel", build_section_df(rows)))
        morceaux = []
        for nom, df in sections:
            if df is None or df.empty:
                continue
            df = df.copy()
            df.insert(0, "Section", nom)
            details = [self._detail_ligne(nom, ligne) for ligne in df["Ligne"]]
            df["Calcul"] = [d[0] for d in details]
            df["Source"] = [d[1] for d in details]
            morceaux.append(df)
        self.df = pd.concat(morceaux, ignore_index=True)
        self._df_facture = self.df

    # ------------------------------------------------------------------
    # Colonnes « Calcul » et « Source » de self.df
    # ------------------------------------------------------------------

    @staticmethod
    def _n(x, dec=2):
        """Nombre lisible : entier sans décimale, sinon ``dec`` décimales (coefficients : 6 chiffres)."""
        if x is None or x == "":
            return "?"
        x = float(x)
        if x != x:          # NaN (ex. prix moyen sans kWh)
            return "?"
        if x == int(x) and abs(x) < 1e12:
            return "{:,}".format(int(x)).replace(",", " ")
        if abs(x) < 1:
            return "{:.6g}".format(x)
        return "{:,.{d}f}".format(x, d=dec).replace(",", " ")

    def _calcul_fixe(self, nom, annuel, resultat):
        """Équation chiffrée d'une composante fixe : au douzième ou au prorata des jours."""
        n = self._n
        mois = self._mois_factures(nom)
        if mois:
            return "{} €/an × {}/12 = {} €".format(n(annuel), mois, n(resultat))
        segments = getattr(self, "segments", None) or []
        if len(segments) > 1:
            return "Σ annuel(grille) × jours/365 = {} €".format(n(resultat))
        return "{} €/an × {} j / 365 = {} €".format(n(annuel), self.nb_jour, n(resultat))

    def _source_grille(self, cle="source"):
        """Référence de la grille appliquée (la dernière de la période)."""
        grille = self.segments[-1][2] if getattr(self, "segments", None) else (self.coeff or {})
        entete = "{} du {}".format(grille.get("TURPE", "?"), grille.get("start_date", "?"))
        texte = grille.get(cle)
        if not texte:
            return entete + " (source non renseignée dans la grille)"
        return entete + " — " + texte

    def _detail_ligne(self, section, ligne):
        """``(calcul, source)`` d'une ligne de résultat : équation avec les valeurs, et référence."""
        n = self._n
        c, f = self.contrat, self.facture
        grille = self.segments[-1][2] if getattr(self, "segments", None) else (self.coeff or {})
        b = grille.get("b") or []
        cc = grille.get("c") or []
        src = self._source_grille()
        if section == "Fourniture":
            postes = {"Pointe": ("kWh_pointe", "c_euro_kWh_pointe", "euro_pointe"),
                      "Heures Pleines Hiver (HPH)": ("kWh_HPH", "c_euro_kWh_HPH", "euro_HPH"),
                      "Heures Creuses Hiver (HCH)": ("kWh_HCH", "c_euro_kWh_HCH", "euro_HCH"),
                      "Heures Pleines Été (HPB)": ("kWh_HPB", "c_euro_kWh_HPB", "euro_HPB"),
                      "Heures Creuses Été (HCB)": ("kWh_HCB", "c_euro_kWh_HCB", "euro_HCB")}
            if ligne in postes:
                k, prix, res = postes[ligne]
                return ("{} kWh × {} €/kWh = {} €".format(
                    n(getattr(f, k, 0)), n(getattr(self.tarif, prix, 0)), n(getattr(self, res, 0))),
                    "contrat de fourniture (prix saisis)")
            if ligne.startswith("= TOTAL"):
                return ("= {} €".format(n(self.euro_fourniture)), "contrat de fourniture (prix saisis)")
            return ("", "contrat de fourniture (prix saisis)")
        if section == "Acheminement (TURPE)":
            if ligne.startswith("Composante de Gestion"):
                return self._calcul_fixe("CG", self.euro_an_CG, self.euro_CG), src
            if ligne.startswith("Composante de Comptage"):
                return self._calcul_fixe("CC", self.euro_an_CC, self.euro_CC), src
            ps = [c.PS_pointe, c.PS_HPH, c.PS_HCH, c.PS_HPB, c.PS_HCB]
            noms = ["Pointe", "HPH", "HCH", "HPB", "HCB"]
            fixes = {"CS Fixe Pointe": 0, "CS Fixe HPH-Pointe": 1, "CS Fixe HCH-HPH": 2,
                     "CS Fixe HPB-HCH": 3, "CS Fixe HCB-HPB": 4}
            if ligne in fixes and len(b) == 5 and all(p is not None for p in ps):
                i = fixes[ligne]
                if i == 0:
                    return ("b1 {} €/kW/an × PS_Pointe {} kW = {} €/an".format(
                        n(b[0]), n(ps[0]), n(b[0] * ps[0])), src)
                dp = ps[i] - ps[i - 1]
                return ("b{} {} €/kW/an × (PS_{} {} − PS_{} {}) kW = {} €/an".format(
                    i + 1, n(b[i]), noms[i], n(ps[i]), noms[i - 1], n(ps[i - 1]), n(b[i] * dp)), src)
            if ligne.startswith("= CS Fixe"):
                return self._calcul_fixe("CS", self.euro_an_CS_fixe, self.euro_CS_fixe), src
            variables = {"CS Variable Pointe": 0, "CS Variable HPH": 1, "CS Variable HCH": 2,
                         "CS Variable HPB": 3, "CS Variable HCB": 4}
            if ligne in variables and len(cc) == 5:
                i = variables[ligne]
                kwh = [f.kWh_pointe, f.kWh_HPH, f.kWh_HCH, f.kWh_HPB, f.kWh_HCB][i]
                return ("c{} {} €/kWh × {} kWh = {} €".format(i + 1, n(cc[i]), n(kwh), n(cc[i] * kwh)), src)
            if ligne.startswith("= CS Variable"):
                return "Σ c_i × kWh_i = {} €".format(n(self.euro_CS_variable)), src
            if ligne.startswith("Dépassement PS"):
                k = grille.get("coefficient_CMDPS", 0.04)
                if c.domaine_tension == "HTA" and len(b) == 5:
                    dp2 = [f.depassement_PS_pointe, f.depassement_PS_HPH, f.depassement_PS_HCH,
                           f.depassement_PS_HPB, f.depassement_PS_HCB]
                    termes = ["{} × b{} {} × √{}".format(n(k), i + 1, n(b[i]), n(dp2[i]))
                              for i in range(5) if dp2[i]]
                    return ("Σ k × b_i × √(ΣΔP²_i) = " + (" + ".join(termes) if termes else "0")
                            + " = {} €".format(n(self.euro_mois_CMDPS)), src)
                if c.domaine_tension == "BT > 36 kVA":
                    return ("{} €/h × {} h = {} €".format(n(k), n(f.heures_depassement),
                                                         n(self.euro_mois_CMDPS)), src)
                return "= {} €".format(n(self.euro_mois_CMDPS)), src
            if ligne.startswith("Alimentation secours"):
                an = ("{} €/cellule × {} + {} €/km × {} km aérien + {} €/km × {} km souterrain = {} €/an".format(
                    n(grille.get("euro_cellules", 0)), n(c.nb_cellules_secours),
                    n(grille.get("euro_km_aerien", 0)), n(c.km_secours_aerien),
                    n(grille.get("euro_km_souterrain", 0)), n(c.km_secours_souterrain),
                    n(self.euro_an_CACS)))
                return (an + " ; " + self._calcul_fixe("CACS", self.euro_an_CACS, self.euro_CACS),
                        self._source_grille("source_CACS"))
            if ligne.startswith("Énergie réactive"):
                return ("{} kvarh au-delà de la franchise = {} €".format(
                    n(self.kvarh_factures), n(self.euro_CER)),
                    "CRE, délibération n° 2025-78, § 5.2.1.15 p. 165")
            if ligne.startswith("= TOTAL TURPE"):
                return ("{} + {} + {} + {} + {} + {}{} = {} €".format(
                    n(self.euro_CG), n(self.euro_CC), n(self.euro_CS_fixe), n(self.euro_CS_variable),
                    n(self.euro_mois_CMDPS), n(self.euro_CACS),
                    " + " + n(self.euro_CER) if self.euro_CER else "", n(self.euro_TURPE)), src)
            return "", src
        if section == "Taxes et contributions":
            if ligne.startswith("CTA"):
                return ("(CG {} + CC {} + CS_fixe {} + CACS {}) = {} € × {:.2f} % = {} €".format(
                    n(self.euro_CG), n(self.euro_CC), n(self.euro_CS_fixe), n(self.euro_CACS),
                    n(self.euro_eligible_CTA), self.taux_CTA_applique * 100, n(self.euro_CTA)),
                    grille.get("source_CTA") or "taux selon la date (TAUX_CTA_DISTRIBUTION)")
            if ligne.startswith("TICFE"):
                return ("{} kWh × {} €/kWh = {} €".format(
                    n(self.kWh_Total), n(self.c_euro_kwh_CSPE_TICFE_applique), n(self.euro_CSPE_TICFE)),
                    "accise : " + getattr(self, "source_accise", "") + (
                        " ; " + ACCISE_SOURCE + " ; " + " + ".join(
                            "{} au {} : {:.2f} €/MWh{}".format(
                                a, b, t, ACCISE_PROLONGE if lib.endswith(ACCISE_PROLONGE) else "")
                            for a, b, t, lib in self.accise_morceaux)
                        if getattr(self, "accise_morceaux", None) and self.source_accise.startswith("tarif")
                        else ""))
            if ligne.startswith("= TOTAL TAXES"):
                return ("{} + {} = {} €".format(n(self.euro_CTA), n(self.euro_CSPE_TICFE),
                                                n(self.euro_taxes_contrib)), "")
            return "", ""
        if section == "Totaux":
            synthese = {"Fourniture": self.euro_fourniture, "Acheminement (TURPE)": self.euro_TURPE,
                        "Taxes et contributions": self.euro_taxes_contrib}
            if ligne in synthese:
                return "= {} € (section {})".format(n(synthese[ligne]), ligne), ""
            if ligne == "= Total HTVA":
                return ("{} + {} + {} = {} €".format(n(self.euro_fourniture), n(self.euro_TURPE),
                                                     n(self.euro_taxes_contrib), n(self.euro_total)), "")
            if ligne == "TVA 20%" and self.euro_total:
                return "{} € × 20 % = {} €".format(n(self.euro_total), n(self.euro_total * 0.2)), ""
            if ligne == "= Total TTC" and self.euro_total:
                return "{} € × 1,2 = {} €".format(n(self.euro_total), n(self.euro_total * 1.2)), ""
            mwh = self.kWh_Total / 1000.0 if self.kWh_Total else 0
            parts = {"Coût HTVA": self.euro_total, "Coût fourniture": self.euro_fourniture,
                     "Coût distribution": self.euro_TURPE, "Coût taxes": self.euro_taxes_contrib}
            for cle, val in parts.items():
                if ligne.startswith(cle) and mwh:
                    return "{} € / {} MWh = {} €/MWh".format(n(val), n(mwh), n(val / mwh)), ""
            return "", ""
        if section == "Annuel":
            if ligne.startswith("Composante de soutirage"):
                return ("{} + {} = {} €/an".format(n(self.euro_an_CS_fixe), n(self.euro_CS_variable),
                                                   n(self.euro_an_CS)), src)
            if ligne == "TURPE annuel":
                return ("CG {} + CC {} + CS_fixe {} + 12 × CS_variable {} + 12 × CMDPS {} + CACS {} = {} €/an".format(
                    n(self.euro_an_CG), n(self.euro_an_CC), n(self.euro_an_CS_fixe),
                    n(self.euro_CS_variable), n(self.euro_mois_CMDPS),
                    n(self.euro_an_CACS), n(self.euro_an_TURPE)), src)
            if ligne == "CTA annuelle":
                return ("CTA {} € / {} j × 365 = {} €/an".format(n(self.euro_CTA), self.nb_jour,
                                                                n(self.euro_an_CTA)), "")
            if ligne.startswith("= TURPE + CTA"):
                return ("{} + {} = {} €/an".format(n(self.euro_an_TURPE), n(self.euro_an_CTA),
                                                   n(self.euro_an_TURPE_CTA)), "")
        return "", ""

    # ------------------------------------------------------------------
    # Simulation d'un changement de puissances souscrites
    # ------------------------------------------------------------------

    POSTES_PS = ("PS_pointe", "PS_HPH", "PS_HCH", "PS_HPB", "PS_HCB")

    #: Composantes comparées avant / après dans ``df_comparaison_PS`` : (libellé, attribut).
    COMPOSANTES_COMPARAISON = (
        ("Gestion (CG)", "euro_CG"),
        ("Comptage (CC)", "euro_CC"),
        ("Soutirage fixe (CS fixe)", "euro_CS_fixe"),
        ("Soutirage variable (CS variable)", "euro_CS_variable"),
        ("Dépassements (CMDPS)", "euro_mois_CMDPS"),
        ("Secours (CACS)", "euro_CACS"),
        ("= TURPE de la période", "euro_TURPE"),
        ("CTA", "euro_CTA"),
        ("Accise (TICFE)", "euro_CSPE_TICFE"),
        ("Fourniture", "euro_fourniture"),
        ("= Total HTVA de la période", "euro_total"),
        ("Soutirage fixe annuel (€/an)", "euro_an_CS_fixe"),
        ("TURPE annuel (€/an)", "euro_an_TURPE"),
        ("= TURPE + CTA annuel (€/an)", "euro_an_TURPE_CTA"),
    )
    POSTES_COURBE = ("pointe", "HPH", "HCH", "HPB", "HCB")

    def _depassements_de_la_courbe(self, contrat, courbe_10min):
        """Dépassements d'un contrat tirés d'une courbe au pas de 10 minutes.

        HTA : ΣΔP² par poste, ΔP = max(0, P − PS_poste) à chaque pas de 10 min
        (CMDPS = Σ 0,04 × b_i × √ΣΔP², CRE n° 2025-78 p. 153).
        BT > 36 kVA : durée de dépassement h en heures, pas de 10 min = 1/6 h
        (CMDPS = α × h, CRE n° 2025-78 p. 156).
        """
        dep = {}
        heures = 0.0
        for poste in self.POSTES_COURBE:
            valeurs = courbe_10min.get(poste)
            ps = getattr(contrat, "PS_" + poste, None)
            if valeurs is None or ps is None:
                dep["depassement_PS_" + poste] = 0
                continue
            ecarts = [max(0.0, float(v) - ps) for v in valeurs]
            dep["depassement_PS_" + poste] = round(sum(e * e for e in ecarts), 6)
            heures += sum(1 for e in ecarts if e > 0) / 6.0
        dep["heures_depassement"] = round(heures, 6)
        return dep

    def simuler_puissances_souscrites(self, variations=(-0.20, -0.10, 0.10, 0.20), scenarios=None,
                                      courbe_10min=None, hausses_kW=()):
        """Impact d'une hausse ou d'une baisse des puissances souscrites sur la facture.

        Recalcule la même facture (mêmes kWh, même période, même grille) avec
        d'autres puissances souscrites, et compare chaque scénario au contrat
        actuel.

        Parameters
        ----------
        variations : iterable de float
            Variations relatives appliquées à **toutes** les puissances
            (``0.10`` = +10 %, ``-0.10`` = −10 %). Arrondi au kW (les puissances
            se souscrivent par multiples de 1 kW, CRE n° 2025-78, HTA p. 150).
            ``()`` pour aucune.
        scenarios : dict, optionnel
            ``{"nom": {"PS_HPB": 1100, "PS_HCB": 1200}, ...}`` : puissances
            imposées poste par poste ; les postes absents gardent la valeur du
            contrat.
        courbe_10min : dict, optionnel
            Puissances moyennes **au pas de 10 minutes** (kW) mesurées pendant
            la période, par poste : ``{"pointe": [...], "HPH": [...], "HCH":
            [...], "HPB": [...], "HCB": [...]}`` (courbe de charge Enedis
            ventilée par poste horaire). Les dépassements sont alors
            **recalculés pour chaque scénario**, contrat actuel compris
            (voir :meth:`_depassements_de_la_courbe`) : une hausse de puissance
            fait baisser la CMDPS.
        hausses_kW : iterable de float
            Hausses **en kW** ajoutées à toutes les puissances souscrites :
            ``(500,)`` = scénario « +500 kW ». Une baisse est une valeur négative
            : ``(-200,)`` = « -200 kW » (une puissance qui deviendrait négative
            lève ``ValueError``). ``()`` pour aucune.

        Returns
        -------
        pandas.DataFrame
            Une ligne par scénario (le contrat actuel en premier) : puissances,
            soutirage fixe annuel, CMDPS, TURPE et CTA de la période, total
            HTVA, TURPE + CTA annuel, écarts au contrat actuel (€ et %). Aussi
            rangé dans ``self.df_simulation_PS``. Le comparatif avant / après
            **par composante** (valeur, Δ €, Δ %) est dans
            ``self.df_comparaison_PS``.

        Limites (déclarées, pas approchées)
        -----------------------------------
        - Sans ``courbe_10min``, la **CMDPS** reste celle saisie pour le contrat
          actuel : les dépassements d'une autre puissance ne sont pas connus.
          Pour un scénario, passez-les dans ``scenarios`` (clés
          ``depassement_PS_pointe`` … ``depassement_PS_HCB`` en ΣΔP², ou
          ``heures_depassement`` en BT > 36 kVA). La colonne « CMDPS » dit
          laquelle a été retenue.
        - Le plafonnement de la CMDPS sur demande au GRD (CRE n° 2025-78
          p. 156, BT > 36 kVA) n'est pas appliqué.
        - Les puissances doivent rester croissantes (P_pointe ≤ P_HPH ≤ … ≤
          P_HCB, HTA et BT > 36 kVA ; « Pi+1 ≥ Pi », CRE n° 2025-78 p. 150) :
          un scénario qui l'enfreint lève ``ValueError``.
        """
        if getattr(self, "euro_TURPE", None) is None:
            self._calculer_facture()
        cles_dep = ("depassement_PS_pointe", "depassement_PS_HPH", "depassement_PS_HCH",
                    "depassement_PS_HPB", "depassement_PS_HCB", "heures_depassement")
        if courbe_10min is not None:
            inconnus = [k for k in courbe_10min if k not in self.POSTES_COURBE]
            if inconnus:
                raise ValueError("courbe_10min : postes inconnus {} (attendus {}).".format(
                    inconnus, self.POSTES_COURBE))
        a_simuler = [("Contrat actuel", {})]
        for v in variations or ():
            a_simuler.append(("{:+.0f} %".format(v * 100),
                              {k: round(getattr(self.contrat, k) * (1 + v))
                               for k in self.POSTES_PS if getattr(self.contrat, k) is not None}))
        for x in hausses_kW or ():
            negatives = {k: getattr(self.contrat, k) + x for k in self.POSTES_PS
                         if getattr(self.contrat, k) is not None and getattr(self.contrat, k) + x < 0}
            if negatives:
                raise ValueError("Baisse de {:g} kW : puissances souscrites négatives {}.".format(
                    -x, negatives))
            a_simuler.append(("{:+g} kW".format(x),
                              {k: getattr(self.contrat, k) + x
                               for k in self.POSTES_PS if getattr(self.contrat, k) is not None}))
        for nom, ps in (scenarios or {}).items():
            a_simuler.append((nom, dict(ps)))

        lignes = []
        calculs = []
        reference = None
        for nom, modifs in a_simuler:
            contrat = copy.deepcopy(self.contrat)
            facture = copy.deepcopy(self.facture)
            inconnues = [k for k in modifs if k not in self.POSTES_PS and k not in cles_dep
                         and k != "version_utilisation"]
            if inconnues:
                raise ValueError("Scénario {!r} : clés inconnues {}.".format(nom, inconnues))
            for k, v in modifs.items():
                if k in self.POSTES_PS or k == "version_utilisation":
                    setattr(contrat, k, v)
            # Scénario identique au contrat (contrat actuel, hausse de 0 kW) et sans
            # courbe : la facture déjà calculée est réutilisée telle quelle.
            identique = (courbe_10min is None
                         and all(getattr(self.contrat, k) == v for k, v in modifs.items()))
            ps = [getattr(contrat, k) for k in self.POSTES_PS]
            if (not identique and contrat.domaine_tension in ("HTA", "BT > 36 kVA")
                    and None not in ps):
                if any(ps[i + 1] < ps[i] for i in range(4)):
                    raise ValueError(
                        "Scénario {!r} : puissances {} non croissantes (P_pointe ≤ P_HPH ≤ P_HCH ≤ "
                        "P_HPB ≤ P_HCB exigé).".format(nom, dict(zip(self.POSTES_PS, ps))))
            if any(k in modifs for k in cles_dep):
                origine_cmdps = "saisie du scénario"
            elif courbe_10min is not None:
                origine_cmdps = "recalculée (courbe 10 min)"
                for k, v in self._depassements_de_la_courbe(contrat, courbe_10min).items():
                    setattr(facture, k, v)
            else:
                origine_cmdps = "celle du contrat actuel"
            for k, v in modifs.items():
                if k in cles_dep:
                    setattr(facture, k, v)
            if identique:
                calc = self
            else:
                calc = TurpeCalculator(contrat, copy.deepcopy(self.tarif), facture)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", AcciseNonVerifieeWarning)
                    calc._calculer_facture()
            calculs.append((nom, calc))
            ligne = {"Scénario": nom}
            ligne.update({k: getattr(contrat, k) for k in self.POSTES_PS})
            ligne.update({
                "CS fixe annuel (€/an)": calc.euro_an_CS_fixe,
                "CMDPS (€)": calc.euro_mois_CMDPS,
                "CMDPS": origine_cmdps,
                "TURPE période (€)": calc.euro_TURPE,
                "CTA période (€)": calc.euro_CTA,
                "Total HTVA (€)": calc.euro_total,
                "TURPE + CTA annuel (€/an)": calc.euro_an_TURPE_CTA,
            })
            if reference is None:
                reference = ligne
            for cle in ("TURPE période (€)", "Total HTVA (€)", "TURPE + CTA annuel (€/an)"):
                ecart = round(ligne[cle] - reference[cle], 2)
                ligne["Écart " + cle] = ecart
            ligne["Écart TURPE + CTA annuel (%)"] = (
                round(100 * ligne["Écart TURPE + CTA annuel (€/an)"] / reference["TURPE + CTA annuel (€/an)"], 2)
                if reference["TURPE + CTA annuel (€/an)"] else None)
            lignes.append(ligne)
        self.df_simulation_PS = pd.DataFrame(lignes)
        self.df_comparaison_PS = self._comparaison_avant_apres(calculs)
        self.df_postes_PS = self._comparaison_par_poste(calculs)
        self._ajouter_section_simulation_df(calculs)
        return self.df_simulation_PS

    def _ajouter_section_simulation_df(self, calculs):
        """Simulation des puissances souscrites **en colonnes** de ``self.df``, sur les
        mêmes lignes que la facture : pour chaque scénario ``nom`` (ex. « +500 kW »),

        * ``Entrée(s) [nom]`` : entrée du scénario, seulement quand elle diffère (PS, kW
          des tranches de CS fixe…) ;
        * ``Résultat [nom]`` et ``Annuel [nom]`` : montants recalculés ;
        * ``Δ Résultat [nom]`` et ``Δ Annuel [nom]`` : scénario − facture ;
        * ``Effet [nom]`` : « hausse du coût », « baisse du coût » ou « inchangé »
          (lignes chiffrées seulement).

        Colonnes remplacées à chaque simulation. Un scénario identique au contrat
        (hausse de 0 kW, défaut) n'ajoute rien : ``df`` reste celui de la facture seule,
        au bit près."""
        base = getattr(self, "_df_facture", None)
        if base is None:
            return
        calculs = [(nom, calc) for nom, calc in calculs[1:] if calc is not self]
        if not calculs:
            self.df = base
            return

        def cles(df):
            k = df["Section"].astype(str) + "" + df["Ligne"].astype(str)
            return k + "" + k.groupby(k).cumcount().astype(str)

        def nombre(x):
            return isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, bool)                 and x == x

        def delta(a, b):
            return round(float(b) - float(a), 2) if nombre(a) and nombre(b) else ""

        def effet(d):
            if d == "":
                return None
            return "inchangé" if d == 0 else ("hausse du coût" if d > 0 else "baisse du coût")

        df = base.copy()
        k0 = cles(df)
        for nom, calc in calculs:
            sim = getattr(calc, "_df_facture", None)
            if sim is None:
                continue
            sim = sim.set_index(cles(sim))
            ent, res, ann, dres, dann, eff = [], [], [], [], [], []
            for cle, (_, r) in zip(k0, df.iterrows()):
                if cle not in sim.index:
                    ent.append(""); res.append(""); ann.append(""); dres.append(""); dann.append("")
                    eff.append("")
                    continue
                s_ = sim.loc[cle]
                ent.append(s_["Entrée(s)"] if s_["Entrée(s)"] != r["Entrée(s)"] else "")
                res.append(s_["Résultat"])
                ann.append(s_["Annuel"])
                d_r, d_a = delta(r["Résultat"], s_["Résultat"]), delta(r["Annuel"], s_["Annuel"])
                dres.append(d_r)
                dann.append(d_a)
                e = effet(d_r)
                e_a = effet(d_a)
                if e in (None, "inchangé") and e_a is not None:
                    e = e_a
                eff.append(e or "")
            df["Entrée(s) [{}]".format(nom)] = ent
            df["Résultat [{}]".format(nom)] = res
            df["Annuel [{}]".format(nom)] = ann
            df["Δ Résultat [{}]".format(nom)] = dres
            df["Δ Annuel [{}]".format(nom)] = dann
            df["Effet [{}]".format(nom)] = eff
        self.df = df

    def _detail_par_poste(self, calc):
        """Par poste horaire : PS, part fixe annuelle b_i × (P_i − P_i−1), c_i en €/MWh, kWh, montant variable."""
        c, f = calc.contrat, calc.facture
        grille = calc.segments[-1][2]
        b = list(grille.get("b") or [])
        cc = list(grille.get("c") or [])
        postes = ["Pointe", "HPH", "HCH", "HPB", "HCB"]
        ps = [c.PS_pointe, c.PS_HPH, c.PS_HCH, c.PS_HPB, c.PS_HCB]
        kwh = [f.kWh_pointe, f.kWh_HPH, f.kWh_HCH, f.kWh_HPB, f.kWh_HCB]
        if len(b) == 4:          # BT : pas de poste de pointe
            postes, ps, kwh = postes[1:], ps[1:], kwh[1:]
        lignes = []
        precedent = 0
        for i, poste in enumerate(postes):
            p_i = ps[i] or 0
            b_i = b[i] if i < len(b) else (b[0] if len(b) == 1 else 0)
            # une grille à b unique (SDT) facture b × P sur le premier poste seulement
            fixe = b_i * (p_i - precedent) if len(b) > 1 or i == 0 else 0.0
            c_i = cc[i] if i < len(cc) else (cc[0] if len(cc) == 1 else 0)
            e = kwh[i] or 0
            lignes.append({"poste": poste, "PS (kW)": p_i, "b (€/kW/an)": b_i,
                           "fixe annuel (€/an)": round(fixe, 2),
                           "c (€/MWh)": round(c_i * 1000, 4), "MWh": round(e / 1000, 3),
                           "variable (€)": round(c_i * e, 2)})
            precedent = p_i
        return lignes

    def _comparaison_par_poste(self, calculs):
        """Tableau par poste horaire : avant / après et deltas (fixe annuel en €/an, prix variable en €/MWh)."""
        nom_ref, ref = calculs[0]
        base = self._detail_par_poste(ref)
        tableau = {"Poste": [l["poste"] for l in base] + ["Total"]}

        def total(lignes, cle):
            return round(sum(l[cle] for l in lignes), 2)

        tableau["PS avant (kW)"] = [l["PS (kW)"] for l in base] + [""]
        tableau["Fixe annuel avant (€/an)"] = [l["fixe annuel (€/an)"] for l in base] + [total(base, "fixe annuel (€/an)")]
        tableau["Prix variable avant (€/MWh)"] = [l["c (€/MWh)"] for l in base] + [
            round(1000 * total(base, "variable (€)") / (1000 * total(base, "MWh")), 4) if total(base, "MWh") else None]
        for nom, calc in calculs[1:]:
            apres = self._detail_par_poste(calc)
            tableau["PS après ({}) (kW)".format(nom)] = [l["PS (kW)"] for l in apres] + [""]
            tableau["Fixe annuel après ({}) (€/an)".format(nom)] = (
                [l["fixe annuel (€/an)"] for l in apres] + [total(apres, "fixe annuel (€/an)")])
            tableau["Δ fixe annuel ({}) (€/an)".format(nom)] = (
                [round(a["fixe annuel (€/an)"] - b["fixe annuel (€/an)"], 2) for a, b in zip(apres, base)]
                + [round(total(apres, "fixe annuel (€/an)") - total(base, "fixe annuel (€/an)"), 2)])
            prix_moy = (round(1000 * total(apres, "variable (€)") / (1000 * total(apres, "MWh")), 4)
                        if total(apres, "MWh") else None)
            tableau["Prix variable après ({}) (€/MWh)".format(nom)] = [l["c (€/MWh)"] for l in apres] + [prix_moy]
            tableau["Δ prix variable ({}) (€/MWh)".format(nom)] = (
                [round(a["c (€/MWh)"] - b["c (€/MWh)"], 4) for a, b in zip(apres, base)]
                + [round(prix_moy - tableau["Prix variable avant (€/MWh)"][-1], 4)
                   if prix_moy is not None and tableau["Prix variable avant (€/MWh)"][-1] is not None else None])
        return pd.DataFrame(tableau)

    def afficher_etude_PS(self, variations=(0.10, 0.20), scenarios=None, courbe_10min=None,
                          hausses_kW=()):
        """Imprime l'étude de changement de puissance souscrite : synthèse, comparatif par
        composante (avant, après, Δ € et Δ %) et détail par poste horaire (part fixe annuelle
        en €/an, prix variable en €/MWh, et leurs deltas). Renvoie les trois tableaux."""
        sim = self.simuler_puissances_souscrites(variations=variations, scenarios=scenarios,
                                                 courbe_10min=courbe_10min, hausses_kW=hausses_kW)
        with pd.option_context("display.width", 250, "display.max_columns", 50,
                               "display.max_colwidth", 40):
            print("=== Synthèse par scénario ===")
            print(sim.set_index("Scénario").T.to_string())
            print()
            print("=== Comparatif avant / après par composante ===")
            print(self.df_comparaison_PS.to_string(index=False))
            print()
            print("=== Par poste horaire : part fixe annuelle et prix variable ===")
            print(self.df_postes_PS.set_index("Poste").T.to_string())
        return sim, self.df_comparaison_PS, self.df_postes_PS

    def _comparaison_avant_apres(self, calculs):
        """Tableau composante par composante : contrat actuel, puis chaque scénario avec Δ € et Δ %."""
        nom_ref, ref = calculs[0]
        tableau = {"Composante": [lib for lib, _ in self.COMPOSANTES_COMPARAISON]}
        tableau["Avant ({})".format(nom_ref)] = [
            round(getattr(ref, att, 0) or 0, 2) for _, att in self.COMPOSANTES_COMPARAISON]
        for nom, calc in calculs[1:]:
            apres, delta, pct = [], [], []
            for _, att in self.COMPOSANTES_COMPARAISON:
                v0 = getattr(ref, att, 0) or 0
                v1 = getattr(calc, att, 0) or 0
                apres.append(round(v1, 2))
                delta.append(round(v1 - v0, 2))
                pct.append(round(100 * (v1 - v0) / v0, 2) if v0 else None)
            tableau["Après ({})".format(nom)] = apres
            tableau["Δ € ({})".format(nom)] = delta
            tableau["Δ % ({})".format(nom)] = pct
        return pd.DataFrame(tableau)

    def get_dataframes(self):
        """Retourne un dictionnaire de tous les DataFrames sections."""
        return {
            "df_contrat": getattr(self, "df_contrat", None),
            "df_fourniture_detail": getattr(self, "df_fourniture_detail", None),
            "df_acheminement": getattr(self, "df_acheminement", None),
            "df_taxes": getattr(self, "df_taxes", None),
            "df_totaux": getattr(self, "df_totaux", None),
            "df": getattr(self, "df", None),
            "df_simulation_PS": getattr(self, "df_simulation_PS", None),
            "df_comparaison_PS": getattr(self, "df_comparaison_PS", None),
            "df_postes_PS": getattr(self, "df_postes_PS", None),
        }

    def __repr__(self):
        if self.df_totaux is not None:
            return self.df_totaux.to_string()
        return f"TurpeCalculator(calculated={self.euro_TURPE is not None})"

    def plot(self, title="Facture d'Électricité en € HTVA", figsize=(8, 6)):
        # Vérification des données nécessaires
        if self.euro_fourniture is None or self.euro_TURPE is None or self.euro_taxes_contrib is None:
            logger.warning("Certaines composantes nécessaires au graphique ne sont pas définies.")
            return

        labels = ['Fourniture', 'Distribution (TURPE)', 'Taxes et Contributions']
        values = [self.euro_fourniture, self.euro_TURPE, self.euro_taxes_contrib]
        colors = ['#4CAF50', '#2196F3', '#FFC107']  # Vert, Bleu, Jaune

        total = sum(values)

        fig, ax = plt.subplots(figsize=figsize)

        wedges, texts, autotexts = ax.pie(
            values,
            labels=None,  # Pas de labels autour du cercle
            autopct='%1.1f%%',
            startangle=90,
            colors=colors,
            wedgeprops=dict(width=0.4, edgecolor='w'),
            pctdistance=0.8,
            textprops={'fontsize': 12}
        )

        ax.axis('equal')  # Cercle parfait
        plt.title(title, fontsize=12, pad=16)

        # Ajout du total au centre du donut
        ax.text(0, 0, f"{total:,.2f} €", ha='center', va='center', fontsize=14, fontweight='bold')

        # Positionnement de la légende en bas à gauche du donut
        y_start = -0.05  # plus bas dans l'axe (peut être négatif)
        y_step = 0.07    # plus petit pour réduire l'espacement
        x_rect = -0.12   # carré un peu plus à gauche
        x_text = -0.05   # texte un peu plus à gauche aussi

        for i, (label, val, color) in enumerate(zip(labels, values, colors)):
            y = y_start - i * y_step
            rect = Rectangle((x_rect, y - 0.02), 0.04, 0.04, facecolor=color, transform=ax.transAxes, clip_on=False)
            ax.add_patch(rect)
            ax.text(x_text, y, f"{label} : {val:,.2f} €",
                    transform=ax.transAxes,
                    ha='left', va='center',
                    fontsize=11, weight='bold')

        plt.tight_layout()
        plt.show()



    def plot_detail(self, title="Détail des Composantes de la Facture d'Électricité", figsize=(16, 6)):
        # Vérification des données nécessaires
        necessary_attrs = [
            'euro_HPB', 'euro_HCB', 'euro_HPH', 'euro_HCH', 'euro_pointe', 'euro_capacite', 'euro_abonnement', 'euro_ARENH',
            'euro_CG', 'euro_CC', 'euro_CS_fixe', 'euro_CS_variable', 'euro_CACS',
            'euro_CSPE_TICFE', 'euro_CSPE_TICFE', 'euro_CTA'
        ]
        for attr in necessary_attrs:
            if getattr(self, attr, None) is None:
                logger.warning("Attribut %s non défini.", attr)
                return

        # === Fourniture ===
        fourniture_labels = ['HPB', 'HCB', 'HPH', 'HCH', 'Pointe', 'Capacité', 'Abonnement', 'ARENH (déduction)']
        fourniture_values = [
            self.euro_HPB,
            self.euro_HCB,
            self.euro_HPH,
            self.euro_HCH,
            self.euro_pointe,
            self.euro_capacite,
            self.euro_abonnement,
            self.euro_ARENH
        ]

        # === Distribution (TURPE) ===
        turpe_labels = ['Gestion (CG)', 'Comptage (CC)', 'Soutirage Fixe', 'Soutirage Variable', 'CMDPS', 'Alimentation Secours']
        turpe_values = [
            self.euro_CG,
            self.euro_CC,
            self.euro_CS_fixe,
            self.euro_CS_variable,
            self.euro_mois_CMDPS,
            self.euro_CACS
        ]

        # === Taxes et Contributions ===
        taxes_labels = ['TICFE/CSPE', 'CTA']
        taxes_values = [
            self.euro_CSPE_TICFE,
            self.euro_CTA
        ]

        fig, axs = plt.subplots(1, 3, figsize=figsize)

        def plot_waterfall(ax, labels, values, title):
            cum_values = [0]
            for v in values:
                cum_values.append(cum_values[-1] + v)

            colors = ['green' if v >= 0 else 'red' for v in values]
            for i, (label, val) in enumerate(zip(labels, values)):
                ax.bar(i, val, bottom=cum_values[i], color=colors[i], edgecolor='black')
                y_text = cum_values[i] + val / 2
                ax.text(i, y_text, f"{val:.2f} €", ha='center', va='center', fontsize=9,
                        color='black' if abs(val) > 20 else 'black')

            total = sum(values)

            ax.set_xticks(range(len(labels)))
            ax.set_xticklabels(labels, rotation=45, ha='right')
            ax.axhline(0, color='black', linewidth=0.8)
            ax.set_title(f"{title}\nTotal : {total:.2f} €", fontsize=12)
            ax.grid(axis='y', linestyle='--', alpha=0.5)

        # Tracer les 3 cascades
        plot_waterfall(axs[0], fourniture_labels, fourniture_values, "Fourniture")
        plot_waterfall(axs[1], turpe_labels, turpe_values, "Distribution (TURPE)")
        plot_waterfall(axs[2], taxes_labels, taxes_values, "Taxes et Contributions")

        plt.suptitle(title, fontsize=16, y=0.97)
        plt.tight_layout(rect=[0, 0, 1, 0.93])
        plt.show()


######################Fonctions pour le calcul du TURPE#######################################""
    def calculate_euro_an_CS_fixe(self, coeff, contrat):
        b = coeff.get("b")

        if len(b) == 1:
            # SDT (Sans Différenciation Temporelle) : CS_fixe = a2 × PS_global
            ps_global = getattr(contrat, 'PS_pointe', 0) or getattr(contrat, 'PS_HPH', 0) or 0
            self.euro_an_CS_fixe = round(b[0] * ps_global, 2)
        elif len(b) < 5:
            self.euro_an_CS_fixe = round(
                b[0] * contrat.PS_HPH +
                b[1] * (contrat.PS_HCH - contrat.PS_HPH) +
                b[2] * (contrat.PS_HPB - contrat.PS_HCH) +
                b[3] * (contrat.PS_HCB - contrat.PS_HPB),
                2
            )
        else:
            # Grille à 5 classes (Pointe, HPH, HCH, HPB, HCB) : les 5 puissances sont
            # nécessaires. Avant le 29/10/2026, une PS absente (contrat BT > 36 kVA sans
            # PS de pointe face aux grilles TURPE 4 BT > 36 kVA LU à 5 classes) levait un
            # TypeError sur None (29 factures réelles 2015-2016 du rejeu historique).
            manquantes = [p for p in ("PS_pointe", "PS_HPH", "PS_HCH", "PS_HPB", "PS_HCB")
                          if getattr(contrat, p, None) is None]
            if manquantes:
                raise ValueError(
                    "La grille {} {} {} a 5 classes temporelles (Pointe, HPH, HCH, HPB, HCB), "
                    "mais le contrat n'a pas de puissance souscrite pour : {}. Renseignez-la "
                    "(sans poste de pointe au contrat, la PS de pointe est celle des heures "
                    "pleines d'hiver).".format(coeff.get("TURPE", ""), contrat.domaine_tension,
                                               contrat.version_utilisation, ", ".join(manquantes)))
            self.euro_an_CS_fixe = round(
                b[0] * contrat.PS_pointe +
                b[1] * (contrat.PS_HPH - contrat.PS_pointe) +
                b[2] * (contrat.PS_HCH - contrat.PS_HPH) +
                b[3] * (contrat.PS_HPB - contrat.PS_HCH) +
                b[4] * (contrat.PS_HCB - contrat.PS_HPB), 2)
        
            _trace("euro_an_CS_fixe =",self.euro_an_CS_fixe," = ",b[0],"*", contrat.PS_pointe,"+",b[1], "* (",contrat.PS_HPH, "-", contrat.PS_pointe,")+",b[2], 
                "* (",contrat.PS_HCH, "-" ,contrat.PS_HPH,") +", b[3], "* (",contrat.PS_HPB, "-" ,contrat.PS_HCH,") +",  b[4], "* (",contrat.PS_HCB, "-" ,contrat.PS_HPB,")"         
                )


    def calculate_euro_CS_variable(self, coeff, facture):
        c = coeff.get("c")

        if len(c) == 1:
            # SDT (Sans Différenciation Temporelle) : CS_var = c × kWh_total
            kWh_total = (facture.kWh_pointe + facture.kWh_HPH + facture.kWh_HCH
                         + facture.kWh_HPB + facture.kWh_HCB)
            self.euro_CS_variable_pointe = 0.0
            self.euro_CS_variable_HPH = 0.0
            self.euro_CS_variable_HCH = 0.0
            self.euro_CS_variable_HPB = 0.0
            self.euro_CS_variable_HCB = 0.0
            self.euro_CS_variable = round(c[0] * kWh_total, 2)

        elif len(c) < 5:
            # Grille à 4 classes temporelles (HPH, HCH, HPB, HCB) : pas de poste
            # Pointe. Avant le 28/09/2026, kWh_pointe était facturé en fourniture
            # et ignoré en silence par le CS variable.
            if facture.kWh_pointe:
                raise ValueError(
                    "La grille {} {} {} a {} classes temporelles (HPH, HCH, HPB, HCB) et pas "
                    "de poste Pointe, mais kWh_pointe = {} : le TURPE ne peut pas l'acheminer. "
                    "Répartissez ces kWh sur les postes de la grille (la pointe tombe en heures "
                    "pleines d'hiver, HPH).".format(
                        coeff.get("TURPE", ""), self.contrat.domaine_tension,
                        self.contrat.version_utilisation, len(c), facture.kWh_pointe))
            self.euro_CS_variable_pointe = 0.0
            self.euro_CS_variable_HPH = round(c[0] * facture.kWh_HPH, 2)
            self.euro_CS_variable_HCH = round(c[1] * facture.kWh_HCH, 2)
            self.euro_CS_variable_HPB = round(c[2] * facture.kWh_HPB, 2)
            self.euro_CS_variable_HCB = round(c[3] * facture.kWh_HCB, 2)

            self.euro_CS_variable = (
                + self.euro_CS_variable_HPH
                + self.euro_CS_variable_HCH
                + self.euro_CS_variable_HPB
                + self.euro_CS_variable_HCB
            )

        else:
            self.euro_CS_variable_pointe = round(c[0] * facture.kWh_pointe, 2)
            self.euro_CS_variable_HPH = round(c[1] * facture.kWh_HPH, 2)
            self.euro_CS_variable_HCH = round(c[2] * facture.kWh_HCH, 2)
            self.euro_CS_variable_HPB = round(c[3] * facture.kWh_HPB, 2)
            self.euro_CS_variable_HCB = round(c[4] * facture.kWh_HCB, 2)

            self.euro_CS_variable = (
                self.euro_CS_variable_pointe
                + self.euro_CS_variable_HPH
                + self.euro_CS_variable_HCH
                + self.euro_CS_variable_HPB
                + self.euro_CS_variable_HCB
            )

            _trace("euro_CS_variable_pointe = ",self.euro_CS_variable_pointe, " = round(", c[0], " * ", facture.kWh_pointe, ", 2)"        )
            _trace("euro_CS_variable_HPH = ",self.euro_CS_variable_HPH, " = round(", c[1], " * ", facture.kWh_HPH, ", 2)"        )
            _trace("euro_CS_variable_HCH = ",self.euro_CS_variable_HCH, " = round(", c[2], " * ", facture.kWh_HCH, ", 2)"        )
            _trace("euro_CS_variable_HPB = ", self.euro_CS_variable_HPB, " = round(", c[3], " * ", facture.kWh_HPB, ", 2)"        )
            _trace("euro_CS_variable_HCB = ", self.euro_CS_variable_HCB, " = round(", c[4], " * ", facture.kWh_HCB, ", 2)"        )
            # print("euro_CS_variable = ",self.euro_CS_variable, " = (",
            #     self.euro_CS_variable_pointe,
            #     " + ",
            #     self.euro_CS_variable_HPH,
            #     " + ",
            #     self.euro_CS_variable_HCH,
            #     " + ",
            #     self.euro_CS_variable_HPB,
            #     " + ",
            #     self.euro_CS_variable_HCB,
            #     ")"
            # )

    def _calculate_CS_variable_par_segment(self):
        """Soutirage variable : chaque segment de la période à sa grille.

        Les kWh de chaque poste sont répartis entre segments au prorata des
        jours, comme sur une facture réelle (HPE du 09/07 au 09/08/2026 :
        5 166 kWh au barème de juillet + 2 022 kWh au barème d'août).
        """
        segments = getattr(self, "segments", None) or [(self.facture.start, self.facture.end, self.coeff)]
        self.cs_variable_detail = None
        if len(segments) == 1:
            self.calculate_euro_CS_variable(segments[0][2], self.facture)
            return
        champs = ("euro_CS_variable_pointe", "euro_CS_variable_HPH", "euro_CS_variable_HCH",
                  "euro_CS_variable_HPB", "euro_CS_variable_HCB")
        totaux = dict.fromkeys(champs, 0.0)
        detail = []
        postes = ("kWh_pointe", "kWh_HPH", "kWh_HCH", "kWh_HPB", "kWh_HCB")
        # kWh de chaque poste par segment. Relevé en kWh entiers : chaque segment
        # sauf le premier est arrondi à l'unité et le premier reçoit le reste —
        # le total est conservé, comme sur la facture (HPE 7 188 = 5 166 + 2 022).
        parts = [((fin - debut).days + 1) / self.nb_jour for debut, fin, _ in segments]
        kwh_segments = {}
        for poste in postes:
            total = getattr(self.facture, poste) or 0
            valeurs = [total * part for part in parts]
            if float(total).is_integer():
                suite = [round(v) for v in valeurs[1:]]
                valeurs = [total - sum(suite)] + suite
            kwh_segments[poste] = valeurs
        for rang, (debut, fin, grille) in enumerate(segments):
            morceau = copy.copy(self.facture)
            morceau.start, morceau.end = debut, fin
            for poste in postes:
                setattr(morceau, poste, kwh_segments[poste][rang])
            self.calculate_euro_CS_variable(grille, morceau)
            for champ in champs:
                totaux[champ] += getattr(self, champ, 0) or 0
            detail.append((debut, fin, grille, morceau, {champ: getattr(self, champ, 0) for champ in champs}))
        for champ, valeur in totaux.items():
            setattr(self, champ, round(valeur, 2))
        self.euro_CS_variable = round(sum(totaux.values()), 2)
        self.cs_variable_detail = detail

    def calculate_euro_mois_CMDPS(self, coeff, facture):
        """Calcul de la Composante Mensuelle des Dépassements de Puissance Souscrite.

        HTA DT : CMDPS = Σ 0.15 × k[i] × a2 × √(Σ ΔP²)  (par classe temporelle)
        HTA SDT (indicateur Pmax) : CMDPS = 0.7 × a2 × ΔPmax
        HTA SDT (10 min) : CMDPS = 0.08 × a2 × Σ ΔP²
        BT > 36 kVA : CMDPS = coefficient_CMDPS × heures_depassement
        """
        k = coeff.get("coefficient_CMDPS", 0.04)

        if self.contrat.domaine_tension == "HTA":
            b = coeff.get("b")
            # SDT : utiliser a2_sdt (coefficient CRE pour CMDPS) au lieu de b
            a2_sdt = coeff.get("a2_sdt")
            if a2_sdt is not None and len(b) == 1:
                # SDT avec indicateur de puissance maximale :
                # CMDPS = 0.7 × a2 × ΔPmax (formule CRE TURPE 4, section 6.3.2)
                delta_pmax = max(
                    facture.depassement_PS_pointe, facture.depassement_PS_HPH,
                    facture.depassement_PS_HCH, facture.depassement_PS_HPB,
                    facture.depassement_PS_HCB
                )
                euro_mois_CMDPS = round(0.7 * a2_sdt * delta_pmax, 2)
            else:
                sum_delta_P2 = [
                    facture.depassement_PS_pointe, facture.depassement_PS_HPH,
                    facture.depassement_PS_HCH, facture.depassement_PS_HPB,
                    facture.depassement_PS_HCB
                ]
                euro_mois_CMDPS = round(
                    sum(b[i] * k * (sum_delta_P2[i] ** 0.5) for i in range(len(b))), 2
                )
        elif self.contrat.domaine_tension == "BT > 36 kVA":
            euro_mois_CMDPS = round(k * facture.heures_depassement, 2)
        else:
            euro_mois_CMDPS = 0.0

        return euro_mois_CMDPS

    def calculate_nb_jour(self):
        if isinstance(self.facture.start, str):
            self.facture.start = parse(self.facture.start).date()
        if isinstance(self.facture.end, str):
            self.facture.end = parse(self.facture.end).date()
        try:
            self.nb_jour = (self.facture.end - self.facture.start).days + 1  # Calculate the number of days between start and end
        except:
            self.nb_jour = 0.0

    def _segments_ou(self, coeff):
        """Segments de la période ; un seul (``coeff``) si appelé hors de ``calculate_turpe``."""
        if not getattr(self, "segments", None):
            self.segments = [(self.facture.start, self.facture.end, coeff)]
        return self.segments

    def calculate_euro_CS_fixe(self):
        self.calculate_nb_jour()  # Appel de la méthode pour calculer le nombre de jours
        if getattr(self, "segments", None):
            def annuel(grille):
                self.calculate_euro_an_CS_fixe(grille, self.contrat)
                return self.euro_an_CS_fixe
            self.euro_CS_fixe = self._fixe(annuel, "CS")
            # Montant annuel affiché : celui de la grille du mois facturé.
            self.calculate_euro_an_CS_fixe(self.segments[-1][2], self.contrat)
        else:
            mois = self._mois_factures("CS")
            self.euro_CS_fixe = round(self.euro_an_CS_fixe * (mois / 12.0 if mois else self.nb_jour / 365.0), 2)

    def calculate_euro_CC(self,coeff):
        # Composantes fixes facturées au douzième par mois (voir _mois_factures),
        # sinon au prorata des jours, grille par grille.
        self.calculate_nb_jour()
        segments = self._segments_ou(coeff)
        self.euro_an_CC = segments[-1][2].get("euro_an_CC")
        self.euro_CC = self._fixe(lambda grille: grille.get("euro_an_CC"), "CC")

    def calculate_euro_CG(self,coeff):
        self.calculate_nb_jour()
        segments = self._segments_ou(coeff)
        self.euro_an_CG = segments[-1][2].get("euro_an_CG")
        self.euro_CG = self._fixe(lambda grille: grille.get("euro_an_CG"), "CG")

    def calculate_euro_TURPE(self):
        self.calculate_nb_jour()  # Appel de la méthode pour calculer le nombre de jours
        # Imprimez les valeurs qui étaient initialement None pour l'utilisateur
        if self.euro_an_CG is None:
            logger.warning("%s est None.", "euro_an_CG")
        if self.euro_an_CC is None:
            logger.warning("%s est None.", "euro_an_CC")
        if self.euro_an_CS_fixe is None:
            logger.warning("%s est None.", "euro_an_CS_fixe")
        if self.euro_CS_variable is None:
            logger.warning("%s est None.", "euro_CS_variable")
        if self.euro_mois_CMDPS is None:
            logger.warning("%s est None.", "euro_mois_CMDPS")
        if self.euro_an_CACS is None:
            logger.warning("%s est None.", "euro_an_CACS")
        if self.euro_an_CR is None:
            logger.warning("%s est None.", "euro_an_CR")
        if self.euro_an_CER is None:
            logger.warning("%s est None.", "euro_an_CER")
        if self.euro_an_CI is None:
            logger.warning("%s est None.", "euro_an_CI")
        if self.nb_jour is None:
            logger.warning("%s est None.", "nb_jour")

        # Assurez-vous que toutes les valeurs sont définies ou mises à 0 si elles sont None
        self.euro_an_CG = self.euro_an_CG if self.euro_an_CG is not None else 0
        self.euro_an_CC = self.euro_an_CC if self.euro_an_CC is not None else 0
        self.euro_an_CS_fixe = self.euro_an_CS_fixe if self.euro_an_CS_fixe is not None else 0
        self.euro_CS_variable = self.euro_CS_variable if self.euro_CS_variable is not None else 0
        self.euro_mois_CMDPS = self.euro_mois_CMDPS if self.euro_mois_CMDPS is not None else 0
        self.euro_an_CACS = self.euro_an_CACS if self.euro_an_CACS is not None else 0
        self.euro_an_CR = self.euro_an_CR if self.euro_an_CR is not None else 0
        self.euro_an_CER = self.euro_an_CER if self.euro_an_CER is not None else 0
        self.euro_an_CI = self.euro_an_CI if self.euro_an_CI is not None else 0
        self.nb_jour = self.nb_jour if self.nb_jour is not None else 0

        try:
            # Somme des LIGNES de df_acheminement (corrigé le 28/09/2026) : CG et
            # CC y sont au douzième pour une facture de 28 à 31 jours, alors que
            # le total les reproratisait au jour (-0,26 EUR sur l'exemple BT CU4).
            prorata = self.nb_jour / 365.0
            self.euro_TURPE= round(self.euro_CG + self.euro_CC + self.euro_CS_fixe + self.euro_CS_variable + self.euro_mois_CMDPS + self.euro_CACS + (self.euro_an_CR + self.euro_an_CER + self.euro_an_CI) * prorata + self.euro_CER, 2)
        except:
            self.euro_TURPE = None
        #print("euro_TURPE = ",self.euro_TURPE)
    
    def calculate_euro_an_TURPE(self):
        try:
            self.euro_an_TURPE=round(self.euro_an_CG+self.euro_an_CC+self.euro_an_CS_fixe+12*self.euro_CS_variable+12*self.euro_mois_CMDPS+self.euro_an_CACS+self.euro_an_CR+self.euro_an_CER+self.euro_an_CI,2) #à modifier pour trater le cas de self.euro_mois_CMDPS
            
        except:
            self.euro_an_TURPE=None

    def calculate_euro_CACS(self, coeff):
        c = self.contrat
        quantites = (("euro_cellules", c.nb_cellules_secours),
                     ("euro_km_aerien", c.km_secours_aerien),
                     ("euro_km_souterrain", c.km_secours_souterrain))

        def annuel(grille):
            # Une quantité de secours déclarée sur une grille sans tarif CACS
            # était facturée 0 sans le dire (corrigé le 09/12/2026).
            manquants = [cle for cle, q in quantites if q and grille.get(cle) is None]
            if manquants:
                raise GrilleTURPEIntrouvableError(
                    "La grille {} {} du {} n'a pas de tarif CACS ({}) alors que le contrat "
                    "déclare des cellules ou des km de secours : CACS non calculable.".format(
                        grille.get("TURPE", "?"), grille.get("domaine_tension", "?"),
                        grille.get("start_date", "?"), ", ".join(manquants)))
            return round(
                grille.get("euro_cellules", 0) * self.contrat.nb_cellules_secours +
                grille.get("euro_km_aerien", 0) * self.contrat.km_secours_aerien +
                grille.get("euro_km_souterrain", 0) * self.contrat.km_secours_souterrain, 2)
        segments = self._segments_ou(coeff)
        self.euro_an_CACS = annuel(segments[-1][2])
        self.euro_CACS = self._fixe(annuel, "CACS")
        # print("euro_CACS = ",self.euro_CACS)
        # print("euro_an_CACS = ",self.euro_an_CACS)

    def calculate_euro_CTA(self,coeff):
        self.calculate_nb_jour()  # Appel de la méthode pour calculer le nombre de jours
        # Le taux suit la DATE (TAUX_CTA_DISTRIBUTION : 21,93 % puis 15 % au
        # 01/02/2026), pas la grille. Facture au mois : taux du mois facturé ;
        # sinon moyenne des taux jour par jour.
        segments = self._segments_ou(coeff)
        if self._mois_factures():
            self.taux_CTA_applique = taux_CTA(self.facture.end, segments[-1][2])
        else:
            taux_jours = []
            for debut, fin, grille in segments:
                jour = debut
                while jour <= fin:
                    taux_jours.append(taux_CTA(jour, grille))
                    jour += timedelta(days=1)
            self.taux_CTA_applique = sum(taux_jours) / len(taux_jours) if taux_jours else coeff.get("coef_CTA")
        # euro éligible au CTA
        self.euro_eligible_CTA =(self.euro_CC + self.euro_CS_fixe + self.euro_CG+self.euro_CACS)
        self.euro_CTA = round(self.euro_eligible_CTA * self.taux_CTA_applique, 6)
        #print("euro_CTA = ",self.euro_CTA)
        self.euro_an_CTA = round(self.euro_CTA /self.nb_jour*365, 2)
    
    def calculate_euro_CSPE_TICFE(self,coeff):
        saisi = getattr(self.tarif, "c_euro_kwh_CSPE_TICFE", None)
        self.accise_morceaux = None
        if saisi is not None:
            self.c_euro_kwh_CSPE_TICFE_applique = saisi
            self.source_accise = "saisi"
        else:
            fin = self.facture.end
            fin = fin if hasattr(fin, "year") else parse(str(fin)).date()
            profil = getattr(self.contrat, "tarif_reduit_accise", None)
            if profil is not None or fin >= parse(ACCISE_TABLE_DEPUIS).date():
                if profil is not None:
                    taux, morceaux = accise_reduite_EUR_kWh(self.facture.start, fin, profil)
                    self.source_accise = "tarif réduit {} ({})".format(
                        profil, " ; ".join(sorted({m[3] for m in morceaux})))
                else:
                    cat = categorie_accise(getattr(self.contrat, "domaine_tension", ""))
                    taux, morceaux = accise_normale_EUR_kWh(self.facture.start, fin, cat)
                    self.source_accise = "tarif normal {}".format(cat)
                if any(m[3].endswith(ACCISE_PROLONGE) for m in morceaux):
                    self.source_accise += ", dernier tarif prolongé (non officiel)"
                self.c_euro_kwh_CSPE_TICFE_applique = taux
                self.accise_morceaux = morceaux
                self.euro_CSPE_TICFE = round(self.kWh_Total * taux, 2)
                self.euro_an_CSPE_TICFE = (round(self.euro_CSPE_TICFE / self.nb_jour * 365, 2)
                                           if self.nb_jour else None)
                return
            self.c_euro_kwh_CSPE_TICFE_applique = coeff.get("c_euro_kwh_CSPE_TICFE")
            self.source_accise = "grille {}, non vérifié".format(coeff.get("TURPE", ""))
            if self.kWh_Total:
                warnings.warn(
                    "Accise électricité prise dans la grille {} ({} EUR/kWh) : ce taux n'est pas "
                    "sourcé et varie d'une grille à l'autre pour une même période. Saisissez le "
                    "taux de la facture : input_Tarif(c_euro_kwh_CSPE_TICFE=...). Pour mémoire, "
                    "tarifs normaux au 01/02/2025 (impots.gouv.fr) : 0,03370 EUR/kWh ménages et "
                    "assimilés, 0,02623 PME, 0,02250 haute puissance.".format(
                        coeff.get("TURPE", "?"), self.c_euro_kwh_CSPE_TICFE_applique),
                    AcciseNonVerifieeWarning, stacklevel=4)
        self.euro_CSPE_TICFE = round(self.kWh_Total * self.c_euro_kwh_CSPE_TICFE_applique, 2)
        self.euro_an_CSPE_TICFE = round(self.euro_CSPE_TICFE / self.nb_jour * 365, 2) if self.nb_jour else None
        #print("euro_CSPE_TICFE",self.euro_CSPE_TICFE)

    # def calculate_euro_total(self):
    #     self.calculate_nb_jour()  # Appel de la méthode pour calculer le nombre de jours
    #     try:
    #         self.euro_total = round(self.euro_HPB + self.euro_HCB + self.euro_HPH + self.euro_HCH + self.euro_pointe + self.euro_ENR + self.euro_ARENH + self.euro_TURPE + self.euro_CTA + self.euro_CSPE_TICFE + self.euro_CSPE_TICFE + self.euro_capacite_pointe + self.euro_capacite_HPH, 2)
    #     except:
    #         self.euro_total = None
    #     print("euro_total = ",self.euro_total)

    def calculate_montant(self, coeff):

        # self.kWh_Total = self.facture.kWh_HPH + self.facture.kWh_HCH + self.facture.kWh_HPB + self.facture.kWh_HCB + self.facture.kWh_pointe

        # pourcentage_ENR None = option ENR sur toute la consommation (100 %).
        pourcentage_ENR = 100.0 if self.contrat.pourcentage_ENR is None else self.contrat.pourcentage_ENR
        self.kWh_ENR = (pourcentage_ENR / 100) * self.kWh_Total if self.kWh_Total else 0.0
        #print("kWh_ENR = ",self.kWh_ENR," = ","(",self.contrat.pourcentage_ENR," / 100) * ",self.kWh_Total)
        self.euro_pointe = round(self.facture.kWh_pointe * self.tarif.c_euro_kWh_pointe, 2)
        #print("euro_pointe = ",self.euro_pointe)
        self.euro_HPB = round(self.facture.kWh_HPB * self.tarif.c_euro_kWh_HPB, 2)
        #print("euro_HPB = ",self.euro_HPB)
        self.euro_HCB = round(self.facture.kWh_HCB * self.tarif.c_euro_kWh_HCB, 2)
        #print("euro_HCB = ",self.euro_HCB)
        self.euro_HPH = round(self.facture.kWh_HPH * self.tarif.c_euro_kWh_HPH, 2)
        #print("euro_HPH = ",self.euro_HPH)
        self.euro_HCH = round(self.facture.kWh_HCH * self.tarif.c_euro_kWh_HCH, 2)
        #print("euro_HCH = ",self.euro_HCH)

        # L'accise (euro_CSPE_TICFE) est calculée dans calculate_taxes_contrib ;
        # on ne réécrit plus self.tarif (l'ancien code y figeait le taux de la
        # première grille rencontrée, réutilisé ensuite pour d'autres périodes).
        #print("euro_CSPE_TICFE = ",self.euro_CSPE_TICFE)
        try:
            self.euro_capacite_pointe = round(self.facture.kWh_pointe * self.tarif.c_euro_kWh_certif_capacite_pointe, 2)
            #print("euro_capacite_pointe = ",self.euro_capacite_pointe)
        except:
            logging.getLogger(__name__).info("Erreur contournée : certificats de capacité en pointe non calculés", exc_info=True)
        self.euro_capacite_HPH = round(self.facture.kWh_HPH * self.tarif.c_euro_kWh_certif_capacite_HPH, 2)
        #print("euro_capacite_HPH = ",self.euro_capacite_HPH)
        self.euro_capacite_HCH = round(self.facture.kWh_HCH * self.tarif.c_euro_kWh_certif_capacite_HCH, 2)
        #print("euro_capacite_HCH = ",self.euro_capacite_HCH)
        self.euro_capacite_HPB = round(self.facture.kWh_HPB * self.tarif.c_euro_kWh_certif_capacite_HPB, 2)
        #print("euro_capacite_HPB = ",self.euro_capacite_HPB)
        self.euro_capacite_HCB = round(self.facture.kWh_HCB * self.tarif.c_euro_kWh_certif_capacite_HCB, 2)
        #print("euro_capacite_HCB = ",self.euro_capacite_HCB)

        self.euro_capacite = (self.euro_capacite_pointe + self.euro_capacite_HPH + self.euro_capacite_HCH + self.euro_capacite_HPB + self.euro_capacite_HCB)
        #print("euro_capacite = ",self.euro_capacite)
        # Corrigé le 28/09/2026 : kWh_ENR (et non kWh_Total) — pourcentage_ENR était sans effet.
        self.euro_ENR = 0 if (self.kWh_Total is None or self.tarif.c_euro_kWh_ENR is None) else round(self.kWh_ENR * self.tarif.c_euro_kWh_ENR, 2)
        # self.euro_ENR = round(self.kWh_Total * self.tarif.c_euro_kWh_ENR, 2)
        #print("euro_ENR = ",self.euro_ENR)
        self.euro_ARENH = round(self.kWh_Total * self.tarif.c_euro_kWh_ARENH, 2)
        #print("euro_ARENH  = ",self.euro_ARENH)
        self.euro_abonnement= self.contrat.abonnement_annuel/365* self.nb_jour if self.contrat.abonnement_annuel and self.nb_jour else 0.0
        #print("euro_abonnement = ",self.euro_abonnement)
        self.euro_fourniture = round(self.euro_HPB + self.euro_HCB + self.euro_HPH + self.euro_HCH + self.euro_pointe + self.euro_ENR + self.euro_ARENH+self.euro_capacite+self.euro_abonnement, 2)
        #print("euro_fourniture  = ",self.euro_fourniture)

        try:
            self.euro_an_TURPE=round(self.euro_an_CG+self.euro_an_CC+self.euro_an_CS_fixe+12*self.euro_CS_variable+12*self.euro_mois_CMDPS+self.euro_an_CACS+self.euro_an_CR+self.euro_an_CER+self.euro_an_CI,2)
        except:
            self.euro_an_TURPE = None
        #print("euro_an_TURPE = ",self.euro_an_TURPE)

        try: 
            self.euro_total = round(self.euro_HPB + self.euro_HCB + self.euro_HPH + self.euro_HCH + self.euro_pointe + self.euro_ENR + self.euro_ARENH + self.euro_TURPE + self.euro_CTA + self.euro_CSPE_TICFE + self.euro_capacite + self.euro_abonnement, 2)
        except:
            self.euro_total = None
        #print(self.euro_HPB ,"+", self.euro_HCB ,"+", self.euro_HPH ,"+", self.euro_HCH ,"+", self.euro_pointe ,"+", self.euro_ENR ,"+", self.euro_ARENH ,"+", self.euro_TURPE ,"+", self.euro_CTA ,"+", self.euro_CSPE_TICFE ,"+", self.euro_capacite_pointe ,"+", self.euro_capacite_HPH)
        #print("euro_total = ",self.euro_total)


   
