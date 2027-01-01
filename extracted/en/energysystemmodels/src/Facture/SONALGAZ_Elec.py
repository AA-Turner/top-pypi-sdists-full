"""Facture d'électricité SONALGAZ (HTA 41 à 44, HTB 31 et 32, BT 51 à 54).

COMPTAGE CÔTÉ BT D'UN ABONNÉ HTA (VB157, 23/12/2026) : quand le compteur est en aval du transformateur du client, le
distributeur ajoute les pertes du poste aux énergies lues. Quatre entrées facultatives de ``input_Facture``, ``None``
par défaut (aucune majoration) :
    E_facturée = E_lue·(1 + BT_active_pct/100) + BT_active_kW·h_poste
    W_facturée = W_lue·(1 + BT_reactive_pct/100) + BT_reactive_kvar·h_période
Heures par jour : nuit 7,5, pointe 4, pleines 12,5 (CREG, fiche HTA-MP, p. 4). Les coefficients se lisent sur la
facture du site : aucun texte publié ne les confirme, il n'y a donc pas de valeur par défaut. Les dates de la facture
sont comptées bornes comprises (du 1er au 31 = 31 jours).

PÉRIODE (23/12/2026) : redevance, PMD et PMA sont des prix par mois (brochure CREG 2016 « haute tension A et moyenne
pression », p. 5 et 8) ; elles sont comptées autant de fois que la période a de mois. Avant, une période HTA ou HTB
n'en comptait toujours qu'un. ``input_Facture(nb_mois=...)`` impose la durée ; ``nb_mois=1`` = ancien calcul en HT,
``nb_mois=3`` en BT. La BT reste facturée au trimestre au minimum. La taxe d'habitation et le soutien de l'État sont des
montants saisis pour toute la période : ils ne sont pas multipliés.
RÉACTIF : le seuil de 50 % s'apprécie chaque mois. Sur plusieurs mois, le calcul compare les totaux ; il est exact si tous
les mois sont du même côté du seuil. Sinon il est trop bas, le malus étant plus cher que la bonification : un
avertissement le dit, calculer alors mois par mois.

VALIDITÉ DU BARÈME : dernières factures émises qui le confirment, tarifs 41 et 42, mars 2025 ; au-delà,
``bareme_confirme`` vaut False. Aucune facture HTB ou BT émise n'a été vérifiée.
"""
import copy
from datetime import date
import json
import math
import os
from dateutil.parser import parse
import pandas as pd
from Facture.df_utils import add_row, build_section_df, format_number
from Facture.SONALGAZ_periode import periode_facturee, reserve_bareme

current_directory = os.path.dirname(os.path.abspath(__file__))
coefficients_file_path = os.path.join(current_directory, 'coefficients_sonalgaz_elec.json')

#: Fin des dernières factures émises reproduites avec ce barème (tarifs 41 et 42, mars 2025).
BAREME_CONFIRME_JUSQU_AU = date(2025, 3, 31)


class input_Facture:
    def __init__(self, start, end, 
                 kWh_pointe=0, kWh_pleine=0, kWh_jour=0, 
                 kWh_nuit=0, kWh_hors_pointe=0, kWh_poste_unique=0,
                 cadran_1_kWh=None, cadran_2_kWh=None, cadran_3_kWh=None,
                 kvarh_reactif=0,
                 PMA_kW=0,
                 taxe_produits_energetiques_cDA_kWh=None,  # None = défaut (3 cDA/kWh en HTA, 0 en BT) ; 0 = pas de taxe
                 Soutien_etat=0,
                 Taxe_Habitation=200,  # Valeur par defaut selon classeur Excel
                 # Comptage côté BT d'un abonné HTA : coefficients LUS SUR LA FACTURE, None = aucune majoration
                 BT_active_pct=None,       # pertes actives proportionnelles (% de l'énergie lue)
                 BT_active_kW=None,        # pertes actives à vide (kW)
                 BT_reactive_pct=None,     # pertes réactives proportionnelles (% de l'énergie lue)
                 BT_reactive_kvar=None,    # pertes réactives à vide (kvar)
                 nb_mois=None):            # mois facturés ; None = déduit des dates
        if not isinstance(start, date):
            start = parse(start).date()
        if not isinstance(end, date):
            end = parse(end).date()
        
        self.start = start
        self.end = end
        self.kWh_pointe = kWh_pointe
        self.kWh_pleine = kWh_pleine
        self.kWh_jour = kWh_jour
        self.kWh_nuit = kWh_nuit
        self.kWh_hors_pointe = kWh_hors_pointe
        self.kWh_poste_unique = kWh_poste_unique
        self.cadran_1_kWh = cadran_1_kWh
        self.cadran_2_kWh = cadran_2_kWh
        self.cadran_3_kWh = cadran_3_kWh
        self.kvarh_reactif = kvarh_reactif
        self.PMA_kW = PMA_kW
        self.taxe_produits_energetiques_cDA_kWh = taxe_produits_energetiques_cDA_kWh
        self.Soutien_etat = Soutien_etat
        self.Taxe_Habitation=Taxe_Habitation
        self.BT_active_pct = BT_active_pct
        self.BT_active_kW = BT_active_kW
        self.BT_reactive_pct = BT_reactive_pct
        self.BT_reactive_kvar = BT_reactive_kvar
        self.nb_mois = nb_mois
class input_Contrat:
    def __init__(self, code_tarif="41", PMD_kW=0):
        self.code_tarif = code_tarif
        self.PMD_kW = PMD_kW
        # La tension sera déterminée automatiquement dans get_coefficients

