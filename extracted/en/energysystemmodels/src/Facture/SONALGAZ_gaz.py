"""Facture de gaz SONALGAZ (tarifs 11, 21T, 21, 22, 23M, 23NM).

SOURCE : décision CREG D/22-15/CD du 29/12/2015, article 10, p. 5 et 6 : redevance fixe en DA/mois, débits en
DA/mois/(th/h), énergie en cDA/th, hors taxes, à compter du 01/01/2016. Une période de plusieurs mois compte donc
autant de redevances et de DMD que de mois (VB150, 23/12/2026) ; avant, une période annuelle n'en comptait qu'un.
Règle : ``SONALGAZ_periode`` ; ``input_Facture(nb_mois=...)`` l'impose (``nb_mois=1`` = ancien calcul).
La brochure CREG 2016 « haute tension A et moyenne pression », p. 12, écrit la même somme sous « Montant mensuel de
la facture ». La basse pression (23M, 23NM) reste facturée au trimestre au minimum.

VALIDITÉ DU BARÈME : le fichier de coefficients court jusqu'en 2030, mais la dernière facture émise qui le confirme
est celle du tarif 11 de mars 2025. Au-delà, ``bareme_confirme`` vaut False et ``avertissements`` le dit.

THERMIE : 1 th = 1,163 kWh (calorie internationale, 4,1868 J). Le module utilisait 1,16222 kWh (calorie
thermochimique, 4,184 J), pour les seules lignes en MWh et en DA/MWh : aucun montant n'en dépend. Ancienne valeur en
option : ``input_Facture(kWh_par_thermie=KWH_PAR_THERMIE_THERMOCHIMIQUE)``.
"""
from datetime import date
import json
import os
from dateutil.parser import parse
import pandas as pd
from Facture.df_utils import add_row, build_section_df, format_number
from Facture.SONALGAZ_periode import periode_facturee, reserve_bareme

current_directory = os.path.dirname(os.path.abspath(__file__))
coefficients_file_path = os.path.join(current_directory, 'coefficients_sonalgaz_gaz.json')

#: 1 thermie en kWh : calorie internationale, 4,1868 J (physique, sans lien avec le barème).
KWH_PAR_THERMIE = 1.163
#: Calorie thermochimique (4,184 J) : valeur du module avant le 23/12/2026.
KWH_PAR_THERMIE_THERMOCHIMIQUE = 1.16222222
#: Fin de la dernière facture émise reproduite avec ce barème (tarif 11, mars 2025).
BAREME_CONFIRME_JUSQU_AU = date(2025, 4, 1)

class input_Facture:
    def __init__(self, start, end,
                 thermies=0,  # Énergie en thermies
                 DMA_thermie_h=0,  # Débit Maximal Absorbé en thermies/h
                 # Montants relevés sur la facture (optionnels, pour comparaison)
                 releve_fixe=None,       # Redevance Fixe (DA)
                 releve_DMD=None,        # DMD - Débit mis à disposition (DA)
                 releve_DMA=None,        # DMA - Débit maximal absorbé (DA)
                 releve_energie=None,    # Energie (DA)
                 releve_total_ht=None,   # Total Energie Hors Taxes (DA)
                 releve_tva=None,        # TVA 19% (DA)
                 # Charges annexes (hors fourniture gaz)
                 redevance_entretien=0,        # Redevance entretien poste de livraison (DA)
                 taxe_produits_energetiques_DA_Th=0.0023,  # Taxe vente produits énergétiques (DA/Th)
                 taxe_habitation=0,            # Taxe d'Habitation (DA)
                 releve_total_facture=None,    # Total Facture (DA)
                 nb_mois=None,                 # Mois facturés ; None = déduit des dates
                 kWh_par_thermie=KWH_PAR_THERMIE):  # Conversion des lignes en MWh (aucun montant)
        if not isinstance(start, date):
            start = parse(start).date()
        if not isinstance(end, date):
            end = parse(end).date()

        self.start = start
        self.end = end
        self.thermies = thermies
        self.DMA_thermie_h = DMA_thermie_h
        # Relevés facture
        self.releve_fixe = releve_fixe
        self.releve_DMD = releve_DMD
        self.releve_DMA = releve_DMA
        self.releve_energie = releve_energie
        self.releve_total_ht = releve_total_ht
        self.releve_tva = releve_tva
        self.releve_total_facture = releve_total_facture
        # Charges annexes
        self.redevance_entretien = redevance_entretien
        self.taxe_produits_energetiques_DA_Th = taxe_produits_energetiques_DA_Th
        self.taxe_habitation = taxe_habitation
        self.nb_mois = nb_mois
        self.kWh_par_thermie = kWh_par_thermie

