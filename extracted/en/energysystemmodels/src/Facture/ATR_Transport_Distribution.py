"""Facture de gaz en France : distribution (ATRD), transport (ATRT), stockage, taxes.

SOURCE (délibérations de la CRE, page relue pour chaque grille ; le champ
``source`` des fichiers ``coefficients_gaz_*.json`` donne la page) :

* ATRD de GRDF : 2019-086 p. 7 ; 2020-010 p. 56 et 2020-110 p. 7 ; 2021-119 p. 7-8 ;
  2022-126 p. 7-8 ; 2023-123 p. 7-8 ; 2025-122 p. 10-11 ; 2026-96 p. 19-20 ;
* capacité de l'option T4 par tranches (0 à 500 MWh/j, puis au-delà) : 2025-122 p. 10 ;
* coefficient 1 / 1,75 / 3 sur le terme de distance de l'option TP selon la densité
  de population de la commune : 2025-122 p. 11 (même règle dans chaque délibération) ;
* relevé à cheval sur deux grilles : « répartition proportionnelle au nombre de jours
  de chaque période », 2022-126 p. 8, 2025-122 p. 11, 2026-96 p. 20 ;
* terme de débit normalisé (T1 à T3, à partir du 01/07/2026) : 2026-96 p. 19 ;
  formule 2024-40 p. 70 : terme x (débit normalisé - 40 Nm3/h) ;
* ATRT au 01/04/2026 : 2026-28 § 6.2.1 ; stockage : 2026-63 p. 6 ; coefficients A :
  2026-49 p. 5 ; coefficients Zi : tables officielles du GTG.

VALIDATION : ``test/Facture/France/Gaz`` (facture réelle T4 d'octobre 2025) et
``test/Reference/test_vb19_20_21_78_corrections.py`` (grilles relues, tranches,
densité, répartition au nombre de jours).

LIMITES :

* les délibérations ATRD énoncent la répartition au nombre de jours pour la
  distribution ; elle est appliquée aussi au transport, au stockage, à la CTA et à
  l'accise PAR EXTENSION, comme la TVA de ce module ;
* grille ATRD du 01/01/2018 au 30/06/2019, termes ATRT de 2018 à 2021 et
  coefficient de CTA d'avant juillet 2021 : non relus ;
* coefficient de CTA au 01/07/2026 lu dans le projet d'arrêté (2026-98 p. 2) ;
* composante de relève résiduelle (2026-96 p. 19) et pénalités de dépassement de
  capacité : non calculées ;
* aucun Zi avant avril 2022 : le transport d'un client T1 à T3 sans CJN saisie est
  alors compté à zéro, avec un avertissement.
"""
from datetime import date, timedelta
import copy
import json
import os
import warnings
from dateutil.parser import parse
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

current_directory = os.path.dirname(os.path.abspath(__file__))
coeffs_atrd_path = os.path.join(current_directory, 'coefficients_gaz_ATRD.json')
coeffs_atrt_path = os.path.join(current_directory, 'coefficients_gaz_ATRT.json')
coeffs_ticgn_path = os.path.join(current_directory, 'coefficients_gaz_TICGN.json')
coeffs_tva_path = os.path.join(current_directory, 'coefficients_gaz_TVA.json')

class input_Facture:
    def __init__(self, start, end, kWh_total=0):
        if not isinstance(start, date):
            start = parse(start).date()
        if not isinstance(end, date):
            end = parse(end).date()
        self.start = start
        self.end = end
        self.kWh_total = kWh_total

class input_Tarif:
    """Prix de fourniture et, en option, taux lus sur la facture.

    Avant le 28/09/2026, ``abonnement_annuel_fournisseur``,
    ``distribution_cta_rate`` et ``ticgn_rate`` étaient acceptés mais jamais
    lus. Ils le sont désormais :

    * ``abonnement_annuel_fournisseur`` (EUR/an) : abonnement du fournisseur,
      proratisé comme l'abonnement ATRD, ajouté à la fourniture et à
      l'assiette TVA de l'abonnement ;
    * ``distribution_cta_rate`` : taux de CTA « part distribution » ; ``None``
      (défaut) = taux de la grille ATRD ;
    * ``ticgn_rate`` (EUR/kWh) : taux d'accise sur le gaz ; ``None`` (défaut) =
      taux de ``coefficients_gaz_TICGN.json``.

    Les anciens défauts (0,0771 et 0,00837) n'étant jamais appliqués, ils sont
    remplacés par ``None`` : un appel sans ces arguments calcule comme avant.
    """
    def __init__(self, prix_kWh=0.0, abonnement_annuel_fournisseur=0.0, distribution_cta_rate=None, ticgn_rate=None):
        self.prix_kWh = prix_kWh
        self.abonnement_annuel_fournisseur = abonnement_annuel_fournisseur
        self.distribution_cta_rate = distribution_cta_rate
        self.ticgn_rate = ticgn_rate

class input_Contrat:
    def __init__(self, type_tarif_acheminement='T1',CJA_MWh_j=0,CJN_MWh_j=None,modulation_MWh_j=None,CAR_MWh=0,station_meteo="PARIS-MONTSOURIS",profil="P016",reseau_transport="naTran",niv_tarif_region=2, distance=None, atrt_mensuel_facture=None, consommations_hiver_MWh=None, consommations_annuelles_MWh=None, capacite_interruptible_MWh_j=0, densite_commune_hab_km2=None, debit_normalise_Nm3_h=None):
        self.type_tarif_acheminement = type_tarif_acheminement
        self.profil=profil

        self.distance = distance  # en km
        self.CJA_MWh_j=CJA_MWh_j #Capacité Journalière Annualisée
        self.CJN_MWh_j=CJN_MWh_j  # Capacité Journalière Normalisée (CJN) en MWh
        self.modulation_MWh_j = modulation_MWh_j  # Modulation journalière en MWh
        self.CAR_MWh=CAR_MWh  # Capacité Annuelle Réservée en MWh
        self.station_meteo = station_meteo  # Station météo pour le calcul des coefficients
        self.niv_tarif_region = niv_tarif_region  # Niveau tarifaire de la région (1, 2 ou 3)
        self.reseau_transport = reseau_transport  # Réseau de transport (naTran, GRTgaz legacy, ou Terega)
        self.atrt_mensuel_facture = atrt_mensuel_facture  # Abonnement transport mensuel lu sur la facture (EUR/mois) — permet de reverse-engineer la modulation hivernale CRE
        # Donnees pour calcul modulation CRE (deliberation 2025-35 section 4.2.2.2)
        # consommations_hiver_MWh : liste des 4 conso hiver (nov N-1 a mars N, 151 jours) en MWh
        # consommations_annuelles_MWh : liste des 4 conso annuelles (nov N-1 a oct N, 365 jours) en MWh
        # capacite_interruptible_MWh_j : somme des capacites interruptibles (Int), defaut 0
        self.consommations_hiver_MWh = consommations_hiver_MWh  # ex: [5200, 4800, 5100, 4900] (4 annees)
        self.consommations_annuelles_MWh = consommations_annuelles_MWh  # ex: [14000, 13500, 14200, 13800]
        self.capacite_interruptible_MWh_j = capacite_interruptible_MWh_j
        # Option TP : densité de population de la commune (hab/km2), qui fixe le
        # coefficient du terme de distance ; None = coefficient 1, avec avertissement.
        self.densite_commune_hab_km2 = densite_commune_hab_km2
        # Options T1 à T3, à partir du 01/07/2026 : débit normalisé du compteur
        # = débit x (1 + pression de livraison) ; None = terme non compté.
        self.debit_normalise_Nm3_h = debit_normalise_Nm3_h


def coefficient_densite_TP(densite_hab_km2):
    """Coefficient du terme annuel à la distance de l'option TP (CRE 2025-122, p. 11).

    1 sous 400 hab/km2 ; 1,75 de 400 à 4 000 ; 3 au-delà. ``None`` rend 1.
    """
    if densite_hab_km2 is None:
        return 1.0
    if not densite_hab_km2 >= 0:
        raise ValueError("densite_commune_hab_km2 : densité négative ou illisible (%r)" % (densite_hab_km2,))
    return 1.0 if densite_hab_km2 < 400 else (1.75 if densite_hab_km2 <= 4000 else 3.0)


#: Champs descriptifs d'une grille : deux grilles qui ne diffèrent que par eux
#: donnent les mêmes montants.
_CHAMPS_DESCRIPTIFS = ("ATRD", "ATRT", "start_date", "end_date", "source", "prix_kWh", "ticgn_rate")