class Sonalgaz_Elec:
    DEFAULT_TAXE_PRODUITS_ENERGETIQUES_CDA_KWH_HTA = 3
    SUPPORTED_HTA_CODES = ("41", "42", "43", "44")

    def __init__(self, contrat, facture):
        self.contrat = contrat
        self.facture = facture
        #: Comptage côté BT : facture lue au compteur, puis facture majorée ; None sans majoration
        self.facture_lue = None
        self._facture_majoree = None
        self.coefficients = None
        self.nb_jours = (self.facture.end - self.facture.start).days + 1
        #: Mois facturés, libellé de la période et réserves : renseignés par calculate()
        self.nb_mois = None
        self.periode_facturee = None
        self.bareme_confirme = None
        self.avertissements = []
        
        # Montants calculés
        self.montant_fixe = 0
        self.montant_PMD = 0
        self.montant_PMA = 0
        self.montant_energie = 0
        self.montant_reactif = 0
        self.montant_total = 0
        self.montant_tva = 0
        self.montant_total_ttc = 0
        self.montant_taxe_produits_energetiques = 0
        self.montant_taxe_habitation = 0
        self.montant_soutien_etat = 0
        self.montant_total_facture = 0
        self.simulation_tarifs_result = None
        self.df_simulation_tarifs = build_section_df([])
        
        # DataFrame pour le résumé
        self.df = pd.DataFrame(columns=["Composante", "Montant (DA)"])

    def get_coefficients(self):
        """Récupère les coefficients selon le code tarif."""
        with open(coefficients_file_path, 'r') as f:
            data = json.load(f)
            
        for coef in data["coefficients"]:
            if (coef["code_tarif"] == self.contrat.code_tarif and
                parse(coef["date_debut"]).date() <= self.facture.start <= parse(coef["date_fin"]).date()):
                # Détermine la tension à partir du code tarif trouvé
                self.contrat.tension = coef["tension"]
                self.coefficients = coef  # Stocke les coefficients
                return coef
                
        raise ValueError(f"Aucun coefficient trouvé pour le code tarif {self.contrat.code_tarif}")

    def calculate(self, include_simulation=True):
        """Calcule tous les éléments de la facture selon le niveau de tension."""
        self._appliquer_comptage_BT()
        # Si les 3 cadrans sont renseignés pour un code HTA 41/42/43/44,
        # on applique le mapping automatiquement au tarif saisi.
        if self._has_three_cadrans(self.facture) and str(self.contrat.code_tarif) in self.SUPPORTED_HTA_CODES:
            self._apply_cadrans_to_current_tariff()

        coef = self.get_coefficients()
        tension = coef["tension"]  # Récupère la tension depuis les coefficients
        self._verifier_postes(coef)
        self._determiner_periode(tension)
        
        if tension == "BT":
            self._calculate_BT(coef)
        elif tension in ["HTA", "HTB"]:
            self._calculate_HT(tension, coef)
        else:
            raise ValueError(f"Niveau de tension non reconnu : {tension}")

        # Simulation comparative multi-tarifs uniquement pour HTA sur 3 cadrans,
        # sans perturber les objets internes créés pendant la simulation.
        if (
            include_simulation
            and tension == "HTA"
            and str(self.contrat.code_tarif) in self.SUPPORTED_HTA_CODES
            and self._has_three_cadrans(self.facture)
        ):
            self.simulation_tarifs_result = self.simulate_hta_tariffs_from_cadrans(
                tarif_reference=str(self.contrat.code_tarif),
                include_simulation=False,
            )
            self._build_df_simulation_tarifs()
            self._append_simulation_to_summary_df()

    def _determiner_periode(self, tension):
        """Mois facturés, libellé de la période et avertissements."""
        self.nb_mois, self.periode_facturee, self.avertissements = periode_facturee(
            self.nb_jours, getattr(self.facture, "nb_mois", None), tension == "BT")
        if tension != "BT" and self.nb_mois > 1:
            if self.facture.PMA_kW:
                self.avertissements.append("PMA : la même puissance maximale est comptée pour chacun des {} mois ; "
                                           "calculer mois par mois si elle varie.".format(self.nb_mois))
            if self.facture.kvarh_reactif:
                self.avertissements.append("Réactif : seuil de 50 % appliqué au total de {} mois ; montant minimal si "
                                           "certains mois sont au-dessus et d'autres en dessous.".format(self.nb_mois))
        reserve = reserve_bareme(self.facture.end, BAREME_CONFIRME_JUSQU_AU, "tarifs 41 et 42")
        self.bareme_confirme = reserve is None
        if reserve:
            self.avertissements.append(reserve)

    #: Heures par jour de chaque poste en HTA (CREG, fiche HTA-MP, p. 4) ; les postes regroupés sont des sommes.
    HEURES_POSTES = {
        "cadran_1_kWh": 7.5, "cadran_2_kWh": 4.0, "cadran_3_kWh": 12.5,      # nuit, pointe, pleines
        "kWh_nuit": 7.5, "kWh_pointe": 4.0, "kWh_pleine": 12.5,
        "kWh_jour": 16.5, "kWh_hors_pointe": 20.0, "kWh_poste_unique": 24.0,
    }
    PERTES_BT = ("BT_active_pct", "BT_active_kW", "BT_reactive_pct", "BT_reactive_kvar")

    def _appliquer_comptage_BT(self):
        """Remplace ``facture`` par une copie majorée des pertes du poste ; l'original reste dans ``facture_lue``."""
        if self._facture_majoree is not None and self.facture is self._facture_majoree:
            self.facture = self.facture_lue          # nouveau calcul : repartir des énergies lues
        self.facture_lue = self._facture_majoree = None
        pertes = {k: getattr(self.facture, k, None) for k in self.PERTES_BT}
        if all(v is None for v in pertes.values()):
            return
        code = str(self.contrat.code_tarif)
        if code not in self.SUPPORTED_HTA_CODES:
            raise ValueError("Comptage côté BT : majorations réservées aux tarifs HTA {} (reçu {}).".format(
                ", ".join(self.SUPPORTED_HTA_CODES), code))
        for k, v in pertes.items():
            if v is not None and not (isinstance(v, (int, float)) and math.isfinite(v) and v >= 0):
                raise ValueError("{} : nombre positif ou nul attendu (reçu {!r}).".format(k, v))
        lue, f = self.facture, copy.copy(self.facture)
        if self._has_three_cadrans(lue):
            postes = ("cadran_1_kWh", "cadran_2_kWh", "cadran_3_kWh")
        else:
            coef = self.get_coefficients()
            self._verifier_postes(coef)
            postes = [a for a, cle in self.POSTES_PRIX.items() if coef.get(cle)]
        for a in postes:
            setattr(f, a, (getattr(lue, a) or 0) * (1 + (pertes["BT_active_pct"] or 0) / 100)
                    + (pertes["BT_active_kW"] or 0) * self.HEURES_POSTES[a] * self.nb_jours)
        f.kvarh_reactif = (lue.kvarh_reactif * (1 + (pertes["BT_reactive_pct"] or 0) / 100)
                           + (pertes["BT_reactive_kvar"] or 0) * 24 * self.nb_jours)
        for k in self.PERTES_BT:
            setattr(f, k, None)                      # la simulation des autres tarifs ne majore pas une seconde fois
        self.facture_lue, self.facture, self._facture_majoree = lue, f, f

    #: Poste de consommation -> clé de prix du barème (cDA/kWh).
    POSTES_PRIX = {
        "kWh_pointe": "point_cDA_kWh",
        "kWh_pleine": "Pleine_cDA_kWh",
        "kWh_jour": "jour_cDA_kWh",
        "kWh_hors_pointe": "hors_pointe_cDA_kWh",
        "kWh_nuit": "Nuit_cDA_kWh",
        "kWh_poste_unique": "Poste_unique_cDA_kWh",
    }

    def _verifier_postes(self, coef):
        """Refuse une consommation saisie sur un poste que le tarif n'a pas.

        Avant le 28/09/2026, ``kWh_jour`` saisi en tarif 41 (prix du poste
        « jour » nul dans le barème) était facturé 0 DA mais comptait dans le
        seuil réactif (50 % de l'énergie active). Les tarifs à tranches (54M,
        54NM) ne connaissent que ``kWh_poste_unique``.
        """
        a_tranches = "Tranche_1_cDA_kWh" in coef
        hors_tarif = []
        for attr, cle in self.POSTES_PRIX.items():
            kwh = getattr(self.facture, attr, 0) or 0
            if not kwh:
                continue
            if a_tranches:
                if attr != "kWh_poste_unique":
                    hors_tarif.append(attr)
            elif not coef.get(cle):
                hors_tarif.append(attr)
        if hors_tarif:
            postes = [a for a, c in self.POSTES_PRIX.items()
                      if (a == "kWh_poste_unique" if a_tranches else coef.get(c))]
            raise ValueError(
                "Tarif {} : consommation saisie sur un poste que le tarif ne facture pas ({}). "
                "Postes du tarif : {}.".format(self.contrat.code_tarif, ", ".join(hors_tarif),
                                               ", ".join(postes)))

    def _calculate_tranches(self, energie_mensuelle, coef):
        """Montant mensuel (DA) d'un barème à tranches (codes BT 54M, 54NM).

        Tranche i : prix ``Tranche_i_cDA_kWh``, borne haute cumulée
        ``Tranche_i_lim_kWh_mois`` ; la première tranche sans borne prend le
        reste. Ajoutée le 28/09/2026 : ``_calculate_BT`` l'appelait sans
        qu'elle existe (AttributeError).
        """
        montant = 0.0
        energie_restante = energie_mensuelle
        borne_basse = 0.0
        self.tranches_detail = []
        i = 1
        while energie_restante > 0 and "Tranche_{}_cDA_kWh".format(i) in coef:
            prix = coef["Tranche_{}_cDA_kWh".format(i)]
            borne = coef.get("Tranche_{}_lim_kWh_mois".format(i))
            energie = energie_restante if borne is None else min(energie_restante, borne - borne_basse)
            montant += energie * prix / 100
            self.tranches_detail.append((i, energie, prix))
            energie_restante -= energie
            if borne is None:
                break
            borne_basse = borne
            i += 1
        if energie_restante > 1e-9:
            raise ValueError("Barème {} : {:.2f} kWh/mois au-delà de la dernière tranche bornée "
                             "et aucune tranche ouverte.".format(coef.get("code_tarif", "?"), energie_restante))
        return montant

    def _calculate_BT(self, coef):
        """Calcul spécifique pour la Basse Tension."""
        # 1. Redevance Fixe (trimestrielle)
        self.montant_fixe = coef["fixe_DA_mois"] * self.nb_mois

        # 2. Facturation PMD
        self.montant_PMD = coef["souscription_DA_kW_mois"] * self.contrat.PMD_kW * self.nb_mois

        # 3. Energie Active selon code tarif
        if self.contrat.code_tarif in ["51M", "51NM", "52M", "52NM", "53M", "53NM"]:
            # Calcul par poste horaire
            self.montant_energie = (
                coef["point_cDA_kWh"]/100 * self.facture.kWh_pointe +
                coef["Pleine_cDA_kWh"]/100 * self.facture.kWh_pleine +
                coef["jour_cDA_kWh"]/100 * self.facture.kWh_jour +
                coef["hors_pointe_cDA_kWh"]/100 * self.facture.kWh_hors_pointe +
                coef["Nuit_cDA_kWh"]/100 * self.facture.kWh_nuit +
                coef["Poste_unique_cDA_kWh"]/100 * self.facture.kWh_poste_unique
            )
        elif self.contrat.code_tarif in ["54M", "54NM"]:
            # Calcul par tranches
            energie_mensuelle = self.facture.kWh_poste_unique / self.nb_mois  # moyenne mensuelle
            self.montant_energie = self._calculate_tranches(energie_mensuelle, coef) * self.nb_mois

        # 4. Total trimestriel
        self.montant_total = (
            self.montant_fixe +
            self.montant_PMD +
            self.montant_energie
        )

        # Taxe sur vente de produits énergétiques (hors HTVA)
        self.montant_taxe_produits_energetiques = self._calculate_taxe_produits_energetiques()
        self.montant_taxe_habitation = self._get_taxe_habitation()
        self.montant_soutien_etat = self._get_soutien_etat()

        # TVA (19% sur HTVA)
        self.montant_tva = self.montant_total * 0.19
        self.montant_total_ttc = self.montant_total + self.montant_tva
        self.montant_total_facture = (
            self.montant_total_ttc
            + self.montant_taxe_habitation
            + self.montant_taxe_produits_energetiques
            - self.montant_soutien_etat
        )

        # Mise à jour du DataFrame de résumé — montants trimestriels (x 3) :
        # ils étaient libellés « DA/mois » avant le 28/09/2026.
        self._update_dataframe(self.periode_facturee)

    def _calculate_HT(self, niveau, coef):
        """Calcul spécifique pour la Haute et Très Haute Tension (HTA/HTB)."""
        # 1. Redevance Fixe
        self.montant_fixe = coef["fixe_DA_mois"] * self.nb_mois
        
        # 2. Facturation PMD (Puissance Mise à Disposition)
        self.montant_PMD = coef["souscription_DA_kW_mois"] * self.contrat.PMD_kW * self.nb_mois
        
        # 3. Facturation PMA (Puissance Maximale Absorbée)
        self.montant_PMA = coef["absorbee_DA_kW_mois"] * self.facture.PMA_kW * self.nb_mois
        
        # 4. Energie Active selon le code tarif
        self.montant_energie = 0
        if niveau == "HTB" and self.contrat.code_tarif == "31":
            self.montant_energie = (
                coef["point_cDA_kWh"]/100 * self.facture.kWh_pointe +
                coef["Pleine_cDA_kWh"]/100 * self.facture.kWh_pleine +
                coef["Nuit_cDA_kWh"]/100 * self.facture.kWh_nuit
            )
        elif niveau == "HTB" and self.contrat.code_tarif == "32":
            self.montant_energie = coef["Poste_unique_cDA_kWh"]/100 * self.facture.kWh_poste_unique
        elif niveau == "HTA":
            self.montant_energie = (
                coef["point_cDA_kWh"]/100 * self.facture.kWh_pointe +
                coef["Pleine_cDA_kWh"]/100 * self.facture.kWh_pleine +
                coef["jour_cDA_kWh"]/100 * self.facture.kWh_jour +
                coef["hors_pointe_cDA_kWh"]/100 * self.facture.kWh_hors_pointe +
                coef["Nuit_cDA_kWh"]/100 * self.facture.kWh_nuit +
                coef["Poste_unique_cDA_kWh"]/100 * self.facture.kWh_poste_unique
            )

        # 5. Energie Réactive (uniquement pour HTA et HTB)
        energie_totale = (
            self.facture.kWh_pointe +
            self.facture.kWh_pleine +
            self.facture.kWh_jour +
            self.facture.kWh_nuit +
            self.facture.kWh_hors_pointe +
            self.facture.kWh_poste_unique
        )
        
        # Calcul du seuil de dépassement (50% de l'énergie active)
        seuil_reactif = 0.5 * energie_totale
        
        # Calcul du dépassement ou du non-dépassement
        depassement = self.facture.kvarh_reactif - seuil_reactif
        print(f"dépassement réactif : {depassement} kvarh (seuil : {seuil_reactif} kvarh)")
        
        # Application du tarif selon dépassement ou non
        if depassement > 0:
            # Malus sur le dépassement
            self.montant_reactif = depassement * coef["reactive_malus_cDA_kvarh"]/100
        else:
            # Bonus sur l'énergie réactive en dessous du seuil
            self.montant_reactif = depassement * coef["reactive_bonus_cDA_kvarh"]/100

        # 6. Total
        self.montant_total = (
            self.montant_fixe +
            self.montant_PMD +
            self.montant_PMA +
            self.montant_energie +
            self.montant_reactif
        )

        # Calcul de la TVA (19% sur l'énergie HT)
        self.montant_tva = self.montant_total * 0.19

        # Taxe sur vente de produits énergétiques (hors HTVA)
        self.montant_taxe_produits_energetiques = self._calculate_taxe_produits_energetiques()
        self.montant_taxe_habitation = self._get_taxe_habitation()
        self.montant_soutien_etat = self._get_soutien_etat()
        
        # Calcul du total TTC
        self.montant_total_ttc = self.montant_total + self.montant_tva
        self.montant_total_facture = (
            self.montant_total_ttc
            + self.montant_taxe_habitation
            + self.montant_taxe_produits_energetiques
            - self.montant_soutien_etat
        )

        # Mise à jour du DataFrame
        self._update_dataframe(self.periode_facturee)

    def _update_dataframe(self, periode="mois"):
        """Mise à jour du DataFrame avec les résultats."""
        # Calcul des énergies totales en MWh/Mvarh
        energie_active_MWh = (
            self.facture.kWh_pointe +
            self.facture.kWh_pleine +
            self.facture.kWh_jour +
            self.facture.kWh_nuit +
            self.facture.kWh_hors_pointe +
            self.facture.kWh_poste_unique
        ) / 1000  # Conversion en MWh
        
        energie_reactive_Mvarh = self.facture.kvarh_reactif / 1000  # Conversion en Mvarh
        
        # Début du DataFrame avec les consommations
        composantes = [
            ("Energie Active totale (MWh)", f"{energie_active_MWh:,.2f}"),
            ("Energie Réactive totale (Mvarh)", f"{energie_reactive_Mvarh:,.2f}"),
            ("", "")  # Ligne vide pour la séparation
        ]
        
        # Reste des composantes
        composantes.extend([
            (f"Redevance Fixe (DA/{periode})", f"{self.montant_fixe:,.2f}"),
            (f"PMD-Puissance mise à disposition (DA/{periode})", f"{self.montant_PMD:,.2f}")
        ])
        
        if self.contrat.tension in ["HTA", "HTB"]:
            composantes.extend([
                (f"PMA-Puissance maximale atteinte (DA/{periode})", f"{self.montant_PMA:,.2f}")
            ])
            
            # Détail de l'énergie active selon le niveau de tension et code tarif
            coef = self.coefficients
            if self.contrat.tension == "HTB" and self.contrat.code_tarif == "31":
                for poste, kWh in [
                    ("Pointe", self.facture.kWh_pointe),
                    ("Pleine", self.facture.kWh_pleine),
                    ("Nuit", self.facture.kWh_nuit)
                ]:
                    if kWh > 0:
                        # clés du barème (« Pleine », « Nuit » capitalisées) ; l'ancienne
                        # construction levait KeyError 'pleine_cDA_kWh' (corrigé le 28/09/2026)
                        cle = {"Pointe": "point_cDA_kWh", "Pleine": "Pleine_cDA_kWh",
                               "Nuit": "Nuit_cDA_kWh"}[poste]
                        montant = coef[cle]/100 * kWh
                        composantes.append((f"Energie {poste} (DA/{periode})", f"{montant:,.2f}"))
                        
            elif self.contrat.tension == "HTB" and self.contrat.code_tarif == "32":
                if self.facture.kWh_poste_unique > 0:
                    montant = coef['Poste_unique_cDA_kWh']/100 * self.facture.kWh_poste_unique
                    composantes.append((f"Energie Poste Unique (DA/{periode})", f"{montant:,.2f}"))
                    
            elif self.contrat.tension == "HTA":
                # Mapping des postes horaires selon le code tarif
                postes_tarif = {
                    "41": ["Pointe", "Pleine", "Jour", "Hors Pointe", "Nuit", "Poste Unique"],
                    "42": ["Pointe", "Hors Pointe"],  # Uniquement Pointe et Hors Pointe
                    "43": ["Pointe", "Jour", "Nuit"],
                    "44": ["Poste Unique"]
                }
                
                mapping_coef = {
                    "Pointe": ("point_cDA_kWh", "kWh_pointe"),
                    "Pleine": ("Pleine_cDA_kWh", "kWh_pleine"),
                    "Jour": ("jour_cDA_kWh", "kWh_jour"),
                    "Hors Pointe": ("hors_pointe_cDA_kWh", "kWh_hors_pointe"),
                    "Nuit": ("Nuit_cDA_kWh", "kWh_nuit"),
                    "Poste Unique": ("Poste_unique_cDA_kWh", "kWh_poste_unique")
                }
                
                for poste in postes_tarif.get(self.contrat.code_tarif, []):
                    coef_name, attr_name = mapping_coef[poste]
                    kWh = getattr(self.facture, attr_name)
                    if kWh > 0:
                        montant = coef[coef_name]/100 * kWh
                        composantes.append((f"Energie {poste} (DA/{periode})", f"{montant:,.2f}"))
            
            if self.montant_reactif != 0:
                composantes.extend([
                    (f"Energie Réactive (DA/{periode})", f"{self.montant_reactif:,.2f}")
                ])
        
        # Calcul du prix moyen par MWh
        energie_totale_MWh = (
            self.facture.kWh_pointe +
            self.facture.kWh_pleine +
            self.facture.kWh_jour +
            self.facture.kWh_nuit +
            self.facture.kWh_hors_pointe +
            self.facture.kWh_poste_unique
        ) / 1000  # Conversion en MWh
        
        prix_moyen_MWh = self.montant_total / energie_totale_MWh if energie_totale_MWh > 0 else 0
       
        composantes.extend([
            (f"Energie Active Total (DA/{periode})", f"{self.montant_energie:,.2f}"),
            (f"Prix moyen énergie active (DA HTVA/MWh)", f"{prix_moyen_MWh:,.2f}"),
            (f"Total HTVA (DA/{periode})", f"{self.montant_total:,.2f}"),
            (f"TVA 19% (DA/{periode})", f"{self.montant_tva:,.2f}"),
            (f"Total TTC (DA/{periode})", f"{self.montant_total_ttc:,.2f}")
        ])

        if self.montant_taxe_produits_energetiques:
            composantes.extend([
                (f"Taxe vente produits énergétiques (DA/{periode})", f"{self.montant_taxe_produits_energetiques:,.2f}")
            ])
        if self.montant_taxe_habitation:
            composantes.extend([
                (f"Taxe habitation (DA/{periode})", f"{self.montant_taxe_habitation:,.2f}")
            ])
        if self.montant_soutien_etat:
            composantes.extend([
                (f"Soutien de l'état (DA/{periode})", f"-{self.montant_soutien_etat:,.2f}")
            ])
        if self.montant_taxe_produits_energetiques or self.montant_taxe_habitation or self.montant_soutien_etat:
            composantes.extend([
                (f"Total Facture (DA/{periode})", f"{self.montant_total_facture:,.2f}")
            ])
        
        self.df = pd.DataFrame(composantes, columns=["Composante", "Montant (DA)"])
        pd.set_option('display.float_format', lambda x: '{:,.2f}'.format(x))

        # --- DataFrames auditables (Option B) ---
        self._build_df_sections(periode)

    def _build_df_sections(self, periode="mois"):
        """Construire les DataFrames auditables avec formules."""
        coef = self.coefficients

        # df_contrat
        rows = []
        add_row(rows, "Code tarif", entrees=self.contrat.code_tarif)
        add_row(rows, "Tension", entrees=self.contrat.tension)
        add_row(rows, "PMD (kW)", entrees=format_number(self.contrat.PMD_kW, 0, "kW"))
        if hasattr(self.facture, "PMA_kW") and self.facture.PMA_kW:
            add_row(rows, "PMA (kW)", entrees=format_number(self.facture.PMA_kW, 0, "kW"))
        add_row(rows, "Période", entrees="{} au {}".format(self.facture.start, self.facture.end))
        if self._get_taxe_habitation() > 0:
            add_row(rows, "Taxe habitation", entrees=format_number(self._get_taxe_habitation(), 2, "DA"))
        if self._get_soutien_etat() > 0:
            add_row(rows, "Soutien de l'état", entrees=format_number(self._get_soutien_etat(), 2, "DA"))
        kWh_total = (self.facture.kWh_pointe + self.facture.kWh_pleine + self.facture.kWh_jour
                     + self.facture.kWh_nuit + self.facture.kWh_hors_pointe + self.facture.kWh_poste_unique)
        add_row(rows, "Énergie active totale", entrees=format_number(kWh_total, 0, "kWh"),
                formule="Somme postes")
        if self.facture.kvarh_reactif:
            add_row(rows, "Énergie réactive", entrees=format_number(self.facture.kvarh_reactif, 0, "kvarh"))
        self.df_contrat = build_section_df(rows)

        # df_fourniture
        rows = []
        x3 = {"mois": "", "trimestre": " x 3"}.get(periode, " x " + periode)
        add_row(rows, "Redevance fixe",
                formule="fixe_DA_mois" + x3,
                coefficient=format_number(coef.get("fixe_DA_mois", 0), 2, "DA/mois"),
                resultat=self.montant_fixe)
        add_row(rows, "PMD (puissance souscrite)",
                formule="PMD x souscription" + x3,
                entrees=format_number(self.contrat.PMD_kW, 0, "kW"),
                coefficient=format_number(coef.get("souscription_DA_kW_mois", 0), 4, "DA/kW/mois"),
                resultat=self.montant_PMD)
        if self.contrat.tension in ["HTA", "HTB"] and self.facture.PMA_kW:
            add_row(rows, "PMA (puissance max atteinte)",
                    formule="PMA x absorbée" + x3,
                    entrees=format_number(self.facture.PMA_kW, 0, "kW"),
                    coefficient=format_number(coef.get("absorbee_DA_kW_mois", 0), 4, "DA/kW/mois"),
                    resultat=self.montant_PMA)

        # Énergie active par poste
        mapping_coef = {
            "Pointe": ("point_cDA_kWh", self.facture.kWh_pointe),
            "Pleine": ("Pleine_cDA_kWh", self.facture.kWh_pleine),
            "Jour": ("jour_cDA_kWh", self.facture.kWh_jour),
            "Nuit": ("Nuit_cDA_kWh", self.facture.kWh_nuit),
            "Hors Pointe": ("hors_pointe_cDA_kWh", self.facture.kWh_hors_pointe),
            "Poste Unique": ("Poste_unique_cDA_kWh", self.facture.kWh_poste_unique),
        }
        for poste, (coef_key, kwh) in mapping_coef.items():
            c_val = coef.get(coef_key, 0)
            if kwh and c_val:
                montant = round(c_val / 100 * kwh, 2)
                add_row(rows, "Énergie {}".format(poste),
                        formule="kWh x cDA/kWh / 100",
                        entrees=format_number(kwh, 0, "kWh/{}".format(periode)),
                        coefficient=format_number(c_val, 4, "cDA/kWh"),
                        resultat=montant)

        # Tranches (codes 54M, 54NM) : moyenne mensuelle du trimestre
        for i, energie, prix in getattr(self, "tranches_detail", []):
            add_row(rows, "Énergie tranche {}".format(i),
                    formule="kWh_mois x cDA/kWh / 100" + x3,
                    entrees=format_number(energie, 2, "kWh/mois"),
                    coefficient=format_number(prix, 4, "cDA/kWh"),
                    resultat=round(energie * prix / 100 * (self.nb_mois if x3 else 1), 2))

        # Réactif
        if hasattr(self, "montant_reactif") and self.montant_reactif != 0:
            seuil = (self.facture.kWh_pointe + self.facture.kWh_pleine + self.facture.kWh_jour
                     + self.facture.kWh_nuit + self.facture.kWh_hors_pointe + self.facture.kWh_poste_unique) * 0.5
            label = "Réactif (malus)" if self.montant_reactif > 0 else "Réactif (bonus)"
            taux_key = "reactive_malus_cDA_kvarh" if self.montant_reactif > 0 else "reactive_bonus_cDA_kvarh"
            add_row(rows, label,
                    formule="(kvarh - seuil_50%) x taux / 100",
                    entrees=format_number(self.facture.kvarh_reactif, 0, "kvarh"),
                    coefficient=format_number(coef.get(taux_key, 0), 4, "cDA/kvarh"),
                    resultat=self.montant_reactif)

        add_row(rows, "= Total énergie active",
                formule="Somme postes",
                resultat=self.montant_energie)
        self.df_fourniture_detail = build_section_df(rows)

        # df_taxes
        rows = []
        add_row(rows, "TVA 19%",
                formule="Total_HT x 19%",
                entrees=format_number(self.montant_total, 2, "DA"),
                coefficient="19%",
                resultat=self.montant_tva)
        if self.montant_taxe_produits_energetiques:
            kWh_total_val = (self.facture.kWh_pointe + self.facture.kWh_pleine + self.facture.kWh_jour
                     + self.facture.kWh_nuit + self.facture.kWh_hors_pointe + self.facture.kWh_poste_unique)
            add_row(rows, "Taxe vente produits énergétiques",
                formule="kWh_total x cDA/kWh / 100",
                entrees=format_number(kWh_total_val, 0, "kWh"),
                coefficient=format_number(self._taux_taxe_produits_energetiques(), 4, "cDA/kWh"),
                resultat=self.montant_taxe_produits_energetiques)
        if self.montant_taxe_habitation:
            add_row(rows, "Taxe habitation",
                formule="Valeur fixe facture",
                coefficient="DA",
                resultat=self.montant_taxe_habitation)
        self.df_taxes = build_section_df(rows)

        # df_totaux
        rows = []
        add_row(rows, "Total HTVA", resultat=self.montant_total)
        add_row(rows, "TVA", resultat=self.montant_tva)
        add_row(rows, "= Total TTC", formule="HTVA + TVA", resultat=self.montant_total_ttc)
        if self.montant_taxe_habitation:
            add_row(rows, "Taxe habitation", resultat=self.montant_taxe_habitation)
        if self.montant_taxe_produits_energetiques:
            add_row(rows, "Taxe vente produits énergétiques", resultat=self.montant_taxe_produits_energetiques)
        if self.montant_soutien_etat:
            add_row(rows, "Soutien de l'état", formule="Aide de l'état (déduction)", resultat=-self.montant_soutien_etat)
        if self.montant_taxe_produits_energetiques or self.montant_taxe_habitation or self.montant_soutien_etat:
            formule_total_facture = "Total TTC"
            if self.montant_taxe_habitation:
                formule_total_facture += " + taxe habitation"
            if self.montant_taxe_produits_energetiques:
                formule_total_facture += " + taxe produits énergétiques"
            if self.montant_soutien_etat:
                formule_total_facture += " - soutien de l'état"
            add_row(rows, "= Total Facture", formule=formule_total_facture,
                    resultat=self.montant_total_facture)
        kWh_total_val = (self.facture.kWh_pointe + self.facture.kWh_pleine + self.facture.kWh_jour
                         + self.facture.kWh_nuit + self.facture.kWh_hors_pointe + self.facture.kWh_poste_unique)
        if kWh_total_val > 0:
            add_row(rows, "Coût DA/MWh (HTVA)",
                    formule="Total_HT / MWh",
                    resultat=round(self.montant_total / (kWh_total_val / 1000), 2))
        self.df_totaux = build_section_df(rows)

    def _taux_taxe_produits_energetiques(self):
        """Taux appliqué (cDA/kWh) : celui saisi, 0 compris ; ``None`` = défaut.

        Défaut : 3 cDA/kWh en HTA, 0 en BT. Avant décembre 2026, un taux saisi nul
        ou négatif était remplacé par 3 en HTA : une facture sans cette taxe ne
        pouvait pas être reproduite (VB20).
        """
        taux = getattr(self.facture, "taxe_produits_energetiques_cDA_kWh", None)
        if taux is None:
            hta = getattr(self.contrat, "tension", None) == "HTA"
            return self.DEFAULT_TAXE_PRODUITS_ENERGETIQUES_CDA_KWH_HTA if hta else 0
        if not taux >= 0:
            raise ValueError("taxe_produits_energetiques_cDA_kWh : taux négatif ou illisible (%r) ; "
                             "0 = pas de taxe, None = défaut du tarif" % (taux,))
        return taux

    def _calculate_taxe_produits_energetiques(self):
        """Calcule la taxe sur vente de produits énergétiques à partir de l'énergie active."""
        taux_cda_kwh = self._taux_taxe_produits_energetiques()
        if taux_cda_kwh == 0:
            return 0
        kWh_total_val = (self.facture.kWh_pointe + self.facture.kWh_pleine + self.facture.kWh_jour
                         + self.facture.kWh_nuit + self.facture.kWh_hors_pointe + self.facture.kWh_poste_unique)
        return taux_cda_kwh / 100 * kWh_total_val

    def _get_soutien_etat(self):
        """Retourne le soutien de l'état en DA (valeur >= 0)."""
        val = getattr(self.facture, "Soutien_etat", 0) or 0
        return max(float(val), 0.0)

    def _get_taxe_habitation(self):
        """Retourne la taxe habitation en DA (valeur >= 0)."""
        val = getattr(self.facture, "Taxe_Habitation", 0) or 0
        return max(float(val), 0.0)

    def get_dataframes(self):
        """Retourne un dictionnaire de tous les DataFrames sections."""
        return {
            "df_contrat": getattr(self, "df_contrat", None),
            "df_fourniture_detail": getattr(self, "df_fourniture_detail", None),
            "df_taxes": getattr(self, "df_taxes", None),
            "df_totaux": getattr(self, "df_totaux", None),
            "df_simulation_tarifs": getattr(self, "df_simulation_tarifs", None),
        }

    @staticmethod
    def _has_three_cadrans(facture):
        """Retourne True si les 3 cadrans sont tous renseignés."""
        return all(
            getattr(facture, attr, None) is not None
            for attr in ("cadran_1_kWh", "cadran_2_kWh", "cadran_3_kWh")
        )

    def _apply_cadrans_to_current_tariff(self):
        """Applique les 3 cadrans au tarif courant en remplissant les postes utiles."""
        postes = self._map_cadrans_to_postes(
            str(self.contrat.code_tarif),
            self.facture.cadran_1_kWh,
            self.facture.cadran_2_kWh,
            self.facture.cadran_3_kWh,
        )
        self.facture.kWh_pointe = postes["kWh_pointe"]
        self.facture.kWh_pleine = postes["kWh_pleine"]
        self.facture.kWh_jour = postes["kWh_jour"]
        self.facture.kWh_nuit = postes["kWh_nuit"]
        self.facture.kWh_hors_pointe = postes["kWh_hors_pointe"]
        self.facture.kWh_poste_unique = postes["kWh_poste_unique"]

    def _append_simulation_to_summary_df(self):
        """Ajoute les scénarios multi-tarifs à la table de sortie principale."""
        if not self.simulation_tarifs_result:
            return

        sims = self.simulation_tarifs_result["simulations"]
        tarif_ref = self.simulation_tarifs_result["tarif_reference"]
        best = self.simulation_tarifs_result["tarif_optimal"]
        gain_da = self.simulation_tarifs_result["gain_DA"]
        gain_pct = self.simulation_tarifs_result["gain_pct"]

        rows = [
            ("", ""),
            ("Scenarios autres tarifs HTA (3 cadrans)", ""),
        ]
        for code in self.SUPPORTED_HTA_CODES:
            rows.append(
                (f"Scenario T{code} - Total Facture (DA/{self.periode_facturee})", f"{sims[code]['montant_total_facture']:,.2f}")
            )

        rows.extend(
            [
                ("Tarif de reference", f"T{tarif_ref}"),
                ("Tarif recommande (minimum facture)", f"T{best}"),
                (f"Gain potentiel (DA/{self.periode_facturee})", f"{gain_da:,.2f}"),
                ("Gain potentiel (%)", f"{gain_pct:,.2f}%"),
                ("Suggestion", f"Modifier vers T{best} pour optimiser la facture"),
            ]
        )

        sim_df = pd.DataFrame(rows, columns=["Composante", "Montant (DA)"])
        self.df = pd.concat([self.df, sim_df], ignore_index=True)

    def _build_df_simulation_tarifs(self):
        """Construit le DF standard de simulation tarifaire (nomenclature Option B)."""
        if not self.simulation_tarifs_result:
            self.df_simulation_tarifs = build_section_df([])
            return

        sims = self.simulation_tarifs_result["simulations"]
        tarif_ref = self.simulation_tarifs_result["tarif_reference"]
        best = self.simulation_tarifs_result["tarif_optimal"]
        montant_ref = self.simulation_tarifs_result["montant_reference"]
        montant_opt = self.simulation_tarifs_result["montant_optimal"]
        gain_da = self.simulation_tarifs_result["gain_DA"]
        gain_pct = self.simulation_tarifs_result["gain_pct"]

        rows = []
        add_row(rows, "Scenarios autres tarifs HTA (3 cadrans)")
        for code in self.SUPPORTED_HTA_CODES:
            add_row(
                rows,
                f"Scenario T{code} - Total Facture",
                formule="Simulation 3 cadrans",
                entrees=f"T{code}",
                coefficient="DA/" + self.periode_facturee,
                resultat=sims[code]["montant_total_facture"],
            )

        add_row(rows, "Tarif de reference", entrees=f"T{tarif_ref}")
        add_row(rows, "Montant reference", coefficient="DA/" + self.periode_facturee, resultat=montant_ref)
        add_row(rows, "Tarif recommande", entrees=f"T{best}")
        add_row(rows, "Montant recommande", coefficient="DA/" + self.periode_facturee, resultat=montant_opt)
        add_row(
            rows,
            "Gain potentiel",
            formule="Reference - Recommande",
            coefficient="DA/" + self.periode_facturee,
            resultat=gain_da,
            annuel=gain_da * 12 / self.nb_mois,
        )
        add_row(rows, "Gain potentiel (%)", coefficient="%", resultat=gain_pct)
        add_row(rows, "Suggestion", entrees=f"Modifier vers T{best} pour optimiser la facture")

        self.df_simulation_tarifs = build_section_df(rows)

    @staticmethod
    def _map_cadrans_to_postes(code_tarif, cadran_1_kWh, cadran_2_kWh, cadran_3_kWh):
        """Mappe l'entrée 3 cadrans vers les postes kWh selon T41/T42/T43/T44."""
        c1 = float(cadran_1_kWh)
        c2 = float(cadran_2_kWh)
        c3 = float(cadran_3_kWh)

        postes = {
            "kWh_pointe": 0,
            "kWh_pleine": 0,
            "kWh_jour": 0,
            "kWh_nuit": 0,
            "kWh_hors_pointe": 0,
            "kWh_poste_unique": 0,
        }

        if code_tarif == "41":
            # Regle CADRAN Excel: T41 -> nuit=c1, pointe=c2, pleine=c3
            postes["kWh_nuit"] = c1
            postes["kWh_pointe"] = c2
            postes["kWh_pleine"] = c3
        elif code_tarif == "42":
            postes["kWh_pointe"] = c2
            postes["kWh_hors_pointe"] = c1 + c3
        elif code_tarif == "43":
            postes["kWh_nuit"] = c1
            postes["kWh_jour"] = c2 + c3
        elif code_tarif == "44":
            postes["kWh_poste_unique"] = c1 + c2 + c3
        else:
            raise ValueError(f"Code tarif HTA non supporté pour simulation 3 cadrans: {code_tarif}")

        return postes

    def simulate_hta_tariffs_from_cadrans(self, tarif_reference=None, include_simulation=False):
        """
        Simule T41/T42/T43/T44 a partir des 3 cadrans et retourne le meilleur tarif
        ainsi que le gain vs tarif de reference.
        """
        if not self._has_three_cadrans(self.facture):
            raise ValueError(
                "Les 3 cadrans doivent etre renseignes (cadran_1_kWh, cadran_2_kWh, cadran_3_kWh)."
            )

        if tarif_reference is None:
            tarif_reference = self.contrat.code_tarif
        tarif_reference = str(tarif_reference)

        simulations = {}
        for code in self.SUPPORTED_HTA_CODES:
            postes = self._map_cadrans_to_postes(
                code,
                self.facture.cadran_1_kWh,
                self.facture.cadran_2_kWh,
                self.facture.cadran_3_kWh,
            )

            facture_sim = input_Facture(
                start=self.facture.start,
                end=self.facture.end,
                kvarh_reactif=self.facture.kvarh_reactif,
                PMA_kW=self.facture.PMA_kW,
                taxe_produits_energetiques_cDA_kWh=self.facture.taxe_produits_energetiques_cDA_kWh,
                Soutien_etat=self.facture.Soutien_etat,
                Taxe_Habitation=self.facture.Taxe_Habitation,
                nb_mois=getattr(self.facture, "nb_mois", None),
                cadran_1_kWh=self.facture.cadran_1_kWh,
                cadran_2_kWh=self.facture.cadran_2_kWh,
                cadran_3_kWh=self.facture.cadran_3_kWh,
                **postes,
            )
            contrat_sim = input_Contrat(code_tarif=code, PMD_kW=self.contrat.PMD_kW)
            calc_sim = Sonalgaz_Elec(contrat_sim, facture_sim)
            calc_sim.calculate(include_simulation=include_simulation)

            simulations[code] = {
                "postes_kWh": postes,
                "montant_total": calc_sim.montant_total,
                "montant_tva": calc_sim.montant_tva,
                "montant_total_ttc": calc_sim.montant_total_ttc,
                "montant_total_facture": calc_sim.montant_total_facture,
            }

        if tarif_reference not in simulations:
            raise ValueError(
                f"tarif_reference doit etre dans {self.SUPPORTED_HTA_CODES}, recu: {tarif_reference}"
            )

        tarif_optimal, detail_optimal = min(
            simulations.items(), key=lambda item: item[1]["montant_total_facture"]
        )

        montant_reference = simulations[tarif_reference]["montant_total_facture"]
        montant_optimal = detail_optimal["montant_total_facture"]
        gain_DA = montant_reference - montant_optimal
        gain_pct = (gain_DA / montant_reference * 100) if montant_reference else 0

        return {
            "tarif_reference": tarif_reference,
            "montant_reference": montant_reference,
            "simulations": simulations,
            "tarif_optimal": tarif_optimal,
            "montant_optimal": montant_optimal,
            "gain_DA": gain_DA,
            "gain_pct": gain_pct,
        }

    def __repr__(self):
        if hasattr(self, "df_totaux") and self.df_totaux is not None:
            return self.df_totaux.to_string()
        return f"Sonalgaz_Elec(code_tarif={getattr(self, 'code_tarif', '?')})"

    def plot(self, title="Facture d'Électricité SONALGAZ (DA)", figsize=(8, 6)):
        """Affiche un graphique en donut des composantes principales de la facture."""
        import matplotlib.pyplot as plt          # tracé seulement : cœur sans IHM (invariant n° 5)
        from matplotlib.patches import Rectangle
        # Séparation de l'énergie réactive en bonus/malus
        reactif_bonus = min(0, self.montant_reactif)  # Valeur négative ou 0
        reactif_malus = max(0, self.montant_reactif)  # Valeur positive ou 0
        taxe_val = getattr(self, "montant_taxe_produits_energetiques", 0) or 0
        
        # Ajuster les labels et valeurs selon le type d'énergie réactive
        if reactif_bonus < 0:
            labels = ['Fixe et PMD(Puissance mise à disposition)', 'PMA(Puissance maximale atteinte)', 'Énergie', 'Réactif (bonus)', 'TVA']
            values = [
                self.montant_fixe + self.montant_PMD,
                self.montant_PMA,
                self.montant_energie,
                abs(reactif_bonus),  # Conversion en positif pour l'affichage
                self.montant_tva
            ]
        else:
            labels = ['Fixe et PMD(Puissance mise à disposition)', 'PMA(Puissance maximale atteinte)', 'Énergie', 'Réactif (malus)', 'TVA']
            values = [
                self.montant_fixe + self.montant_PMD,
                self.montant_PMA,
                self.montant_energie,
                reactif_malus,
                self.montant_tva
            ]

        # La taxe produits énergétiques est hors assiette TVA et affichée séparément.
        if taxe_val > 0:
            labels.append('Taxe produits énergétiques (hors TVA)')
            values.append(taxe_val)
        
        colors = ['#4CAF50', '#2196F3', '#F44336', '#9C27B0', '#FFC107', '#607D8B']
        
        total = self.montant_total_facture if taxe_val > 0 else self.montant_total_ttc
        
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
        
        # Ajout du total au centre du donut
        ax.text(0, 0, f"{total:,.2f} DA", ha='center', va='center', fontsize=14, fontweight='bold')
        
        # Légende en bas à gauche avec indication bonus/malus
        y_start = -0.05
        y_step = 0.07
        x_rect = -0.12
        x_text = -0.05
        
        for i, (label, val, color) in enumerate(zip(labels, values, colors)):
            y = y_start - i * y_step
            rect = Rectangle((x_rect, y - 0.02), 0.04, 0.04, facecolor=color, transform=ax.transAxes, clip_on=False)
            ax.add_patch(rect)
            # Affichage du signe négatif pour le bonus
            if "bonus" in label:
                ax.text(x_text, y, f"{label} : -{val:,.2f} DA",
                       transform=ax.transAxes,
                       ha='left', va='center',
                       fontsize=11, weight='bold')
            else:
                ax.text(x_text, y, f"{label} : {val:,.2f} DA",
                       transform=ax.transAxes,
                       ha='left', va='center',
                       fontsize=11, weight='bold')
        
        plt.tight_layout()
        plt.show()

    def plot_detail(self, title="Détail des Composantes de la Facture SONALGAZ", figsize=(16, 6)):
        """Affiche un graphique en cascade (waterfall) des composantes détaillées."""
        import matplotlib.pyplot as plt          # tracé seulement : cœur sans IHM (invariant n° 5)
        fig, axs = plt.subplots(1, 2, figsize=figsize)  # Changé de 3 à 2 graphiques

        def plot_waterfall(ax, labels, values, title):
            cum_values = [0]
            for v in values:
                cum_values.append(cum_values[-1] + v)

            colors = ['green' if v >= 0 else 'red' for v in values]
            for i, (label, val) in enumerate(zip(labels, values)):
                ax.bar(i, val, bottom=cum_values[i], color=colors[i], edgecolor='black')
                y_text = cum_values[i] + val / 2
                ax.text(i, y_text, f"{val:.2f} DA", ha='center', va='center', fontsize=9,
                        color='black' if abs(val) > 20 else 'black')

            total = sum(values)
            ax.set_xticks(range(len(labels)))
            ax.set_xticklabels(labels, rotation=45, ha='right')
            ax.axhline(0, color='black', linewidth=0.8)
            ax.set_title(f"{title}\nTotal : {total:,.2f} DA", fontsize=12)
            ax.grid(axis='y', linestyle='--', alpha=0.5)

        # Composantes fixes
        fixes_labels = ['Redevance Fixe', 'PMD-Puissance mise à disposition', 'PMA-Puissance maximale atteinte']
        fixes_values = [
            self.montant_fixe,
            self.montant_PMD,
            self.montant_PMA
        ]
        plot_waterfall(axs[0], fixes_labels, fixes_values, "Composantes Fixes")

        # Énergie active et réactive
        energie_labels = []
        energie_values = []
        
        # Ajout des composantes d'énergie active selon le code tarif
        if self.contrat.code_tarif == "42":
            energie_labels.extend(['Pointe', 'Hors Pointe'])
            energie_values.extend([
                self.coefficients['point_cDA_kWh']/100 * self.facture.kWh_pointe,
                self.coefficients['hors_pointe_cDA_kWh']/100 * self.facture.kWh_hors_pointe
            ])
        else:
            energie_labels.extend(['Pointe', 'Pleine', 'Jour', 'Nuit', 'Hors Pointe'])
            energie_values.extend([
                self.coefficients['point_cDA_kWh']/100 * self.facture.kWh_pointe,
                self.coefficients['Pleine_cDA_kWh']/100 * self.facture.kWh_pleine,
                self.coefficients['jour_cDA_kWh']/100 * self.facture.kWh_jour,
                self.coefficients['Nuit_cDA_kWh']/100 * self.facture.kWh_nuit,
                self.coefficients['hors_pointe_cDA_kWh']/100 * self.facture.kWh_hors_pointe
            ])
        
        # Ajout de l'énergie réactive
        energie_labels.append('Réactive')
        energie_values.append(self.montant_reactif)

        # Taxes affichées séparément (TVA + taxe produits énergétiques hors TVA)
        energie_labels.append('TVA')
        energie_values.append(self.montant_tva)
        if getattr(self, "montant_taxe_produits_energetiques", 0) > 0:
            energie_labels.append('Taxe produits énergétiques (hors TVA)')
            energie_values.append(self.montant_taxe_produits_energetiques)
        
        plot_waterfall(axs[1], energie_labels, energie_values, "Énergies et Taxes")

        plt.suptitle(title, fontsize=16, y=0.97)
        plt.tight_layout(rect=[0, 0, 1, 0.93])
        plt.show()