class input_Contrat:
    def __init__(self, code_tarif="11", DMD_thermie_h=0):  # Débit Mis à Disposition en thermies/h
        self.code_tarif = code_tarif
        self.DMD_thermie_h = DMD_thermie_h

class Sonalgaz_Gaz:
    def __init__(self, contrat, facture):
        self.contrat = contrat
        self.facture = facture
        self.coefficients = None
        self.nb_jours = (self.facture.end - self.facture.start).days + 1
        #: Mois facturés, libellé de la période et réserves : renseignés par calculate()
        self.nb_mois = None
        self.periode_facturee = None
        self.bareme_confirme = None
        self.avertissements = []
        
        # Montants calculés (fourniture gaz)
        self.montant_fixe = 0
        self.montant_DMD = 0
        self.montant_DMA = 0
        self.montant_energie = 0
        self.montant_total = 0  # Total Energie HT
        self.montant_tva = 0    # TVA 19% sur énergie
        # Charges annexes calculées
        self.montant_entretien = 0
        self.montant_tva_prestation = 0
        self.montant_taxe_produits = 0
        self.montant_taxe_habitation = 0
        self.montant_total_facture = 0  # Total Facture (tout inclus)

        # DataFrame pour le résumé
        self.df = pd.DataFrame(columns=["Composante", "Relevé (facture)", "Calculé (Python)", "Écart"])

    def get_coefficients(self):
        """Récupère les coefficients selon le code tarif."""
        with open(coefficients_file_path, 'r') as f:
            data = json.load(f)
            
        for coef in data["coefficients"]:
            if (coef["code_tarif"] == self.contrat.code_tarif and
                parse(coef["date_debut"]).date() <= self.facture.start <= parse(coef["date_fin"]).date()):
                self.coefficients = coef
                return coef
                
        raise ValueError(f"Aucun coefficient trouvé pour le code tarif {self.contrat.code_tarif}")

    def calculate(self):
        """Calcule tous les éléments de la facture selon le niveau de pression."""
        coef = self.get_coefficients()
        self._determiner_periode()
        
        if self.contrat.code_tarif == "23M" or self.contrat.code_tarif == "23NM":
            self._calculate_BP(coef)
        else:
            self._calculate_HP_MP(coef)

    def _determiner_periode(self):
        """Mois facturés, libellé de la période et avertissements."""
        self.nb_mois, self.periode_facturee, self.avertissements = periode_facturee(
            self.nb_jours, self.facture.nb_mois, self.contrat.code_tarif in ("23M", "23NM"))
        if self.contrat.code_tarif == "11" and self.nb_mois > 1 and self.facture.DMA_thermie_h:
            self.avertissements.append("DMA : le même débit maximal est compté pour chacun des {} mois ; "
                                       "calculer mois par mois s'il varie.".format(self.nb_mois))
        reserve = reserve_bareme(self.facture.end, BAREME_CONFIRME_JUSQU_AU, "tarif 11")
        self.bareme_confirme = reserve is None
        if reserve:
            self.avertissements.append(reserve)

    def _calculate_HP_MP(self, coef):
        """Calcul pour Haute et Moyenne Pression."""
        # 1. Redevance Fixe
        self.montant_fixe = coef["fixe_DA_mois"] * self.nb_mois

        # 2. Facturation DMD (Débit Mis à Disposition)
        self.montant_DMD = coef["souscription_DA_thermie_h_mois"] * self.contrat.DMD_thermie_h * self.nb_mois

        # 3. Facturation DMA (uniquement pour tarif 11)
        if self.contrat.code_tarif == "11":
            self.montant_DMA = coef["absorbee_DA_thermie_h_mois"] * self.facture.DMA_thermie_h * self.nb_mois

        # 4. Energie
        self.montant_energie = coef["cDA_thermie"] / 100 * self.facture.thermies

        # 5. Total Energie Hors Taxes
        self.montant_total = (
            self.montant_fixe +
            self.montant_DMD +
            self.montant_DMA +
            self.montant_energie
        )

        # 6. TVA Energie (19%)
        self.montant_tva = self.montant_total * 0.19

        # 7. Charges annexes
        self._calculate_charges_annexes()

        # 8. Total Facture
        self.montant_total_facture = (
            self.montant_total +
            self.montant_tva +
            self.montant_entretien +
            self.montant_tva_prestation +
            self.montant_taxe_produits +
            self.montant_taxe_habitation
        )

        self._update_dataframe(self.periode_facturee)

    def _calculate_BP(self, coef):
        """Calcul pour Basse Pression avec système de tranches."""
        # 1. Redevance Fixe (trimestrielle, ou davantage si la période est plus longue)
        self.montant_fixe = coef["fixe_DA_mois"] * self.nb_mois

        # 2. Energie par tranches
        energie_mensuelle = self.facture.thermies / self.nb_mois  # moyenne mensuelle
        self.montant_energie = self._calculate_tranches(energie_mensuelle, coef) * self.nb_mois

        # 3. Total HTVA
        self.montant_total = self.montant_fixe + self.montant_energie

        # 4. TVA (19%)
        self.montant_tva = self.montant_total * 0.19

        # 5. Charges annexes
        self._calculate_charges_annexes()

        # 6. Total Facture
        self.montant_total_facture = (
            self.montant_total +
            self.montant_tva +
            self.montant_entretien +
            self.montant_tva_prestation +
            self.montant_taxe_produits +
            self.montant_taxe_habitation
        )

        self._update_dataframe(self.periode_facturee)

    def _calculate_tranches(self, energie_mensuelle, coef):
        """Montant mensuel (DA) d'un barème à tranches, prix en cDA/thermie.

        Tranche i : prix ``Tranche_i_cDA_thermie``, borne haute cumulée
        ``Tranche_i_lim_thermie_mois`` ; la première tranche sans borne prend
        tout le reste. Corrigé le 28/09/2026 : la tranche 4 (code 23M) n'était
        pas divisée par 100 — facturée cent fois trop cher — et la dernière
        tranche d'un barème à 3 prix (code 23NM, au-delà de 2 500
        thermies/mois) n'était pas facturée du tout.
        """
        montant = 0.0
        energie_restante = energie_mensuelle
        borne_basse = 0.0
        i = 1
        while energie_restante > 0 and "Tranche_{}_cDA_thermie".format(i) in coef:
            prix_da = coef["Tranche_{}_cDA_thermie".format(i)] / 100
            borne = coef.get("Tranche_{}_lim_thermie_mois".format(i))
            energie = energie_restante if borne is None else min(energie_restante, borne - borne_basse)
            montant += energie * prix_da
            energie_restante -= energie
            if borne is None:
                break
            borne_basse = borne
            i += 1
        if energie_restante > 1e-9:
            raise ValueError("Barème {} : {:.2f} thermies/mois au-delà de la dernière tranche bornée "
                             "et aucune tranche ouverte.".format(coef.get("code_tarif", "?"), energie_restante))
        return montant

    def _calculate_charges_annexes(self):
        """Calcul des charges annexes (hors fourniture gaz)."""
        self.montant_entretien = self.facture.redevance_entretien
        self.montant_tva_prestation = self.montant_entretien * 0.19
        self.montant_taxe_produits = self.facture.taxe_produits_energetiques_DA_Th * self.facture.thermies
        self.montant_taxe_habitation = self.facture.taxe_habitation

    @staticmethod
    def _fmt(val):
        """Formate un nombre ou retourne '—' si None."""
        if val is None:
            return "—"
        return f"{val:,.2f}"

    @staticmethod
    def _ecart(releve, calcule):
        """Calcule l'écart entre relevé et calculé."""
        if releve is None:
            return "—"
        diff = releve - calcule
        pct = (diff / releve * 100) if releve != 0 else 0
        if abs(diff) < 0.01:
            return "OK"
        return f"{diff:+,.2f} ({pct:+.2f}%)"

    def _update_dataframe(self, periode):
        """Mise à jour du DataFrame avec comparaison Relevé vs Calculé."""
        # Conversion thermies en MWh (affichage seulement)
        energie_MWh = self.facture.thermies * self.facture.kWh_par_thermie / 1000

        # Prix moyens
        prix_moyen_thermie = self.montant_total / self.facture.thermies if self.facture.thermies > 0 else 0
        prix_moyen_MWh = self.montant_total / energie_MWh if energie_MWh > 0 else 0

        f = self.facture
        fmt = self._fmt
        ecart = self._ecart

        composantes = [
            ("Energie Gaz (thermies)", f"{f.thermies:,.2f}", "", ""),
            ("Energie Gaz (MWh)", f"{energie_MWh:,.2f}", "", ""),
            ("Prix moyen HTVA (DA/thermie)", "", f"{prix_moyen_thermie:,.4f}", ""),
            ("Prix moyen HTVA (DA/MWh)", "", f"{prix_moyen_MWh:,.2f}", ""),
            ("", "", "", ""),
            (f"Redevance Fixe", fmt(f.releve_fixe), fmt(self.montant_fixe), ecart(f.releve_fixe, self.montant_fixe)),
            (f"DMD (Débit mis à disposition)", fmt(f.releve_DMD), fmt(self.montant_DMD), ecart(f.releve_DMD, self.montant_DMD)),
        ]

        if self.contrat.code_tarif == "11":
            composantes.append(
                (f"DMA (Débit maximal absorbé)", fmt(f.releve_DMA), fmt(self.montant_DMA), ecart(f.releve_DMA, self.montant_DMA))
            )

        composantes.extend([
            (f"Energie", fmt(f.releve_energie), fmt(self.montant_energie), ecart(f.releve_energie, self.montant_energie)),
            ("", "", "", ""),
            (f"Total Energie HT", fmt(f.releve_total_ht), fmt(self.montant_total), ecart(f.releve_total_ht, self.montant_total)),
            (f"TVA 19%", fmt(f.releve_tva), fmt(self.montant_tva), ecart(f.releve_tva, self.montant_tva)),
            ("", "", "", ""),
            (f"Redevance entretien poste", "", fmt(self.montant_entretien), ""),
            (f"TVA prestation 19%", "", fmt(self.montant_tva_prestation), ""),
            (f"Taxes produits énergétiques", "", fmt(self.montant_taxe_produits), ""),
            (f"Taxe d'Habitation", "", fmt(self.montant_taxe_habitation), ""),
            ("", "", "", ""),
            (f"TOTAL FACTURE", fmt(f.releve_total_facture), fmt(self.montant_total_facture), ecart(f.releve_total_facture, self.montant_total_facture)),
        ])

        self.df = pd.DataFrame(composantes, columns=["Composante", "Relevé (facture)", "Calculé (Python)", "Écart"])
        pd.set_option('display.max_colwidth', 40)
        pd.set_option('display.width', 120)

        # --- DataFrames auditables (Option B) ---
        self._build_df_sections(periode)

    def _build_df_sections(self, periode="mois"):
        """Construire les DataFrames auditables avec formules pour Sonalgaz Gaz."""
        coef = self.coefficients

        # df_contrat
        rows = []
        add_row(rows, "Code tarif", entrees=self.contrat.code_tarif)
        add_row(rows, "Pression", entrees=coef.get("pression", ""))
        add_row(rows, "DMD souscrit (thermie/h)", entrees=format_number(self.contrat.DMD_thermie_h, 2, "th/h"))
        if self.facture.DMA_thermie_h:
            add_row(rows, "DMA absorbé (thermie/h)", entrees=format_number(self.facture.DMA_thermie_h, 2, "th/h"))
        add_row(rows, "Période", entrees="{} au {}".format(self.facture.start, self.facture.end))
        add_row(rows, "Consommation (thermies)", entrees=format_number(self.facture.thermies, 0, "thermies"))
        energie_MWh = self.facture.thermies * self.facture.kWh_par_thermie / 1000
        add_row(rows, "Consommation (MWh)", entrees=format_number(energie_MWh, 2, "MWh"),
                formule="thermies x {:.6g}".format(self.facture.kWh_par_thermie / 1000))
        self.df_contrat = build_section_df(rows)

        # df_fourniture : au-delà de la période habituelle, prix mensuels et nombre de mois en clair
        rows = []
        plusieurs = periode not in ("mois", "trimestre")
        fois = " x {}".format(periode) if plusieurs else ""
        if plusieurs:
            periode = "mois"
        add_row(rows, "Redevance fixe",
                formule="fixe_DA_{}".format(periode) + fois,
                coefficient=format_number(coef.get("fixe_DA_mois", 0), 2, "DA/{}".format(periode)),
                resultat=self.montant_fixe)
        add_row(rows, "DMD (débit souscrit)",
                formule="DMD x souscription" + fois,
                entrees=format_number(self.contrat.DMD_thermie_h, 2, "th/h"),
                coefficient=format_number(coef.get("souscription_DA_thermie_h_mois", 0), 4, "DA/th/h/{}".format(periode)),
                resultat=self.montant_DMD)
        if hasattr(self, "montant_DMA") and self.montant_DMA:
            add_row(rows, "DMA (débit max absorbé)",
                    formule="DMA x absorbée" + fois,
                    entrees=format_number(self.facture.DMA_thermie_h, 2, "th/h"),
                    coefficient=format_number(coef.get("absorbee_DA_thermie_h_mois", 0), 4, "DA/th/h/{}".format(periode)),
                    resultat=self.montant_DMA)
        add_row(rows, "Énergie",
                formule="thermies x prix" if not hasattr(self, "_tranches_detail") else "Somme tranches",
                entrees=format_number(self.facture.thermies, 0, "thermies"),
                coefficient=format_number(coef.get("cDA_thermie", 0) / 100, 6, "DA/thermie") if coef.get("cDA_thermie") else "",
                resultat=self.montant_energie)
        add_row(rows, "= Total fourniture HT",
                formule="Fixe + DMD + DMA + Énergie",
                resultat=self.montant_total)
        self.df_fourniture_detail = build_section_df(rows)

        # df_charges (charges annexes)
        rows = []
        add_row(rows, "Redevance entretien poste", resultat=self.montant_entretien)
        add_row(rows, "TVA prestation 19%",
                formule="Entretien x 19%",
                resultat=self.montant_tva_prestation)
        add_row(rows, "Taxes produits énergétiques",
                formule="thermies x taux",
                entrees=format_number(self.facture.thermies, 0, "thermies"),
                coefficient=format_number(self.facture.taxe_produits_energetiques_DA_Th, 4, "DA/Th"),
                resultat=self.montant_taxe_produits)
        if self.montant_taxe_habitation:
            add_row(rows, "Taxe habitation", resultat=self.montant_taxe_habitation)
        self.df_charges = build_section_df(rows)

        # df_taxes
        rows = []
        add_row(rows, "TVA 19%",
                formule="Total_HT x 19%",
                entrees=format_number(self.montant_total, 2, "DA"),
                coefficient="19%",
                resultat=self.montant_tva)
        self.df_taxes = build_section_df(rows)

        # df_totaux
        rows = []
        add_row(rows, "Fourniture HT", resultat=self.montant_total)
        add_row(rows, "TVA énergie", resultat=self.montant_tva)
        add_row(rows, "Charges annexes",
                resultat=round(self.montant_entretien + self.montant_tva_prestation
                               + self.montant_taxe_produits + self.montant_taxe_habitation, 2))
        add_row(rows, "= TOTAL FACTURE",
                formule="Fourniture + TVA + Charges",
                resultat=self.montant_total_facture)
        if self.facture.thermies > 0:
            add_row(rows, "Coût DA/thermie (HTVA)",
                    formule="Total_HT / thermies",
                    resultat=round(self.montant_total / self.facture.thermies, 6))
        self.df_totaux = build_section_df(rows)

    def get_dataframes(self):
        """Retourne un dictionnaire de tous les DataFrames sections."""
        return {
            "df_contrat": getattr(self, "df_contrat", None),
            "df_fourniture_detail": getattr(self, "df_fourniture_detail", None),
            "df_charges": getattr(self, "df_charges", None),
            "df_taxes": getattr(self, "df_taxes", None),
            "df_totaux": getattr(self, "df_totaux", None),
        }

    def __repr__(self):
        if hasattr(self, "df_totaux") and self.df_totaux is not None:
            return self.df_totaux.to_string()
        return f"Sonalgaz_Gaz(code_tarif={getattr(self, 'code_tarif', '?')})"

    def plot(self, title="Facture de Gaz SONALGAZ (DA)", figsize=(8, 6)):
        """Affiche un graphique en donut des composantes principales de la facture."""
        import matplotlib.pyplot as plt          # tracé seulement : cœur sans IHM (invariant n° 5)
        from matplotlib.patches import Rectangle
        labels = ['Fixe + DMD', 'DMA', 'Énergie', 'TVA Énergie',
                  'Entretien + TVA', 'Taxes prod. énerg.']
        values = [
            self.montant_fixe + self.montant_DMD,
            self.montant_DMA,
            self.montant_energie,
            self.montant_tva,
            self.montant_entretien + self.montant_tva_prestation,
            self.montant_taxe_produits + self.montant_taxe_habitation
        ]
        colors = ['#4CAF50', '#2196F3', '#F44336', '#FFC107', '#9C27B0', '#FF9800']

        # Filtrer les valeurs nulles
        filtered = [(l, v, c) for l, v, c in zip(labels, values, colors) if v > 0]
        if filtered:
            labels, values, colors = zip(*filtered)
            labels, values, colors = list(labels), list(values), list(colors)

        total = self.montant_total_facture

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
        ax.text(0, 0, f"{total:,.2f} DA", ha='center', va='center', fontsize=14, fontweight='bold')

        y_start = -0.05
        y_step = 0.07
        x_rect = -0.12
        x_text = -0.05

        for i, (label, val, color) in enumerate(zip(labels, values, colors)):
            y = y_start - i * y_step
            rect = Rectangle((x_rect, y - 0.02), 0.04, 0.04, facecolor=color, transform=ax.transAxes, clip_on=False)
            ax.add_patch(rect)
            ax.text(x_text, y, f"{label} : {val:,.2f} DA",
                    transform=ax.transAxes,
                    ha='left', va='center',
                    fontsize=11, weight='bold')

        plt.tight_layout()
        plt.show()

    def plot_detail(self, title="Détail des Composantes de la Facture Gaz", figsize=(14, 6)):
        """Affiche un graphique en cascade des composantes détaillées."""
        import matplotlib.pyplot as plt          # tracé seulement : cœur sans IHM (invariant n° 5)
        fig, ax = plt.subplots(figsize=figsize)

        labels = ['Redevance\nFixe', 'DMD', 'DMA', 'Energie', 'TVA\nÉnergie',
                  'Entretien\nposte', 'TVA\nPrestation', 'Taxes\nprod. énerg.', 'Taxe\nHabitation']
        values = [
            self.montant_fixe,
            self.montant_DMD,
            self.montant_DMA,
            self.montant_energie,
            self.montant_tva,
            self.montant_entretien,
            self.montant_tva_prestation,
            self.montant_taxe_produits,
            self.montant_taxe_habitation
        ]

        # Filtrer les valeurs nulles
        filtered = [(l, v) for l, v in zip(labels, values) if v > 0]
        if filtered:
            labels, values = zip(*filtered)
            labels, values = list(labels), list(values)

        cum_values = [0]
        for v in values:
            cum_values.append(cum_values[-1] + v)

        colors_map = ['#4CAF50', '#4CAF50', '#2196F3', '#F44336', '#FFC107',
                       '#9C27B0', '#9C27B0', '#FF9800', '#FF9800']
        colors = colors_map[:len(values)]

        for i, (label, val) in enumerate(zip(labels, values)):
            ax.bar(i, val, bottom=cum_values[i], color=colors[i], edgecolor='black')
            y_text = cum_values[i] + val / 2
            ax.text(i, y_text, f"{val:,.0f} DA", ha='center', va='center', fontsize=9)

        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha='right')
        ax.axhline(0, color='black', linewidth=0.8)
        ax.grid(axis='y', linestyle='--', alpha=0.5)

        plt.title(title + f"\nTotal Facture : {self.montant_total_facture:,.2f} DA", fontsize=12, pad=20)
        plt.tight_layout()
        plt.show()