def _tarif_seul(grille):
    return {k: v for k, v in grille.items() if k not in _CHAMPS_DESCRIPTIFS}


def _debuts_de_grille(chemin, facture):
    """Dates, dans la période facturée, où une grille du fichier commence ou cesse."""
    with open(chemin, 'r', encoding='utf-8') as f:
        data = json.load(f)
    dates = set()
    for coef in data["coefficients"]:
        if "start_date" in coef and "end_date" in coef:
            dates.add(parse(coef["start_date"]).date())
            dates.add(parse(coef["end_date"]).date() + timedelta(days=1))
    return {d for d in dates if facture.start < d <= facture.end}


def calcul_modulation_cre(contrat):
    """Calcul de la modulation hivernale selon deliberation CRE 2025-35, section 4.2.2.2.

    Clients 'a souscription' (T4/TP) :
        Modulation au 1er avril N = Max(0; M_fav4 - Int)
        M_fav4 = moyenne des 2 modulations annuelles les plus basses sur 4 ans
        Modulation annuelle N = Max(0; Conso_hiver/151 - Conso_annuelle/365)

    Clients 'profiles' (T1/T2/T3) :
        Modulation = Max(0; CJN - CAR/365 - Int)

    Returns: modulation en MWh/j, ou None si donnees insuffisantes.
    """
    Int = contrat.capacite_interruptible_MWh_j or 0

    if contrat.type_tarif_acheminement in ("T4", "TP"):
        # Formule CRE pour clients a souscription
        if contrat.consommations_hiver_MWh and contrat.consommations_annuelles_MWh:
            if len(contrat.consommations_hiver_MWh) != len(contrat.consommations_annuelles_MWh):
                raise ValueError("consommations_hiver_MWh et consommations_annuelles_MWh doivent avoir la meme longueur")
            modulations = []
            for conso_hiver, conso_annuelle in zip(contrat.consommations_hiver_MWh, contrat.consommations_annuelles_MWh):
                mod_annuelle = max(0, conso_hiver / 151.0 - conso_annuelle / 365.0)
                modulations.append(mod_annuelle)
            # M_fav4 = moyenne des 2 modulations les plus basses
            modulations_triees = sorted(modulations)
            m_fav4 = sum(modulations_triees[:2]) / 2.0
            return max(0, m_fav4 - Int)
        return None  # Donnees insuffisantes
    else:
        # T1/T2/T3 : modulation = CJN - CAR/365 - Int (CJN sera calcule dans calculate())
        return None  # Sera calcule dans calculate() avec CJN

def find_ticgn_rate(facture):
    with open(coeffs_ticgn_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    for coef in data["coefficients"]:
        if parse(coef["start_date"]).date() <= facture.start <= parse(coef["end_date"]).date():
            return coef["ticgn_rate"]
    raise ValueError("Aucun taux TICGN trouvé pour cette période.")


def find_tva_rates(facture, country="FR"):
    """Charge les taux TVA applicables à la période de facturation.
    Gère la proratisation si la facture chevauche un changement de taux TVA.

    Returns:
        dict avec tva_abonnement et tva_consommation si période unique,
        ou list de dicts avec 'days' si proratisation nécessaire.
    """
    with open(coeffs_tva_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # Cas simple : la facture tombe entièrement dans une période
    for coef in data["coefficients"]:
        if (
            coef.get("country", "FR") == country
            and parse(coef["start_date"]).date() <= facture.start
            and facture.end <= parse(coef["end_date"]).date()
        ):
            return coef
    # Cas proratisé : facture à cheval sur 2+ périodes TVA
    rates = []
    for coef in data["coefficients"]:
        c_start = parse(coef["start_date"]).date()
        c_end = parse(coef["end_date"]).date()
        if coef.get("country", "FR") == country and c_start <= facture.end and c_end >= facture.start:
            overlap_start = max(c_start, facture.start)
            overlap_end = min(c_end, facture.end)
            days = (overlap_end - overlap_start).days + 1
            if days > 0:
                rates.append({**coef, "days": days})
    if rates:
        return rates if len(rates) > 1 else rates[0]
    raise ValueError(f"Aucun taux TVA trouvé pour {country} sur {facture.start} → {facture.end}")


def find_atrd_coeff(contrat, facture):
    with open(coeffs_atrd_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    for coef in data["coefficients"]:
        if (
            coef["type_tarif_acheminement"] == contrat.type_tarif_acheminement
            and parse(coef["start_date"]).date() <= facture.start <= parse(coef["end_date"]).date()
        ):
            return coef
    raise ValueError("Aucun coefficient ATRD trouvé pour cette période et ce type de tarif.")

def find_atrt_coeff(contrat, facture):
    with open(coeffs_atrt_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    for coef in data["coefficients"]:
        if (
            "start_date" in coef and "end_date" in coef
            and parse(coef["start_date"]).date() <= facture.start <= parse(coef["end_date"]).date()
        ):
            # Recherche du coefficient Zi
            station = (getattr(contrat, "station_meteo", None) or "").strip()
            profil = (getattr(contrat, "profil", None) or "").strip()
            zi_value = None
            for zi in coef.get("coefficient_zi", []):
                if zi.get("station_meteo") == station and profil in zi:
                    zi_value = zi[profil]
                    break
            if zi_value is None:
                # Zi non disponible pour cette periode (ex. ATRT6 anciennes periodes)
                # Le calcul CJN=CAR*Zi*A ne sera pas possible, mais CJA ou atrt_mensuel_facture fonctionneront
                zi_value = 0
            return coef, zi_value
    raise ValueError(f"Aucun coefficient ATRT trouve pour la periode {facture.start}.")

def calcul_prix_molecule_gaz(facture, tarif):
    """
    Calcule le prix de la molécule de gaz (part fournisseur) en euros.
    :param facture: instance de input_Facture
    :param tarif: instance de input_Tarif (prix_kWh doit être renseigné)
    :return: montant en euros
    """
    return round(facture.kWh_total * tarif.prix_kWh, 2)





class ATR_calculation:
    """Calcul simultané de la part distribution (ATRD) et transport (ATRT) pour le gaz naturel.

    ``grilles`` : facture à cheval sur plusieurs grilles.

    * ``'prorata_jours'`` (défaut) : chaque terme est réparti selon le nombre de jours
      passés sous chaque grille (CRE 2025-122, p. 11) ; détail dans ``repartition`` ;
    * ``'premier_jour'`` : ancien calcul, toute la facture sur la grille du premier jour.

    ``capacite_T4`` : souscription de capacité de l'option T4.

    * ``'tranches'`` (défaut) : prix « inf500 » pour les 500 premiers MWh/j, prix
      « supp500 » pour la part au-delà (CRE 2025-122, p. 10) ;
    * ``'tarif_unique'`` : ancien calcul, prix « supp500 » sur toute la capacité dès
      qu'elle dépasse 500 MWh/j.

    Une facture sous une seule grille, avec 500 MWh/j au plus, se calcule comme avant.
    """

    GRILLES = ("prorata_jours", "premier_jour")
    CAPACITE_T4 = ("tranches", "tarif_unique")

    def __init__(self, contrat, facture, tarif=None, detail=True, grilles="prorata_jours", capacite_T4="tranches"):
        if grilles not in self.GRILLES:
            raise ValueError("grilles : %r inconnu, attendu %s" % (grilles, " ou ".join(map(repr, self.GRILLES))))
        if capacite_T4 not in self.CAPACITE_T4:
            raise ValueError("capacite_T4 : %r inconnu, attendu %s" % (capacite_T4, " ou ".join(map(repr, self.CAPACITE_T4))))
        self.grilles = grilles
        self.capacite_T4 = capacite_T4
        #: Grilles appliquées : [(début, fin, jours)], une seule entrée hors chevauchement.
        self.repartition = []
        self._zi_premier_jour = None
        self.contrat = contrat
        self.facture = facture
        self.tarif = tarif
        self.detail = detail
        self.nb_jour = (self.facture.end - self.facture.start).days + 1

        # --- ATRD ---
        self.coeff_atrd = find_atrd_coeff(contrat, facture)
        self.euro_molecule_gaz = 0.0
        self.euro_terme_distance = 0.0
        self.euro_an_terme_distance = 0.0
        self.euro_terme_debit = 0.0
        self.euro_an_terme_debit = 0.0
        self.euro_CTA = 0.0
        self.euro_an_CTA = 0.0
        self.euro_TICGN = 0.0
        self.euro_total_HTVA = 0.0
        self.euro_total_TTC = 0.0
        self.taxes_contributions = 0.0
        self.euro_ATRD_fixe_hors_capacite= 0.0
        self.euro_ATRD_variable = 0.0
        self.euro_ATRD_souscript_capa_CJA = 0.0
        self.euro_ATRD_fixe_total = 0.0
        self.euro_an_ATRD_souscript_capa_CJA = 0.0
        self.euro_ATRD_fixe_hors_capacite = 0.0
        self.euro_an_ATRD_fixe_total = 0.0
        self.euro_an_ATRD_variable = 0.0
        self.euro_an_ATRD_total = 0.0

        # --- ATRT ---
        self.coeff_atrt, self.zi = find_atrt_coeff(contrat, facture)
        self.coef_A_GRTgaz = self.coeff_atrt.get("coef_A_GRTgaz", 1.0)
        self.coef_A_Terega = self.coeff_atrt.get("coef_A_Terega", 1.0)
        self.coef_A = None
        self.modulation_hivernale = 0.0
        self.TCS = 0.0
        self.TCR = 0.0
        self.TCL = 0.0
        self.NTR = 0.0
        self.euro_fixe_transport = 0.0
        self.euro_variable_transport = 0.0
        self.euro_an_compensation_stockage = 0.0
        self.euro_an_ATRT_TCS = 0.0
        self.euro_an_ATRT_TCR = 0.0
        self.euro_an_ATRT_TCL = 0.0
        self.euro_an_total_ATRT = 0.0
        self.euro_ATRT_compensation_stockage = 0.0
        self.euro_ATRT_TCS = 0.0
        self.euro_ATRT_TCR = 0.0
        self.euro_ATRT_TCL = 0.0
        self.euro_total_ATRT = 0.0

        # DF sections (remplis par _build_section_dfs dans resume_all)
        self.df_contrat = None
        self.df_fourniture = None
        self.df_transport = None
        self.df_distribution = None
        self.df_taxes = None
        self.df_totaux = None


    #: Règle unique de proratisation des termes annuels (28/09/2026) : une
    #: facture de 28 à 35 jours (relevé mensuel) porte le douzième ; toute autre
    #: durée, le prorata au jour. Avant : ATRD/ATRT au douzième jusqu'à 35 jours,
    #: CTA jusqu'à 31, compensation stockage toujours au douzième.
    JOURS_MENSUEL = (28, 35)

    def _mensuel(self):
        return self.JOURS_MENSUEL[0] <= self.nb_jour <= self.JOURS_MENSUEL[1]

    def _prorata(self, annuel, arrondi=True):
        montant = annuel / 12.0 if self._mensuel() else annuel * self.nb_jour / 365.0
        return round(montant, 2) if arrondi else montant

    def _formule_prorata(self, terme):
        return "{} / 12".format(terme).strip() if self._mensuel() else "{} x nb_jour / 365".format(terme).strip()

    def _sous_periodes(self):
        """[(début, fin, jours, grille ATRD, grille ATRT, zi, accise)] de la facture.

        Une sous-période par jeu de tarifs ; deux grilles aux mêmes tarifs n'en font qu'une.
        """
        f = self.facture
        accise_saisie = getattr(self.tarif, "ticgn_rate", None) if self.tarif is not None else None
        accise = accise_saisie if accise_saisie is not None else find_ticgn_rate(f)
        segments = [[f.start, f.end, self.coeff_atrd, self.coeff_atrt, self.zi, accise]]
        if self.grilles == "prorata_jours":
            coupes = _debuts_de_grille(coeffs_atrd_path, f) | _debuts_de_grille(coeffs_atrt_path, f)
            if accise_saisie is None:
                coupes |= _debuts_de_grille(coeffs_ticgn_path, f)
            for d in sorted(coupes):
                partie = input_Facture(d, f.end)
                try:
                    atrd = find_atrd_coeff(self.contrat, partie)
                    atrt, zi = find_atrt_coeff(self.contrat, partie)
                    taux = accise_saisie if accise_saisie is not None else find_ticgn_rate(partie)
                except ValueError as e:
                    raise ValueError(
                        "Facture du %s au %s : aucune grille gaz à partir du %s (%s). "
                        "Choisissez grilles='premier_jour' pour appliquer à toute la facture "
                        "la grille du premier jour." % (f.start, f.end, d, e)) from e
                prec = segments[-1]
                if (_tarif_seul(atrd), _tarif_seul(atrt), zi, taux) == (
                        _tarif_seul(prec[2]), _tarif_seul(prec[3]), prec[4], prec[5]):
                    continue
                prec[1] = d - timedelta(days=1)
                segments.append([d, f.end, atrd, atrt, zi, taux])
        return [(d0, d1, (d1 - d0).days + 1, a, b, z, x) for d0, d1, a, b, z, x in segments]

    #: Montants et capacités ANNUELS, moyennés selon le nombre de jours.
    _MOYENNES = (
        "zi", "coef_A", "CJN_MWh_j", "modulation_hivernale", "ticgn_rate",
        "prix_proportionnel_euro_kWh", "euro_an_ATRD_fixe_hors_capacite",
        "euro_an_ATRD_souscript_capa_CJA", "euro_an_terme_distance", "euro_an_terme_debit",
        "euro_an_ATRD_fixe_total", "euro_an_cta_base", "euro_an_ATRT_TCS", "euro_an_ATRT_TCR",
        "euro_an_ATRT_TCL", "euro_an_compensation_stockage",
        "euro_an_CTA_distribution", "euro_an_CTA_transport")

    def _reunir(self, parties):
        """Moyenne des sous-périodes [(jours, calcul annuel)] pondérée par les jours."""
        total = sum(j for j, _ in parties)
        def moy(f):
            return sum(j * f(c) for j, c in parties) / total
        def rapport(num, den, repli):
            return num / den if den else moy(repli)
        for nom in self._MOYENNES:
            setattr(self, nom, moy(lambda c: getattr(c, nom)))
        for nom in ("euro_an_ATRD_fixe_hors_capacite", "euro_an_ATRD_souscript_capa_CJA",
                    "euro_an_terme_distance", "euro_an_terme_debit",
                    "euro_an_compensation_stockage", "euro_an_CTA_distribution",
                    "euro_an_CTA_transport"):
            setattr(self, nom, round(getattr(self, nom), 2))
        self.euro_an_ATRD_fixe_total = (self.euro_an_ATRD_fixe_hors_capacite
                                        + self.euro_an_ATRD_souscript_capa_CJA
                                        + self.euro_an_terme_distance + self.euro_an_terme_debit)
        self.euro_an_cta_base = self.euro_an_ATRD_fixe_total - self.euro_an_terme_debit
        # Taux affichés : ceux qui, appliqués aux capacités moyennes, rendent les montants.
        cjn = self.CJN_MWh_j
        self.TCS = rapport(self.euro_an_ATRT_TCS, cjn, lambda c: c.TCS)
        self.TCR = rapport(self.euro_an_ATRT_TCR, cjn * self.contrat.niv_tarif_region, lambda c: c.TCR)
        self.TCL = rapport(self.euro_an_ATRT_TCL, cjn, lambda c: c.TCL)
        self.coef_stockage = rapport(self.euro_an_compensation_stockage, self.modulation_hivernale,
                                     lambda c: c.coef_stockage)
        base = moy(lambda c: c.euro_an_cta_base)
        self.cta_distribution_rate = moy(lambda c: c.euro_an_cta_base * c.cta_distribution_rate) / base
        self.cta_transport_rate = moy(lambda c: c.euro_an_cta_base * c.cta_transport_rate) / base
        self.cta_coeff_proportionnalite = (
            moy(lambda c: c.euro_an_cta_base * c.cta_transport_rate * c.cta_coeff_proportionnalite)
            / (base * self.cta_transport_rate)) if self.cta_transport_rate else 0.0
        dernier = parties[-1][1]
        for nom in ("NTR", "modulation_source", "distance_m", "coefficient_densite"):
            if hasattr(dernier, nom):
                setattr(self, nom, getattr(dernier, nom))
        self._tarif_affiche = {
            k: moy(lambda c: c.coeff_atrd.get(k, 0.0))
            for k in ("souscription_annuelle_capacite_euro_kWh_j_inf500",
                      "souscription_annuelle_capacite_euro_kWh_j_supp500",
                      "souscription_annuelle_capacite_euro_kWh_j", "terme_annuel_distance_euro_m",
                      "terme_debit_normalise_euro_an_Nm3_h")
            if any(k in c.coeff_atrd for _, c in parties)}

    def calculate(self):
        if self._zi_premier_jour is not None:      # recalcul après une répartition
            self.zi, self._zi_premier_jour = self._zi_premier_jour, None
        segments = self._sous_periodes()
        self.repartition = [(d0, d1, n) for d0, d1, n, *_ in segments]
        self._tarif_affiche = self.coeff_atrd
        parties = []
        for _d0, _d1, jours, atrd, atrt, zi, accise in segments:
            c = self
            if len(segments) > 1:
                c = copy.copy(self)
                c.coeff_atrd, c.coeff_atrt, c.zi = atrd, atrt, zi
                c.coef_A_GRTgaz = atrt.get("coef_A_GRTgaz", 1.0)
                c.coef_A_Terega = atrt.get("coef_A_Terega", 1.0)
            c.ticgn_rate = accise
            c._calculer_annuels()
            parties.append((jours, c))
        if len(parties) > 1:
            self._zi_premier_jour = self.zi
            self._reunir(parties)
        self._avertir(parties)
        self._calculer_periode()
        self.resume_all()

    def _avertir(self, parties):
        """Avertissements sur ce que la facture ne compte pas."""
        k = self.contrat
        if k.reseau_transport not in ("GRTgaz", "naTran", "Terega"):
            warnings.warn("Réseau de transport %r inconnu (attendu 'naTran', 'GRTgaz' ou 'Terega') : "
                          "termes régional et de livraison comptés à zéro." % (k.reseau_transport,),
                          UserWarning, stacklevel=3)
        if (k.CJN_MWh_j is None and k.type_tarif_acheminement in ("T1", "T2", "T3")
                and (k.CAR_MWh or 0) > 0 and any(not c.zi for _, c in parties)):
            warnings.warn("Pas de coefficient Zi pour la station %r, le profil %r et la période : "
                          "transport compté à zéro. Saisissez CJN_MWh_j ou vérifiez station et profil."
                          % (k.station_meteo, k.profil), UserWarning, stacklevel=3)
        if k.type_tarif_acheminement == "TP" and k.densite_commune_hab_km2 is None:
            warnings.warn("Option TP : densite_commune_hab_km2 non saisie, coefficient 1 sur le terme de "
                          "distance (1,75 de 400 à 4 000 hab/km2, 3 au-delà).", UserWarning, stacklevel=3)

    def _calculer_annuels(self):
        """Termes annuels et taux sous UNE grille ATRD, UNE grille ATRT et UN taux d'accise."""
        if self.contrat.reseau_transport in ("GRTgaz", "naTran"):
            self.coef_A = self.coef_A_GRTgaz
            self.TCR = self.coeff_atrt.get("TCR_GRTgaz", 0.0)
            self.TCL = self.coeff_atrt.get("TCL_GRTgaz", 0.0)
        elif self.contrat.reseau_transport == "Terega":
            self.coef_A = self.coef_A_Terega
            self.TCR = self.coeff_atrt.get("TCR_Terega", 0.0)
            self.TCL = self.coeff_atrt.get("TCL_Terega", 0.0)
        else:
            self.coef_A = 1
        
        
        # Calcul CJN selon deliberation CRE 2025-35 (section 4.2.2.2, page 36)
        # - CJN explicite : priorite maximale (override)
        # - T1/T2/T3 "profiles" : CJN = A x Zi x CAR (pas de souscription de capacite)
        # - T4/TP "a souscription" : CJN = CJA souscrite (le fournisseur reserve librement)
        # - Fallback : CJN = CAR x Zi x A
        if self.contrat.CJN_MWh_j is not None:
            self.CJN_MWh_j = self.contrat.CJN_MWh_j
        elif self.contrat.type_tarif_acheminement in ("T1", "T2", "T3"):
            # Clients profiles : CJN toujours calculee (CRE page 36)
            if self.contrat.CAR_MWh is not None and self.contrat.CAR_MWh > 0:
                self.CJN_MWh_j = self.contrat.CAR_MWh * self.zi * self.coef_A
            else:
                self.CJN_MWh_j = 0.0
        elif self.contrat.type_tarif_acheminement in ("T4", "TP"):
            # Clients a souscription : CJN = CJA souscrite (CRE page 35)
            if self.contrat.CJA_MWh_j is not None and self.contrat.CJA_MWh_j > 0:
                self.CJN_MWh_j = self.contrat.CJA_MWh_j
            elif self.contrat.CAR_MWh is not None and self.contrat.CAR_MWh > 0:
                self.CJN_MWh_j = self.contrat.CAR_MWh * self.zi * self.coef_A
            else:
                self.CJN_MWh_j = 0.0
        else:
            self.CJN_MWh_j = 0.0




        self.euro_an_ATRD_fixe_hors_capacite = self.coeff_atrd["ATRD_fixe"]
        #print("self.euro_an_ATRD_fixe_hors_capacite", self.euro_an_ATRD_fixe_hors_capacite)

        # Option TP : pas de terme proportionnel dans la grille ATRD (abonnement,
        # souscription de capacité journalière, terme à la distance). Pour les
        # autres options, son absence est une erreur de grille.
        if self.contrat.type_tarif_acheminement == "TP":
            self.prix_proportionnel_euro_kWh = self.coeff_atrd.get("prix_proportionnel_euro_kWh", 0.0)
        else:
            if "prix_proportionnel_euro_kWh" not in self.coeff_atrd:
                raise KeyError("Grille ATRD {} {} sans prix_proportionnel_euro_kWh".format(
                    self.coeff_atrd.get("ATRD", ""), self.contrat.type_tarif_acheminement))
            self.prix_proportionnel_euro_kWh = self.coeff_atrd["prix_proportionnel_euro_kWh"]

        self.euro_an_terme_distance = 0.0
        self.euro_an_terme_debit = 0.0
        if self.contrat.type_tarif_acheminement in ["T1", "T2", "T3"]:
            self.euro_an_ATRD_souscript_capa_CJA = 0.0
            self.euro_an_ATRD_fixe_total = self.euro_an_ATRD_fixe_hors_capacite
            self.euro_an_cta_base = self.euro_an_ATRD_fixe_total
            # Terme de débit normalisé (T1 à T3, dès le 01/07/2026), hors assiette de
            # la CTA (abonnement, capacité et distance : CRE 2026-98, p. 2).
            debit = self.contrat.debit_normalise_Nm3_h
            if debit is not None and not debit >= 0:
                raise ValueError("debit_normalise_Nm3_h : débit négatif ou illisible (%r)" % (debit,))
            terme = self.coeff_atrd.get("terme_debit_normalise_euro_an_Nm3_h", 0.0)
            if debit is not None and terme:
                self.euro_an_terme_debit = round(
                    terme * max(0.0, debit - self.coeff_atrd["seuil_debit_normalise_Nm3_h"]), 2)
                self.euro_an_ATRD_fixe_total = self.euro_an_ATRD_fixe_total + self.euro_an_terme_debit
        elif self.contrat.type_tarif_acheminement == "T4":
            #CJN_MWh_j = self.contrat.CJN_MWh_j or 0
            inf = self.coeff_atrd["souscription_annuelle_capacite_euro_kWh_j_inf500"]
            supp = self.coeff_atrd["souscription_annuelle_capacite_euro_kWh_j_supp500"]
            if self.CJN_MWh_j <= 500:
                capacite = self.CJN_MWh_j * 1000 * inf
            elif self.capacite_T4 == "tranches":
                capacite = 500 * 1000 * inf + (self.CJN_MWh_j - 500) * 1000 * supp
            else:
                capacite = self.CJN_MWh_j * 1000 * supp
            self.euro_an_ATRD_souscript_capa_CJA = round(capacite, 2)
            self.euro_an_ATRD_fixe_total = self.euro_an_ATRD_fixe_hors_capacite + self.euro_an_ATRD_souscript_capa_CJA
            self.euro_an_cta_base = self.euro_an_ATRD_fixe_total
        elif self.contrat.type_tarif_acheminement == "TP":
            # Corrigé le 28/09/2026 : la branche lisait « tarif_capacite »,
            # « tarif_distance » et « prix_proportionnel_euro_kWh », absents de
            # la grille (KeyError), multipliait un terme ANNUEL par nb_jour, et
            # additionnait euro_an_ATRD_fixe_total (0) à lui-même au lieu de
            # l'abonnement. Clés lues : celles de coefficients_gaz_ATRD.json.
            # CJN : celle calculée plus haut (CJA souscrite pour l'option TP).
            if self.contrat.distance is None:
                raise ValueError("Option TP : renseignez input_Contrat(distance=...) en km "
                                 "(terme annuel à la distance de la grille ATRD, en EUR/m).")
            tarif_capacite = self.coeff_atrd["souscription_annuelle_capacite_euro_kWh_j"]
            tarif_distance = self.coeff_atrd["terme_annuel_distance_euro_m"]
            self.distance_m = self.contrat.distance * 1000.0
            self.euro_an_ATRD_souscript_capa_CJA = round(self.CJN_MWh_j * 1000 * tarif_capacite, 2)
            self.coefficient_densite = coefficient_densite_TP(self.contrat.densite_commune_hab_km2)
            self.euro_an_terme_distance = round(self.distance_m * tarif_distance * self.coefficient_densite, 2)
            self.euro_an_ATRD_fixe_total = (self.euro_an_ATRD_fixe_hors_capacite
                                            + self.euro_an_ATRD_souscript_capa_CJA
                                            + self.euro_an_terme_distance)
            self.euro_an_cta_base = self.euro_an_ATRD_fixe_total
        else:
            raise ValueError("Type de tarif inconnu")

        # --- ATRT ---
 

        self.TCS = self.coeff_atrt["TCS"]
        self.NTR = self.contrat.niv_tarif_region
        self.coef_stockage = self.coeff_atrt.get("coef_compensation_stockage", 0)

        # --- Modulation hivernale ---
        # Priorite :
        #   1. modulation explicite (modulation_MWh_j)
        #   2. formule CRE avec consommations hiver reelles (consommations_hiver_MWh)
        #   3. reverse-engineering depuis ATRT facture (atrt_mensuel_facture)
        #   4. estimation par defaut : CJN - CAR/365 (approximation haute)
        Int = self.contrat.capacite_interruptible_MWh_j or 0

        if self.contrat.modulation_MWh_j is not None:
            self.modulation_hivernale = self.contrat.modulation_MWh_j
            self.modulation_source = "explicite"

        elif self.contrat.consommations_hiver_MWh is not None:
            # Formule CRE 2025-35 section 4.2.2.2
            mod_cre = calcul_modulation_cre(self.contrat)
            if mod_cre is not None:
                self.modulation_hivernale = mod_cre
                self.modulation_source = "formule CRE (M_fav4)"
            else:
                self.modulation_hivernale = max(0, self.CJN_MWh_j - (self.contrat.CAR_MWh / 365.0) - Int) if self.contrat.CAR_MWh else 0.0
                self.modulation_source = "estimation (CJN - CAR/365 - Int)"

        elif self.contrat.atrt_mensuel_facture is not None and self.coef_stockage > 0:
            # Reverse-engineering depuis le montant ATRT lu sur la facture
            atrt_annuel_facture = self.contrat.atrt_mensuel_facture * 12
            atrt_hors_stockage = self.CJN_MWh_j * (self.TCS + self.TCR * self.NTR + self.TCL)
            self.modulation_hivernale = max(0, (atrt_annuel_facture - atrt_hors_stockage) / self.coef_stockage)
            self.modulation_source = "reverse-engineering facture"

        else:
            # Estimation par defaut (approximation haute pour clients profiles)
            self.modulation_hivernale = max(0, self.CJN_MWh_j - (self.contrat.CAR_MWh / 365.0) - Int) if self.contrat.CAR_MWh else 0.0
            self.modulation_source = "estimation (CJN - CAR/365 - Int)"

        self.euro_an_compensation_stockage = round(self.modulation_hivernale * self.coef_stockage, 2) if self.modulation_hivernale else 0.0
        #print("self.euro_an_compensation_stockage=", self.modulation_hivernale, "*", self.coef_stockage, "=", self.euro_an_compensation_stockage)
        
        self.euro_an_ATRT_TCS = self.CJN_MWh_j * self.TCS
        self.euro_an_ATRT_TCR = self.CJN_MWh_j * (self.TCR * self.NTR)
        self.euro_an_ATRT_TCL = self.CJN_MWh_j * self.TCL
        # CTA = part distribution + part transport
        # Formule CRE : CTA = ATRD_fixe x 20,80% + (ATRD_fixe x coeff_proportionnalite) x 4,71%
        # Le coeff de proportionnalite (83,21%) represente la quote-part transport
        # incluse indirectement dans l'abonnement distribution
        cta_saisi = getattr(self.tarif, "distribution_cta_rate", None) if self.tarif is not None else None
        self.cta_distribution_rate = cta_saisi if cta_saisi is not None else self.coeff_atrd.get("distribution_cta_rate", 0.2080)
        self.cta_transport_rate = self.coeff_atrd.get("transport_cta_rate", 0.0471)
        self.cta_coeff_proportionnalite = self.coeff_atrd.get("coefficient_proportionnalite_cta", 0.8321)

        self.euro_an_CTA_distribution = round(self.euro_an_cta_base * self.cta_distribution_rate, 2)
        self.euro_an_CTA_transport = round(self.euro_an_cta_base * self.cta_coeff_proportionnalite * self.cta_transport_rate, 2)

    def _calculer_periode(self):
        """Montants de la période et totaux, à partir des termes annuels."""
        self.euro_an_ATRD_variable = self.prix_proportionnel_euro_kWh * self.facture.kWh_total
        self.euro_ATRD_fixe_hors_capacite = self._prorata(self.euro_an_ATRD_fixe_hors_capacite)
        self.euro_ATRD_souscript_capa_CJA = self._prorata(self.euro_an_ATRD_souscript_capa_CJA)
        self.euro_terme_distance = self._prorata(self.euro_an_terme_distance)
        self.euro_terme_debit = self._prorata(self.euro_an_terme_debit)
        if self.contrat.type_tarif_acheminement == "T4":
            self.euro_ATRD_fixe_total = self._prorata(self.euro_an_ATRD_fixe_total)
            self.euro_cta_base = self.euro_ATRD_fixe_hors_capacite
        elif self.contrat.type_tarif_acheminement == "TP":
            self.euro_ATRD_fixe_total = round(self.euro_ATRD_fixe_hors_capacite
                                              + self.euro_ATRD_souscript_capa_CJA
                                              + self.euro_terme_distance, 2)
            self.euro_cta_base = self.euro_ATRD_fixe_total
        else:
            self.euro_ATRD_fixe_total = self.euro_ATRD_fixe_hors_capacite
            if self.euro_terme_debit:
                self.euro_ATRD_fixe_total = round(self.euro_ATRD_fixe_total + self.euro_terme_debit, 2)
            self.euro_cta_base = self.euro_ATRD_fixe_hors_capacite

        self.euro_abonnement_fournisseur = 0.0
        if self.tarif is not None:
            self.euro_molecule_gaz = round(self.facture.kWh_total * self.tarif.prix_kWh, 2)
            if self.tarif.abonnement_annuel_fournisseur:
                self.euro_abonnement_fournisseur = self._prorata(self.tarif.abonnement_annuel_fournisseur)

        self.euro_an_ATRD_total = self.euro_an_ATRD_fixe_total + self.euro_an_ATRD_variable
        self.euro_ATRD_variable = round(self.prix_proportionnel_euro_kWh * self.facture.kWh_total, 2)
        self.euro_ATRD_total = round(self.euro_ATRD_fixe_total + self.euro_ATRD_variable, 2)
        self.euro_TICGN = round(self.facture.kWh_total * self.ticgn_rate, 2)

        self.euro_MWh_ATRT=self.TCS+(self.TCR * self.NTR)+self.TCL
        self.euro_MWh_mois_ATRT=self.euro_MWh_ATRT/12
        #print("self.euro_MWh_ATRT",self.euro_MWh_ATRT)
        #print("self.euro_MWh_mois_ATRT",self.euro_MWh_mois_ATRT)
        self.euro_an_total_ATRT = self.euro_an_ATRT_TCS + self.euro_an_ATRT_TCR + self.euro_an_ATRT_TCL + self.euro_an_compensation_stockage
        self.euro_an_total_ATRT_hors_compensation = self.euro_an_ATRT_TCS + self.euro_an_ATRT_TCR + self.euro_an_ATRT_TCL
        #self.euro_ATRT_compensation_stockage = self.euro_an_compensation_stockage * self.nb_jour / 365.0 if self.euro_an_compensation_stockage else 0.0
        # Même règle de proratisation que l'ATRD et la CTA (voir _prorata) ; la
        # compensation stockage était au douzième quelle que soit la période.
        self.euro_ATRT_compensation_stockage = self._prorata(self.euro_an_compensation_stockage) if self.euro_an_compensation_stockage else 0.0
        self.euro_ATRT_TCS = self._prorata(self.euro_an_ATRT_TCS, arrondi=False) if self.euro_an_ATRT_TCS else 0.0
        self.euro_ATRT_TCR = self._prorata(self.euro_an_ATRT_TCR, arrondi=False) if self.euro_an_ATRT_TCR else 0.0
        self.euro_ATRT_TCL = self._prorata(self.euro_an_ATRT_TCL, arrondi=False) if self.euro_an_ATRT_TCL else 0.0

        self.euro_total_ATRT = self.euro_ATRT_TCS + self.euro_ATRT_TCR + self.euro_ATRT_TCL + self.euro_ATRT_compensation_stockage
        self.euro_total_ATRT_hors_compensation = round(self.euro_ATRT_TCS + self.euro_ATRT_TCR + self.euro_ATRT_TCL,2)
        self.euro_an_CTA = round(self.euro_an_CTA_distribution + self.euro_an_CTA_transport, 2)

        # Seuil unique (corrigé le 28/09/2026) : la CTA était proratisée au-delà
        # de 31 jours, l'ATRD et l'ATRT au-delà de 35.
        self.euro_CTA_distribution = self._prorata(self.euro_an_CTA_distribution)
        self.euro_CTA_transport = self._prorata(self.euro_an_CTA_transport)
        self.euro_CTA = round(self.euro_CTA_distribution + self.euro_CTA_transport, 2)

        # Assiettes mensuelles pour reference (comme sur la facture)
        self.euro_assiette_CTA_distribution = round(self.euro_an_cta_base / 12, 2)
        self.euro_assiette_CTA_transport = round(self.euro_an_cta_base * self.cta_coeff_proportionnalite / 12, 2)

        self.taxes_contributions = round(self.euro_CTA + self.euro_TICGN, 2)

        self.euro_acheminement_transport_distribution = self.euro_total_ATRT_hors_compensation + self.euro_ATRT_compensation_stockage+ self.euro_ATRD_fixe_hors_capacite+self.euro_ATRD_souscript_capa_CJA+self.euro_terme_distance+self.euro_ATRD_variable
        if self.euro_terme_debit:
            self.euro_acheminement_transport_distribution += self.euro_terme_debit

        self.euro_total_HTVA = round(
            self.euro_acheminement_transport_distribution+
            self.euro_molecule_gaz+
            self.euro_abonnement_fournisseur+
            self.taxes_contributions, 2
        )

        # --- TVA (taux chargés depuis coefficients_gaz_TVA.json) ---
        self.assiette_tva_abonnement = (
            self.euro_total_ATRT_hors_compensation
            + self.euro_ATRT_compensation_stockage
            + self.euro_ATRD_fixe_hors_capacite
            + self.euro_ATRD_souscript_capa_CJA
            + self.euro_terme_distance
            + self.euro_abonnement_fournisseur
            + self.euro_CTA
        )
        if self.euro_terme_debit:
            self.assiette_tva_abonnement += self.euro_terme_debit
        self.assiette_tva_consommation = (
            self.euro_ATRD_variable
            + self.euro_molecule_gaz
            + self.euro_TICGN
        )

        tva_config = find_tva_rates(self.facture, country="FR")

        if isinstance(tva_config, list):
            # Facture à cheval sur 2+ périodes TVA → proratisation au jour
            total_days = sum(r["days"] for r in tva_config)
            self.euro_TVA_abonnement = 0.0
            self.euro_TVA_consommation = 0.0
            for r in tva_config:
                ratio = r["days"] / total_days
                self.euro_TVA_abonnement += self.assiette_tva_abonnement * ratio * r["tva_abonnement"]
                self.euro_TVA_consommation += self.assiette_tva_consommation * ratio * r["tva_consommation"]
            self.euro_TVA_abonnement = round(self.euro_TVA_abonnement, 2)
            self.euro_TVA_consommation = round(self.euro_TVA_consommation, 2)
            self.tva_abonnement_rate = "proratisé"
            self.tva_consommation_rate = "proratisé"
        else:
            self.tva_abonnement_rate = tva_config["tva_abonnement"]
            self.tva_consommation_rate = tva_config["tva_consommation"]
            self.euro_TVA_abonnement = round(self.assiette_tva_abonnement * self.tva_abonnement_rate, 2)
            self.euro_TVA_consommation = round(self.assiette_tva_consommation * self.tva_consommation_rate, 2)

        # Rétrocompatibilité
        self.euro_TVA_5_5 = self.euro_TVA_abonnement
        self.euro_TVA_20 = self.euro_TVA_consommation

        self.euro_TVA = round(self.euro_TVA_abonnement + self.euro_TVA_consommation, 2)
        self.euro_total_TTC = round(self.euro_total_HTVA + self.euro_TVA, 2)

        self.cout_variable_ATRD_euro_par_MWh=round(self.euro_ATRD_variable / (self.facture.kWh_total / 1000),2) if self.facture.kWh_total else 0
        self.cout_TICGN_euro_par_MWh=round(self.euro_TICGN / (self.facture.kWh_total / 1000),2) if self.facture.kWh_total else 0
        self.cout_variable_ATRD_plus_TICGN_euro_par_MWh=round(self.cout_variable_ATRD_euro_par_MWh + self.cout_TICGN_euro_par_MWh,2)
        self.cout_molecule_gaz_euro_par_MWh = round(self.euro_molecule_gaz / (self.facture.kWh_total / 1000),2) if self.facture.kWh_total else 0
        self.cout_euro_HTVA_par_MWh =round(self.euro_total_HTVA / (self.facture.kWh_total / 1000),2) if self.facture.kWh_total else 0
        # print("cout_variable_ATRD_euro_par_MWh", self.cout_variable_ATRD_euro_par_MWh)
        # print("cout_TICGN_euro_par_MWh", self.cout_TICGN_euro_par_MWh)
        # print("cout_molecule_gaz_euro_par_MWh", self.cout_molecule_gaz_euro_par_MWh)
        # print("cout_variable_ATRD_plus_TICGN_euro_par_MWh", self.cout_variable_ATRD_plus_TICGN_euro_par_MWh)
        # print("cout_euro_HTVA_par_MWh", self.cout_euro_HTVA_par_MWh)

    def resume_all(self):
        import pandas as pd
        prix_prop = self.coeff_atrd.get("prix_proportionnel_euro_kWh", 0)
        atrd_version = self.coeff_atrd.get("ATRD", "")
        atrd_start = self.coeff_atrd.get("start_date", "")
        atrd_end = self.coeff_atrd.get("end_date", "")
        atrt_version = self.coeff_atrt.get("ATRT", "")
        atrt_start = self.coeff_atrt.get("start_date", "")
        atrt_end = self.coeff_atrt.get("end_date", "")

        rows = []
        def add(section, ligne, formule="", quantite="", taux="", montant="", annuel=""):
            if isinstance(montant, float):
                montant = round(montant, 6) if abs(montant) < 10 else round(montant, 2)
            if isinstance(annuel, float):
                annuel = round(annuel, 6) if abs(annuel) < 10 else round(annuel, 2)
            rows.append({"Section": section, "Ligne": ligne, "Formule": formule,
                         "Quantite": quantite, "Taux / Coeff": taux,
                         "Montant (EUR)": montant, "Annuel (EUR/an)": annuel})

        # === CONTRAT ===
        add("CONTRAT", "Option tarifaire", "", self.contrat.type_tarif_acheminement)
        add("CONTRAT", "CAR (MWh/an)", "", self.contrat.CAR_MWh)
        add("CONTRAT", "CJA souscrite (MWh/j)", "", self.contrat.CJA_MWh_j if self.contrat.CJA_MWh_j else "")
        add("CONTRAT", "Station meteo", "", self.contrat.station_meteo)
        add("CONTRAT", "Profil", "", self.contrat.profil)
        add("CONTRAT", "Reseau transport", "", self.contrat.reseau_transport)
        add("CONTRAT", "NTR (niveau tarif regional)", "", self.NTR)

        # === FACTURE ===
        add("FACTURE", "Periode", "", "{} au {}".format(self.facture.start, self.facture.end), "{} jours".format(self.nb_jour))
        add("FACTURE", "Consommation (kWh)", "", self.facture.kWh_total)
        add("FACTURE", "Prix molecule (EUR/kWh)", "", self.tarif.prix_kWh if self.tarif else "")
        add("FACTURE", "Grille ATRD", "", atrd_version, "{} au {}".format(atrd_start, atrd_end))
        add("FACTURE", "Grille ATRT", "", atrt_version, "{} au {}".format(atrt_start, atrt_end))
        if len(self.repartition) > 1:
            # Grilles ci-dessus : celles du premier jour. Taux ci-dessous : moyens.
            for d0, d1, n in self.repartition:
                add("FACTURE", "Répartition au nombre de jours", "jours / {}".format(self.nb_jour),
                    "{} au {}".format(d0, d1), "{} jours".format(n))

        # === COEFFICIENTS CJN / CJA ===
        add("CJN", "Zi", "Zi = lookup(station, profil)", self.contrat.station_meteo, self.contrat.profil, self.zi)
        add("CJN", "Coefficient A", "A = lookup(reseau, periode)", self.contrat.reseau_transport, atrt_version, self.coef_A)
        if self.contrat.type_tarif_acheminement in ("T4", "TP"):
            add("CJN", "CJA souscrite (MWh/j)", "CJA = souscription contrat", "", "", self.CJN_MWh_j)
            cjn_calcule = self.contrat.CAR_MWh * self.zi * self.coef_A if self.zi > 0 else 0
            if cjn_calcule > 0:
                add("CJN", "CJN calculee (MWh/j)", "CJN = CAR x Zi x A (ref)", "", "", round(cjn_calcule, 3))
        else:
            add("CJN", "CJN calculee (MWh/j)", "CJN = CAR x Zi x A", "", "", self.CJN_MWh_j)
        add("CJN", "Modulation hivernale (MWh/j)", self.modulation_source, "", "", self.modulation_hivernale)

        # === 1. FOURNITURE (molecule gaz) ===
        prix_kwh = self.tarif.prix_kWh if self.tarif else 0
        add("FOURNITURE", "Molecule gaz (fournisseur)", "kWh x prix_mol", "{:,.0f} kWh".format(self.facture.kWh_total), "{} EUR/kWh".format(prix_kwh), self.euro_molecule_gaz)
        if self.euro_abonnement_fournisseur:
            add("FOURNITURE", "Abonnement fournisseur", self._formule_prorata("abon_annuel"), "", "", self.euro_abonnement_fournisseur, self.tarif.abonnement_annuel_fournisseur)

        # === 2. TRANSPORT (ATRT) ===
        # Pour T4/TP, la capacite utilisee est la CJA souscrite (pas la CJN calculee)
        cap_label = "CJA" if self.contrat.type_tarif_acheminement in ("T4", "TP") else "CJN"
        p12 = " / 12" if self._mensuel() else " x nb_jour / 365"
        add("TRANSPORT", "TCS (reseau principal)", "{} x TCS{}".format(cap_label, p12), "{:.0f} MWh/j".format(self.CJN_MWh_j), "{} EUR/MWh/j/an".format(self.TCS), self.euro_ATRT_TCS, self.euro_an_ATRT_TCS)
        add("TRANSPORT", "TCR (reseau regional)", "{} x TCR x NTR{}".format(cap_label, p12), "{:.0f} MWh/j x NTR={}".format(self.CJN_MWh_j, self.NTR), "{} EUR/MWh/j/an".format(self.TCR), self.euro_ATRT_TCR, self.euro_an_ATRT_TCR)
        add("TRANSPORT", "TCL (livraison PITD)", "{} x TCL{}".format(cap_label, p12), "{:.0f} MWh/j".format(self.CJN_MWh_j), "{} EUR/MWh/j/an".format(self.TCL), self.euro_ATRT_TCL, self.euro_an_ATRT_TCL)
        add("TRANSPORT", "= ATRT hors stockage", "TCS + TCR + TCL", "", "", self.euro_total_ATRT_hors_compensation, self.euro_an_total_ATRT_hors_compensation)
        add("TRANSPORT", "Compensation stockage (TS)", "Mod x TTS" + p12, "{:.2f} MWh/j".format(self.modulation_hivernale), "{} EUR/MWh/j/an".format(self.coef_stockage), self.euro_ATRT_compensation_stockage, self.euro_an_compensation_stockage)
        add("TRANSPORT", "= TOTAL TRANSPORT (ATRT)", "Hors stock + Stock", "", "", self.euro_total_ATRT, self.euro_an_total_ATRT)

        # === 3. DISTRIBUTION (ATRD) ===
        add("DISTRIBUTION", "Abonnement fixe", self._formule_prorata("ATRD_fixe"), "{} EUR/an".format(self.euro_an_ATRD_fixe_hors_capacite), "{} jours".format(self.nb_jour), self.euro_ATRD_fixe_hors_capacite, self.euro_an_ATRD_fixe_hors_capacite)
        if self.contrat.type_tarif_acheminement == "T4":
            inf = self._tarif_affiche.get("souscription_annuelle_capacite_euro_kWh_j_inf500", "")
            supp = self._tarif_affiche.get("souscription_annuelle_capacite_euro_kWh_j_supp500", "")
            if self.CJN_MWh_j <= 500:
                souscr_tarif = inf
            elif self.capacite_T4 == "tranches":
                souscr_tarif = "{} (500 MWh/j) puis {}".format(inf, supp)
            else:
                souscr_tarif = supp
            add("DISTRIBUTION", "Souscription capacite CJA", self._formule_prorata("CJA x 1000 x tarif"), "{:.0f} x 1000 kWh/j".format(self.CJN_MWh_j), "{} EUR/kWh/j/an".format(souscr_tarif), self.euro_ATRD_souscript_capa_CJA, self.euro_an_ATRD_souscript_capa_CJA)
        elif self.contrat.type_tarif_acheminement == "TP":
            add("DISTRIBUTION", "Souscription capacite CJA", self._formule_prorata("CJA x 1000 x tarif"), "{:.0f} x 1000 kWh/j".format(self.CJN_MWh_j), "{} EUR/kWh/j/an".format(self._tarif_affiche.get("souscription_annuelle_capacite_euro_kWh_j", "")), self.euro_ATRD_souscript_capa_CJA, self.euro_an_ATRD_souscript_capa_CJA)
            add("DISTRIBUTION", "Terme a la distance", self._formule_prorata("distance x tarif" if self.coefficient_densite == 1 else "distance x tarif x {:g}".format(self.coefficient_densite)), "{:,.0f} m".format(self.distance_m), "{} EUR/m/an".format(self._tarif_affiche.get("terme_annuel_distance_euro_m", "")), self.euro_terme_distance, self.euro_an_terme_distance)
        if self.euro_terme_debit:
            add("DISTRIBUTION", "Terme de débit normalisé", self._formule_prorata("(débit - 40) x terme"), "{:g} Nm3/h".format(self.contrat.debit_normalise_Nm3_h), "{} EUR/an/Nm3/h".format(self._tarif_affiche.get("terme_debit_normalise_euro_an_Nm3_h", "")), self.euro_terme_debit, self.euro_an_terme_debit)
        add("DISTRIBUTION", "= ATRD fixe total", "Abon + Souscription" + (" + Distance" if self.contrat.type_tarif_acheminement == "TP" else ""), "", "", self.euro_ATRD_fixe_total, self.euro_an_ATRD_fixe_total)
        add("DISTRIBUTION", "Terme quantite (variable)", "kWh x prix_prop", "{:,.0f} kWh".format(self.facture.kWh_total), "{} EUR/kWh".format(self.prix_proportionnel_euro_kWh), self.euro_ATRD_variable)
        add("DISTRIBUTION", "= TOTAL DISTRIBUTION (ATRD)", "Fixe + Variable", "", "", self.euro_ATRD_total, self.euro_an_ATRD_total)

        # === 4. TAXES ET CONTRIBUTIONS ===
        add("TAXES", "CTA part distribution", "Assiette x {:.2f}%".format(self.cta_distribution_rate * 100), "Assiette = {:.2f} EUR (ATRD fixe)".format(self.euro_assiette_CTA_distribution), "{:.2f}%".format(self.cta_distribution_rate * 100), self.euro_CTA_distribution, self.euro_an_CTA_distribution)
        add("TAXES", "CTA part transport", "Assiette x {:.2f}%".format(self.cta_transport_rate * 100), "Assiette = {:.2f} EUR (ATRD fixe x {:.2f}%)".format(self.euro_assiette_CTA_transport, self.cta_coeff_proportionnalite * 100), "{:.2f}%".format(self.cta_transport_rate * 100), self.euro_CTA_transport, self.euro_an_CTA_transport)
        add("TAXES", "= CTA total", "CTA_distrib + CTA_transp", "", "", self.euro_CTA, self.euro_an_CTA)
        add("TAXES", "Accise gaz (ex-TICGN)", "kWh x taux_accise", "{:,.0f} kWh".format(self.facture.kWh_total), "{} EUR/kWh".format(self.ticgn_rate), self.euro_TICGN)
        add("TAXES", "= TOTAL TAXES", "CTA + Accise", "", "", self.taxes_contributions)

        # === TOTAUX ===
        add("TOTAUX", "Acheminement (Transport+Distrib)", "ATRT + ATRD", "", "", self.euro_acheminement_transport_distribution)
        add("TOTAUX", "Total HT", "Fourniture + Achemin + Taxes", "", "", self.euro_total_HTVA)
        # Libellés TVA tirés des taux appliqués (coefficients_gaz_TVA.json) ;
        # « TVA 5,5% » était écrit en dur alors que l'abonnement est à 20 %
        # depuis le 2025-08-01.
        def _taux(t):
            return "proratisé" if isinstance(t, str) else "{:g}%".format(round(t * 100, 2)).replace(".", ",")
        t_abo, t_conso = _taux(self.tva_abonnement_rate), _taux(self.tva_consommation_rate)
        add("TOTAUX", "TVA {} (fixe + CTA)".format(t_abo), "(Fixe + CTA) x {}".format(t_abo), "", "", self.euro_TVA_abonnement)
        add("TOTAUX", "TVA {} (var+molecule+accise)".format(t_conso), "(Var + Mol + Accise) x {}".format(t_conso), "", "", self.euro_TVA_consommation)
        add("TOTAUX", "Total TVA", "TVA abonnement + TVA consommation", "", "", self.euro_TVA)
        add("TOTAUX", "= TOTAL TTC", "HT + TVA", "", "", self.euro_total_TTC)

        # === COUTS UNITAIRES ===
        add("EUR/MWh", "Distribution variable", "ATRD_var / MWh", "", "", self.cout_variable_ATRD_euro_par_MWh)
        add("EUR/MWh", "Accise gaz", "Accise / MWh", "", "", self.cout_TICGN_euro_par_MWh)
        add("EUR/MWh", "Molecule gaz", "Molecule / MWh", "", "", self.cout_molecule_gaz_euro_par_MWh)
        add("EUR/MWh", "= Total HTVA", "Total_HT / MWh", "", "", self.cout_euro_HTVA_par_MWh)

        self.df_results = pd.DataFrame(rows)

        if not self.detail:
            self.df_results = self.df_results[
                self.df_results["Section"].isin(["FOURNITURE", "TRANSPORT", "DISTRIBUTION", "TAXES", "TOTAUX", "EUR/MWh"])
            ].reset_index(drop=True)

        self._build_section_dfs()

    def _build_section_dfs(self):
        """Séparer df_results en DataFrames par section (Option B)."""
        if self.df_results is None or self.df_results.empty:
            return
        section_map = {
            "df_contrat": ["CONTRAT", "FACTURE", "CJN"],
            "df_fourniture": ["FOURNITURE"],
            "df_transport": ["TRANSPORT"],
            "df_distribution": ["DISTRIBUTION"],
            "df_taxes": ["TAXES"],
            "df_totaux": ["TOTAUX", "EUR/MWh"],
        }
        for attr, sections in section_map.items():
            mask = self.df_results["Section"].isin(sections)
            setattr(self, attr, self.df_results[mask].reset_index(drop=True))


    def get_dataframes(self):
        """Retourner un dict de tous les DataFrames de section."""
        return {
            "df_contrat": getattr(self, "df_contrat", None),
            "df_fourniture": getattr(self, "df_fourniture", None),
            "df_transport": getattr(self, "df_transport", None),
            "df_distribution": getattr(self, "df_distribution", None),
            "df_taxes": getattr(self, "df_taxes", None),
            "df_totaux": getattr(self, "df_totaux", None),
            "df_results": self.df_results,
        }

    def __repr__(self):
        pd.set_option('display.max_rows', None)
        pd.set_option('display.max_colwidth', 55)
        pd.set_option('display.width', 160)
        return self.df_results.to_string(index=False)

    def plot(self, title="Facture Gaz : les composantes principales", figsize=(8, 6)):
        """Affiche un donut plot de la répartition ATRD/ATRT/Taxes."""
        labels = ['Acheminement (Distribution et Transport)', 'Consommation de gaz (Fournisseur)','Taxes et Contributions']
        values = [self.euro_ATRD_total+self.euro_total_ATRT, self.euro_molecule_gaz,self.taxes_contributions ]
        colors = ['#4CAF50', '#FFC107', '#FF5722']

        total = sum(values)
        fig, ax = plt.subplots(figsize=figsize)
        wedges, texts, autotexts = ax.pie(
            values,
            labels=None,
            autopct='%1.1f%%',
            startangle=90,
            colors=colors,
            wedgeprops=dict(width=0.4, edgecolor='w'),
            pctdistance=0.8,
            textprops={'fontsize': 12}
        )
        ax.axis('equal')
        plt.title(title, fontsize=12, pad=16)
        ax.text(0, 0, f"{total:,.2f} €", ha='center', va='center', fontsize=14, fontweight='bold')

        # Légende
        y_start = -0.05
        y_step = 0.07
        x_rect = -0.12
        x_text = -0.05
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


    def plot_detail(self, title="Détail des Composantes de la Facture Gaz (ATRD/ATRT/Taxes et Contributions)", figsize=(16, 6)):
        # Vérification des données nécessaires
        necessary_attrs = [
            'euro_ATRD_fixe_hors_capacite', 'euro_ATRD_souscript_capa_CJA', 'euro_ATRD_variable',
            'euro_ATRT_TCS', 'euro_ATRT_TCR', 'euro_ATRT_TCL', 'euro_ATRT_compensation_stockage',
            'euro_CTA', 'euro_TICGN'
        ]
        for attr in necessary_attrs:
            if getattr(self, attr, None) is None:
                print(f"Attribut {attr} non défini.")
                return

        # === Distribution (ATRD) ===
        atrd_labels = ['Fixe (hors capacité)', 'Souscription capacité', 'Variable']
        atrd_values = [
            self.euro_ATRD_fixe_hors_capacite,
            self.euro_ATRD_souscript_capa_CJA,
            self.euro_ATRD_variable
        ]

        # === Transport (ATRT) ===
        atrt_labels = ['Réseau principal TCS', 'Régional TCR', 'Capacité livraison TCL', 'Compensation stockage TS']
        atrt_values = [
            self.euro_ATRT_TCS,
            self.euro_ATRT_TCR,
            self.euro_ATRT_TCL,
            self.euro_ATRT_compensation_stockage
        ]

        # === Taxes et Contributions ===
        taxes_labels = ['CTA', 'TICGN']
        taxes_values = [
            self.euro_CTA,
            self.euro_TICGN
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
        plot_waterfall(axs[0], atrd_labels, atrd_values, "Distribution (ATRD)")
        plot_waterfall(axs[1], atrt_labels, atrt_values, "Transport (ATRT)")
        plot_waterfall(axs[2], taxes_labels, taxes_values, "Taxes et Contributions")

        plt.suptitle(title, fontsize=16, y=0.97)
        plt.tight_layout(rect=[0, 0, 1, 0.93])
        plt.show()

    def plot_euro_MWh(self, title="Décomposition du coût en €/MWh (HTVA)", figsize=(8, 6)):
        labels = [
            "Variable ATRD (€/MWh)",
            "TICGN (€/MWh)",
            "Molécule gaz (€/MWh)",
            "Total HTVA (€/MWh)"
        ]
        # Accumulation pour les 3 premières composantes
        values = [
            self.cout_variable_ATRD_euro_par_MWh,
            self.cout_TICGN_euro_par_MWh,
            self.cout_molecule_gaz_euro_par_MWh
        ]
        cum_values = [0]
        for v in values:
            cum_values.append(cum_values[-1] + v)
        # La 4e barre (total HTVA) n'est pas accumulée
        total_htva = self.cout_euro_HTVA_par_MWh

        colors = ['#4CAF50', '#FFC107', '#2196F3', '#9E9E9E']
        fig, ax = plt.subplots(figsize=figsize)

        # Barres en cascade (accumulation)
        for i, (label, val, color) in enumerate(zip(labels[:3], values, colors)):
            ax.bar(i, val, bottom=cum_values[i], color=color, edgecolor='black')
            y_text = cum_values[i] + val / 2
            ax.text(i, y_text, f"{val:.2f} €/MWh", ha='center', va='center', fontsize=10, color='black')

        # Barre du total HTVA (non accumulée)
        ax.bar(3, total_htva, color=colors[3], edgecolor='black')
        ax.text(3, total_htva / 2, f"{total_htva:.2f} €/MWh", ha='center', va='center', fontsize=10, color='black')

        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30, ha='right')
        ax.axhline(0, color='black', linewidth=0.8)
        ax.set_title(f"{title}\nTotal HTVA : {self.cout_euro_HTVA_par_MWh:.2f} €/MWh", fontsize=12)
        ax.grid(axis='y', linestyle='--', alpha=0.5)
        plt.tight_layout()
        plt.show()