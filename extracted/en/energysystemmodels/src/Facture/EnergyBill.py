# -*- coding: utf-8 -*-
"""Facture d'énergie à grandeurs uniformes (backend du nœud « Facture », op 982).

Une seule façade pour plusieurs calculateurs de facture, qui publie les MÊMES
noms de grandeurs quel que soit le tarif, afin qu'un afficheur multi-signaux
ou une étude économique lisent une facture sans connaître le module qui l'a
calculée :

==============================  ===============================================
grandeur                        sens
==============================  ===============================================
``fixed_charge``                redevance / abonnement fixe
``capacity_charge``             puissance (PMD) ou débit (DMD) mis à disposition
``peak_demand_charge``          puissance (PMA) ou débit (DMA) maximal absorbé
``energy_charge``               énergie active (électricité) ou gaz consommé
``reactive_charge``             énergie réactive (négative = bonification)
``taxes_excl_vat``              taxes comprises dans l'assiette de TVA
                                (France : CTA + accise ; 0 pour SONALGAZ)
``network_charge``              acheminement (TURPE ; ATRD + ATRT), pour
                                information : déjà réparti dans les postes
                                ci-dessus ; ``None`` pour SONALGAZ
``total_excl_vat``              total hors TVA
``vat``                         TVA
``other_charges``               taxes et redevances hors assiette de TVA
                                (TVA comprise ; 0 pour TURPE et ATR)
``total_bill``                  total à payer
``energy_kWh``                  énergie facturée en kWh (électricité ; gaz
                                ATR en kWh PCS)
``energy_thermie``              gaz facturé (thermies, unité du barème SONALGAZ)
``average_price_excl_vat``      total hors TVA / quantité facturée
``billing_days``                jours de la période facturée
``marginal_price_excl_vat_EUR_MWh``  coût HTVA du MWh **supplémentaire**
                                (gaz ATR seulement, €/MWh PCS) = molécule
                                + terme proportionnel ATRD + accise ; somme de
                                ``marginal_supply_EUR_MWh``,
                                ``marginal_network_EUR_MWh`` et
                                ``marginal_excise_EUR_MWh`` ; ``None`` pour les
                                autres familles (le coût marginal de
                                l'électricité dépend de la plage horaire)
==============================  ===============================================

Identités vérifiées par les tests, quelle que soit la famille :
``fixed + capacity + peak_demand + energy + reactive + taxes_excl_vat
= total_excl_vat`` et ``total_excl_vat + vat + other_charges = total_bill``.

Le calcul lui-même est **délégué** (invariant n°6) aux modules historiques,
qui portent leurs barèmes et leurs confrontations à des factures émises :

* ``"SONALGAZ_elec"`` → :class:`Facture.SONALGAZ_Elec.Sonalgaz_Elec`
  (reproduit au centime le cas du tarif 41, ``test/Facture/Algerie/test_dz41.py``) ;
* ``"SONALGAZ_gaz"`` → :class:`Facture.SONALGAZ_gaz.Sonalgaz_Gaz`
  (reproduit une facture réelle à 0,0045 DA près,
  ``test/Facture/Algerie/test_dz21_gaz.py``) ;
* ``"TURPE"`` → :class:`Facture.TURPE.TurpeCalculator` (reproduit au centime
  une facture réelle HTA LU_pf d'avril 2023,
  ``test/Facture/France``) ;
* ``"ATR_gaz"`` → :class:`Facture.ATR_Transport_Distribution.ATR_calculation`
  (facture réelle T4 d'octobre 2025, ``test/Facture/France/Gaz``).

Aucun barème, taux de TVA ou coefficient n'est écrit ici : ils restent dans les
fichiers ``coefficients_*.json`` des modules délégués.

Répartition des postes français
-------------------------------
* **TURPE** : ``fixed_charge`` = gestion (CG) + comptage (CC) + alimentations
  complémentaires (CACS) + regroupement / injection (CR, CI) + abonnement du
  fournisseur ; ``capacity_charge`` = part fixe du soutirage (puissances
  souscrites) ; ``peak_demand_charge`` = dépassements (CMDPS) ;
  ``energy_charge`` = fourniture (énergie, ENR, ARENH, capacité) + part
  variable du soutirage ; ``reactive_charge`` = CER ; ``taxes_excl_vat`` =
  CTA + accise.
* **ATRD/ATRT** : ``fixed_charge`` = abonnement ATRD + terme de distance +
  terme de débit normalisé + abonnement du fournisseur ; ``capacity_charge`` = souscription de capacité
  journalière (CJA) + transport ATRT (proportionnel à la CJN, compensation
  stockage comprise) ; ``energy_charge`` = molécule + ATRD variable ;
  ``taxes_excl_vat`` = CTA + accise gaz.

Périmètre déclaré
-----------------
* **TVA de l'électricité (TURPE)** : le module délégué ne la calcule pas (sa
  ligne « TVA 20 % » de ``df_totaux`` n'est ni sourcée ni datée, et ignore le
  taux réduit de l'abonnement d'avant le 01/08/2025). Elle n'est donc publiée
  que si l'utilisateur saisit ``vat_rate`` ; sinon ``vat`` et ``total_bill``
  restent à ``None``. La TVA du gaz (ATR) est celle du module délégué
  (``coefficients_gaz_TVA.json``, deux taux, proratisés au changement).
* **Dépassements (CMDPS)** : saisis pour le mois facturé, Σ ΔP² par classe
  (kW²) en HTA, heures de dépassement en BT > 36 kVA. Un champ que le
  calculateur ne lirait pas pour ce domaine, une valeur négative ou une
  période de plus de 31 jours avec dépassement sont refusés.
* **Accises** : ``None`` = taux du fichier de grilles du module délégué ; pour
  l'électricité ce taux est déclaré non vérifié (``AcciseNonVerifieeWarning``),
  avertissement recopié dans ``diagnostics`` au lieu d'être perdu.
* **Énergie réactive (TURPE)** : ``kvarh_pointe_HPH``, réactif soutiré en
  pointe et heures pleines de saison haute, franchise non déduite. En HTA,
  du 01/08/2025 au 31/07/2026 : gratuit jusqu'à tg φ = 0,4 puis 2,44 c€/kvarh
  (CRE, délibération n° 2025-78, § 5.2.1.15 p. 165) ; autres dates refusées,
  faute de prix sourcé ; BT depuis le TURPE 7 : pas de composante (p. 127).
  Non saisie (``None``) en HTA : 0, avec mention dans ``diagnostics``.
* **Saisies d'une autre famille** : une énergie (kWh, kvarh, thermies) ou un
  dépassement que la famille choisie ne lit pas est refusé, la facture serait
  fausse ; une puissance, un prix ou un taux non lu est signalé dans
  ``diagnostics``. ``PMA_kW`` au-dessus de toutes les puissances souscrites
  sans dépassement saisi est refusée en TURPE (CMDPS certaine, non calculée).
* **Puissances souscrites décroissantes (TURPE)** : refusées (P(i+1) ≥ P(i),
  même délibération, p. 150 en HTA et p. 154 en BT > 36 kVA).
  ``Facture.TURPE`` utilisé directement avertit seulement.
* **Modulation hivernale (ATRT)** : faute de ``modulation_MWh_j``, le module
  délégué l'estime (``CJN − CAR/365``) ; la source retenue est recopiée dans
  ``diagnostics``.
* En basse tension (codes 5x) et en basse pression (23M/23NM), les modules
  délégués facturent au **trimestre** : les montants publiés sont alors
  trimestriels (``billing_period`` = ``"trimestre"``).
* La quantité « gaz » est publiée dans l'unité du barème (thermie) ; aucune
  conversion en kWh n'est faite ici, faute de constante de conversion citée au
  registre.
"""

import contextlib
import io
import warnings


class UnsupportedTariffError(NotImplementedError):
    """Famille de tarif demandée mais non branchée sur un calculateur."""


#: Familles de tarifs branchées -> (énergie, devise).
FAMILIES = {
    "SONALGAZ_elec": ("électricité", "DA"),
    "SONALGAZ_gaz": ("gaz", "DA"),
    "TURPE": ("électricité", "EUR"),
    "ATR_gaz": ("gaz", "EUR"),
}

#: Familles connues mais non encore branchées.
PENDING_FAMILIES = ()

#: Familles qui n'ont pas de « code tarif » unique (contrat décrit autrement).
_NO_TARIFF_CODE = ("TURPE", "ATR_gaz")

_ELEC, _GAZ, _TURPE, _ATR = "SONALGAZ_elec", "SONALGAZ_gaz", "TURPE", "ATR_gaz"

#: Énergies et dépassements : attribut -> familles qui le lisent. Non nul ailleurs :
#: la facture omettrait une quantité, elle est refusée.
_QUANTITES = {
    "kWh_pointe": (_ELEC, _TURPE), "kWh_pleine": (_ELEC,), "kWh_jour": (_ELEC,),
    "kWh_hors_pointe": (_ELEC,), "kWh_nuit": (_ELEC,), "kWh_poste_unique": (_ELEC,),
    "kvarh_reactif": (_ELEC,), "thermies": (_GAZ,), "gas_kWh": (_ATR,),
    "kWh_HPH": (_TURPE,), "kWh_HCH": (_TURPE,), "kWh_HPB": (_TURPE,), "kWh_HCB": (_TURPE,),
    "kvarh_pointe_HPH": (_TURPE,), "PS_overrun_hours": (_TURPE,),
    "PS_overrun_sq_pointe_kW2": (_TURPE,), "PS_overrun_sq_HPH_kW2": (_TURPE,),
    "PS_overrun_sq_HCH_kW2": (_TURPE,), "PS_overrun_sq_HPB_kW2": (_TURPE,),
    "PS_overrun_sq_HCB_kW2": (_TURPE,),
}

#: Puissances, prix et taux : non lus par une autre famille, ils sont seulement signalés.
_REGLAGES = {
    "tariff_code": (_ELEC, _GAZ), "PMD_kW": (_ELEC,), "PMA_kW": (_ELEC,),
    "energy_products_tax_cDA_kWh": (_ELEC,), "housing_tax_DA": (_ELEC,),
    "state_support_DA": (_ELEC,), "DMD_thermie_h": (_GAZ,), "DMA_thermie_h": (_GAZ,),
    "maintenance_fee_DA": (_GAZ,), "energy_products_tax_DA_thermie": (_GAZ,),
    "gas_housing_tax_DA": (_GAZ,), "PS_pointe_kW": (_TURPE,), "PS_HPH_kW": (_TURPE,),
    "PS_HCH_kW": (_TURPE,), "PS_HPB_kW": (_TURPE,), "PS_HCB_kW": (_TURPE,),
    "supply_price_pointe_EUR_kWh": (_TURPE,), "supply_price_HPH_EUR_kWh": (_TURPE,),
    "supply_price_HCH_EUR_kWh": (_TURPE,), "supply_price_HPB_EUR_kWh": (_TURPE,),
    "supply_price_HCB_EUR_kWh": (_TURPE,), "electricity_excise_EUR_kWh": (_TURPE,),
    "electricity_excise_reduced_profile": (_TURPE,), "vat_rate": (_TURPE,),
    "PS_increase_kW": (_TURPE,), "supplier_subscription_EUR_year": (_TURPE, _ATR),
    "gas_price_EUR_kWh": (_ATR,), "CAR_MWh": (_ATR,), "CJA_MWh_j": (_ATR,),
    "CJN_MWh_j": (_ATR,), "modulation_MWh_j": (_ATR,), "gas_excise_EUR_kWh": (_ATR,),
    "gas_distribution_cta_rate": (_ATR,), "commune_density_hab_km2": (_ATR,),
    "gas_standard_flow_Nm3_h": (_ATR,),
}
_VIDES = (None, 0, "")


class Object:
    """Facture d'énergie : entrées du tarif choisi, sorties uniformes.

    Toutes les entrées sont des attributs ; ``calculate()`` les lit, appelle le
    calculateur délégué et publie les grandeurs listées dans l'en-tête du
    module. Un échec (tarif inconnu, poste absent du barème, date hors barème)
    lève une exception et laisse les sorties à ``None``.
    """

    INTERFACE = {'titre': "Facture d'énergie (électricité, gaz)", 'entrees': [], 'sorties': [], 'parametres': [{'k': 'tariff_code', 'l': 'Code tarifaire', 'u': '', 'defaut': None}, {'k': 'start', 'l': 'Début de période (AAAA-MM-JJ)', 'u': '', 'defaut': None}, {'k': 'end', 'l': 'Fin de période (AAAA-MM-JJ)', 'u': '', 'defaut': None}, {'k': 'voltage_domain', 'l': 'Domaine de tension', 'u': '', 'defaut': None}, {'k': 'PMD_kW', 'l': 'Puissance mise à disposition', 'u': 'kW', 'defaut': 0.0}, {'k': 'PMA_kW', 'l': 'Puissance maximale atteinte', 'u': 'kW', 'defaut': 0.0}, {'k': 'kWh_pointe', 'l': 'Énergie en pointe', 'u': 'kWh', 'defaut': 0.0}, {'k': 'kWh_HPH', 'l': 'Énergie heures pleines hiver', 'u': 'kWh', 'defaut': 0.0}, {'k': 'kWh_HCH', 'l': 'Énergie heures creuses hiver', 'u': 'kWh', 'defaut': 0.0}, {'k': 'kWh_HPB', 'l': 'Énergie heures pleines été', 'u': 'kWh', 'defaut': 0.0}, {'k': 'kWh_HCB', 'l': 'Énergie heures creuses été', 'u': 'kWh', 'defaut': 0.0}, {'k': 'kvarh_pointe_HPH', 'l': 'Énergie réactive pointe + HPH (HTA)', 'u': 'kvarh', 'defaut': None}, {'k': 'gas_kWh', 'l': 'Consommation de gaz', 'u': 'kWh', 'defaut': 0.0}, {'k': 'vat_rate', 'l': 'Taux de TVA', 'u': '-', 'defaut': None}], 'choix': [{'k': 'family', 'l': 'Famille tarifaire', 'options': ['SONALGAZ_elec', 'SONALGAZ_gaz', 'TURPE', 'ATR_gaz'], 'defaut': 'SONALGAZ_elec'}], 'resultats': [{'k': 'total_excl_vat', 'l': 'Total hors TVA', 'u': 'DA ou EUR'}, {'k': 'vat', 'l': 'TVA', 'u': 'DA ou EUR'}, {'k': 'total_bill', 'l': 'Total TTC', 'u': 'DA ou EUR'}, {'k': 'energy_kWh', 'l': 'Énergie facturée', 'u': 'kWh'}, {'k': 'average_price_excl_vat', 'l': 'Prix moyen hors TVA', 'u': 'par MWh'}, {'k': 'network_charge', 'l': 'Part acheminement', 'u': 'DA ou EUR'}, {'k': 'energy_charge', 'l': 'Part énergie', 'u': 'DA ou EUR'}]}

    def __init__(self):
        # --- Commun ---
        self.family = "SONALGAZ_elec"
        self.tariff_code = None
        self.start = None              # 'AAAA-MM-JJ' ou datetime.date
        self.end = None
        # --- Électricité SONALGAZ ---
        self.PMD_kW = 0.0
        self.PMA_kW = 0.0
        self.kWh_pointe = 0.0
        self.kWh_pleine = 0.0
        self.kWh_jour = 0.0
        self.kWh_hors_pointe = 0.0
        self.kWh_nuit = 0.0
        self.kWh_poste_unique = 0.0
        self.kvarh_reactif = 0.0
        #: None = taux par défaut du module délégué (3 cDA/kWh en HTA).
        self.energy_products_tax_cDA_kWh = None
        #: None = valeur par défaut du module délégué.
        self.housing_tax_DA = None
        self.state_support_DA = 0.0
        # --- Gaz SONALGAZ ---
        self.DMD_thermie_h = 0.0
        self.DMA_thermie_h = 0.0
        self.thermies = 0.0
        self.maintenance_fee_DA = 0.0
        #: None = taux par défaut du module délégué.
        self.energy_products_tax_DA_thermie = None
        self.gas_housing_tax_DA = 0.0
        # --- Électricité France (TURPE) ---
        #: "HTA", "BT > 36 kVA" ou "BT < 36 kVA" (clés des grilles).
        self.voltage_domain = None
        #: version d'utilisation de la grille : "LU_pf", "CU", "CU4"…
        self.usage_version = None
        self.contract_framework = "contrat unique"
        self.PS_pointe_kW = None
        self.PS_HPH_kW = None
        self.PS_HCH_kW = None
        self.PS_HPB_kW = None
        self.PS_HCB_kW = None
        # kWh_pointe (commun avec SONALGAZ) + plages saisonnalisées
        self.kWh_HPH = 0.0
        self.kWh_HCH = 0.0
        self.kWh_HPB = 0.0
        self.kWh_HCB = 0.0
        #: Réactif soutiré en pointe + heures pleines de saison haute (kvarh),
        #: franchise non déduite ; None = non saisi (CER comptée à 0, signalé).
        self.kvarh_pointe_HPH = None
        #: Dépassements de puissance souscrite du MOIS facturé (CMDPS).
        #: HTA (comptage à courbe de mesure) : Σ ΔP² par classe temporelle,
        #: en kW² (somme sur les pas de 10 min des dépassements au carré) ;
        #: le délégué applique Σ k × b_i × √(Σ ΔP²_i) avec k et b_i de la grille.
        self.PS_overrun_sq_pointe_kW2 = 0.0
        self.PS_overrun_sq_HPH_kW2 = 0.0
        self.PS_overrun_sq_HCH_kW2 = 0.0
        self.PS_overrun_sq_HPB_kW2 = 0.0
        self.PS_overrun_sq_HCB_kW2 = 0.0
        #: BT > 36 kVA : heures de dépassement du mois (k €/h de la grille).
        self.PS_overrun_hours = 0.0
        #: Prix de fourniture par plage (EUR/kWh), donnée du contrat.
        self.supply_price_pointe_EUR_kWh = 0.0
        self.supply_price_HPH_EUR_kWh = 0.0
        self.supply_price_HCH_EUR_kWh = 0.0
        self.supply_price_HPB_EUR_kWh = 0.0
        self.supply_price_HCB_EUR_kWh = 0.0
        #: None = taux de la grille (déclaré non vérifié par le module délégué).
        self.electricity_excise_EUR_kWh = None
        # profil de tarif réduit d'accise du site (TURPE.input_Contrat(tarif_reduit_accise=...)) :
        # None = tarif normal ; « électro-intensif », « concurrence internationale »,
        # « électro-sensible », « grand consommateur »
        self.electricity_excise_reduced_profile = None
        #: Taux de TVA (électricité TURPE) ; None = TVA non calculée.
        self.vat_rate = None
        #: "jour", "mois" ou None (règle historique du module délégué).
        self.fixed_billing = None
        #: Abonnement du fournisseur (EUR/an), TURPE et ATR.
        self.supplier_subscription_EUR_year = 0.0
        #: Changement de puissance souscrite simulé avec la facture (kW, ajouté à
        #: toutes les plages ; négatif = baisse ; 0 = contrat actuel).
        self.PS_increase_kW = 0.0
        # --- Gaz France (ATRD/ATRT) ---
        #: "T1", "T2", "T3", "T4" ou "TP".
        self.gas_access_tariff = None
        self.gas_kWh = 0.0
        self.gas_price_EUR_kWh = 0.0
        self.CAR_MWh = 0.0
        self.CJA_MWh_j = 0.0
        self.CJN_MWh_j = None
        self.modulation_MWh_j = None
        #: None = défaut du module délégué (profil, station, réseau, niveau).
        self.gas_profile = None
        self.weather_station = None
        self.transport_network = None
        self.regional_tariff_level = None
        self.distance_km = None
        #: Option TP : densité de la commune (hab/km2), coefficient 1 / 1,75 / 3 du
        #: terme de distance ; None = 1, avec avertissement dans ``diagnostics``.
        self.commune_density_hab_km2 = None
        #: Options T1 à T3 dès le 01/07/2026 : débit normalisé (Nm3/h) ; None = non compté.
        self.gas_standard_flow_Nm3_h = None
        #: Facture à cheval sur deux grilles : 'prorata_jours' ou 'premier_jour' (ancien calcul).
        self.gas_grid_split = "prorata_jours"
        #: Capacité T4 au-delà de 500 MWh/j : 'tranches' ou 'tarif_unique' (ancien calcul).
        self.gas_T4_capacity = "tranches"
        #: None = taux des fichiers du module délégué.
        self.gas_excise_EUR_kWh = None
        self.gas_distribution_cta_rate = None
        # --- Sorties ---
        self._reset_outputs()
        self.calculator = None

    def _reset_outputs(self):
        self.currency = None
        self.energy_carrier = None
        self.billing_period = None
        self.fixed_charge = None
        self.capacity_charge = None
        self.peak_demand_charge = None
        self.energy_charge = None
        self.reactive_charge = None
        self.taxes_excl_vat = None
        self.network_charge = None
        self.total_excl_vat = None
        self.vat = None
        self.other_charges = None
        self.total_bill = None
        self.energy_kWh = None
        self.energy_thermie = None
        self.average_price_excl_vat = None
        self.billing_days = None
        self.marginal_supply_EUR_MWh = None
        self.marginal_network_EUR_MWh = None
        self.marginal_excise_EUR_MWh = None
        self.marginal_price_excl_vat_EUR_MWh = None
        #: Écarts dus au changement de PS simulé (TURPE seulement).
        self.PS_change_fixed_annual_delta_EUR_year = None
        self.PS_change_network_delta_EUR = None
        self.PS_change_network_cta_annual_delta_EUR_year = None
        self.diagnostics = ""

    # ------------------------------------------------------------------
    def calculate(self):
        self._reset_outputs()
        self.calculator = None
        if self.family in PENDING_FAMILIES:
            raise UnsupportedTariffError(
                "Facture : la famille %r n'est pas encore branchée sur le nœud "
                "(utiliser directement Facture.TURPE ou "
                "Facture.ATR_Transport_Distribution)." % self.family)
        if self.family not in FAMILIES:
            raise UnsupportedTariffError(
                "Facture : famille de tarif inconnue %r (disponibles : %s)"
                % (self.family, ", ".join(sorted(FAMILIES))))
        if self.start is None or self.end is None:
            raise ValueError("Facture : période de facturation (début, fin) à renseigner")
        if self.family not in _NO_TARIFF_CODE and not self.tariff_code:
            raise ValueError("Facture : code tarif à renseigner")
        ignorees = self._check_unread_inputs()
        try:
            {"SONALGAZ_elec": self._sonalgaz_elec,
             "SONALGAZ_gaz": self._sonalgaz_gaz,
             "TURPE": self._turpe,
             "ATR_gaz": self._atr_gaz}[self.family]()
        except Exception:
            self._reset_outputs()
            self.calculator = None
            raise
        self.energy_carrier, self.currency = FAMILIES[self.family]
        if ignorees:
            self.diagnostics = "\n".join(
                [m for m in (self.diagnostics,) if m]
                + ["non lu par la famille %s : %s" % (self.family, ", ".join(ignorees))])
        return self

    def _check_unread_inputs(self):
        """Refuse les énergies que la famille ne lit pas ; rend les autres saisies non lues."""
        def non_lues(table):
            return [a for a, lues in table.items()
                    if self.family not in lues and getattr(self, a) not in _VIDES]
        perdues = non_lues(_QUANTITES)
        if perdues:
            aide = ""
            if self.family == "TURPE" and "kvarh_reactif" in perdues:
                aide = (" ; en TURPE le réactif se saisit dans kvarh_pointe_HPH (pointe et "
                        "heures pleines de saison haute seulement)")
            elif "kvarh_pointe_HPH" in perdues:
                aide = " ; hors TURPE le réactif se saisit dans kvarh_reactif"
            raise ValueError(
                "Facture : %s non lu par la famille %s, la facture l'omettrait%s"
                % (", ".join("%s = %s" % (a, getattr(self, a)) for a in perdues),
                   self.family, aide))
        if self.family == "TURPE" and self.PMA_kW:
            ps = [v for v in (self.PS_pointe_kW, self.PS_HPH_kW, self.PS_HCH_kW,
                              self.PS_HPB_kW, self.PS_HCB_kW) if v]
            depasse = [a for a in _QUANTITES if a.startswith("PS_overrun") and getattr(self, a)]
            if ps and self.PMA_kW > max(ps) and not depasse:
                raise ValueError(
                    "Facture TURPE : PMA_kW = %g dépasse toutes les puissances souscrites "
                    "(%g kW au plus), mais aucun dépassement n'est saisi ; la CMDPS se calcule "
                    "sur PS_overrun_sq_*_kW2 (HTA) ou PS_overrun_hours (BT > 36 kVA)"
                    % (self.PMA_kW, max(ps)))
        return non_lues(_REGLAGES)

    # ------------------------------------------------------------------
    def _turpe(self):
        from Facture.TURPE import (PuissancesDecroissantesWarning, TurpeCalculator,
                                   input_Contrat, input_Facture, input_Tarif)
        if not self.voltage_domain or not self.usage_version:
            raise ValueError("Facture TURPE : domaine de tension et version "
                             "d'utilisation à renseigner")
        if self.vat_rate is not None and not (0.0 <= self.vat_rate < 1.0):
            raise ValueError("Facture TURPE : taux de TVA attendu entre 0 et 1 "
                             "(reçu %r)" % (self.vat_rate,))
        carres = [self.PS_overrun_sq_pointe_kW2, self.PS_overrun_sq_HPH_kW2,
                  self.PS_overrun_sq_HCH_kW2, self.PS_overrun_sq_HPB_kW2,
                  self.PS_overrun_sq_HCB_kW2]
        self._check_overruns(carres)
        contrat = input_Contrat(
            domaine_tension=self.voltage_domain, version_utilisation=self.usage_version,
            PS_pointe=self.PS_pointe_kW, PS_HPH=self.PS_HPH_kW, PS_HCH=self.PS_HCH_kW,
            PS_HPB=self.PS_HPB_kW, PS_HCB=self.PS_HCB_kW,
            abonnement_annuel=self.supplier_subscription_EUR_year,
            cadre_contractuel=self.contract_framework,
            tarif_reduit_accise=self.electricity_excise_reduced_profile)
        facture = input_Facture(
            start=self.start, end=self.end, kWh_pointe=self.kWh_pointe,
            kWh_HPH=self.kWh_HPH, kWh_HCH=self.kWh_HCH, kWh_HPB=self.kWh_HPB,
            kWh_HCB=self.kWh_HCB, facturation_fixe=self.fixed_billing,
            depassement_PS_pointe=carres[0], depassement_PS_HPH=carres[1],
            depassement_PS_HCH=carres[2], depassement_PS_HPB=carres[3],
            depassement_PS_HCB=carres[4], heures_depassement=self.PS_overrun_hours,
            kvarh_pointe_HPH=self.kvarh_pointe_HPH or 0.0)
        tarif = input_Tarif(
            c_euro_kWh_pointe=self.supply_price_pointe_EUR_kWh,
            c_euro_kWh_HPH=self.supply_price_HPH_EUR_kWh,
            c_euro_kWh_HCH=self.supply_price_HCH_EUR_kWh,
            c_euro_kWh_HPB=self.supply_price_HPB_EUR_kWh,
            c_euro_kWh_HCB=self.supply_price_HCB_EUR_kWh,
            c_euro_kwh_CSPE_TICFE=self.electricity_excise_EUR_kWh)
        calc = TurpeCalculator(contrat, tarif, facture)
        with warnings.catch_warnings(record=True) as avertis, \
                contextlib.redirect_stdout(io.StringIO()) as sortie:
            warnings.simplefilter("always")
            calc.calculate_turpe(hausse_PS_kW=self.PS_increase_kW or 0.0)
        for w in avertis:
            if issubclass(w.category, PuissancesDecroissantesWarning):
                raise ValueError("Facture TURPE : %s" % w.message)
        reactif = (["énergie réactive non saisie (kvarh_pointe_HPH) : CER comptée à 0"]
                   if self.voltage_domain == "HTA" and self.kvarh_pointe_HPH is None else [])
        self.diagnostics = "\n".join([str(w.message) for w in avertis] + reactif
                                     + [sortie.getvalue().strip()]).strip()
        self.calculator = calc
        self.billing_period = "période saisie"
        prorata = calc.nb_jour / 365.0
        self.capacity_charge = float(calc.euro_CS_fixe)
        self.peak_demand_charge = float(calc.euro_mois_CMDPS)
        self.reactive_charge = float(calc.euro_an_CER * prorata + calc.euro_CER)
        self.fixed_charge = float(calc.euro_CG + calc.euro_CC + calc.euro_CACS
                                  + (calc.euro_an_CR + calc.euro_an_CI) * prorata
                                  + calc.euro_abonnement)
        self.energy_charge = float(calc.euro_fourniture - calc.euro_abonnement
                                   + calc.euro_CS_variable)
        self.taxes_excl_vat = float(calc.euro_CTA + calc.euro_CSPE_TICFE)
        self.network_charge = float(calc.euro_TURPE)
        self.total_excl_vat = float(calc.euro_total)
        self.other_charges = 0.0
        if self.vat_rate is not None:
            self.vat = round(self.total_excl_vat * self.vat_rate, 2)
            self.total_bill = self.total_excl_vat + self.vat
        self.energy_kWh = float(calc.kWh_Total)
        self.average_price_excl_vat = (self.total_excl_vat / (self.energy_kWh / 1000.0)
                                       if self.energy_kWh > 0 else None)
        self.billing_days = float(calc.nb_jour)
        sim = calc.df_simulation_PS
        self.PS_change_fixed_annual_delta_EUR_year = float(
            sim.iloc[-1]["CS fixe annuel (€/an)"] - sim.iloc[0]["CS fixe annuel (€/an)"])
        self.PS_change_network_delta_EUR = float(sim.iloc[-1]["Écart TURPE période (€)"])
        self.PS_change_network_cta_annual_delta_EUR_year = float(
            sim.iloc[-1]["Écart TURPE + CTA annuel (€/an)"])

    def _check_overruns(self, carres):
        """Refuse un dépassement que le délégué ignorerait en silence.

        Le calculateur TURPE lit Σ ΔP² en HTA et les heures en BT > 36 kVA,
        et rien en BT ≤ 36 kVA : une saisie dans un champ non lu ferait une
        facture sans dépassement sans le dire. La CMDPS est **mensuelle**
        (√ de la somme des carrés du mois, non additive d'un mois à l'autre) :
        une période de plus de 31 jours avec dépassement est refusée.
        """
        from dateutil.parser import parse
        valeurs = list(carres) + [self.PS_overrun_hours]
        if any(v is None or v < 0 for v in valeurs):
            raise ValueError("Facture TURPE : dépassement négatif ou vide (%r)" % (valeurs,))
        if not any(valeurs):
            return
        if self.voltage_domain == "HTA":
            if self.PS_overrun_hours:
                raise ValueError(
                    "Facture TURPE : en HTA, la CMDPS se calcule sur Σ ΔP² par classe "
                    "temporelle (kW²), pas sur des heures de dépassement")
        elif self.voltage_domain == "BT > 36 kVA":
            if any(carres):
                raise ValueError(
                    "Facture TURPE : en BT > 36 kVA, la CMDPS se calcule sur les heures "
                    "de dépassement, pas sur Σ ΔP² (champ ignoré par le calculateur)")
        else:
            raise ValueError(
                "Facture TURPE : aucune composante de dépassement en %r "
                "(puissance limitée par le disjoncteur)" % (self.voltage_domain,))
        debut, fin = self.start, self.end
        debut = parse(debut).date() if isinstance(debut, str) else debut
        fin = parse(fin).date() if isinstance(fin, str) else fin
        if (fin - debut).days + 1 > 31:
            raise ValueError(
                "Facture TURPE : la CMDPS est mensuelle ; saisir les dépassements "
                "mois par mois (période de %d jours)" % ((fin - debut).days + 1))

    def _atr_gaz(self):
        from Facture.ATR_Transport_Distribution import (ATR_calculation, input_Contrat,
                                                        input_Facture, input_Tarif)
        if not self.gas_access_tariff:
            raise ValueError("Facture gaz ATR : option tarifaire d'acheminement "
                             "(T1, T2, T3, T4, TP) à renseigner")
        options = {k: v for k, v in (
            ("profil", self.gas_profile), ("station_meteo", self.weather_station),
            ("reseau_transport", self.transport_network),
            ("niv_tarif_region", self.regional_tariff_level),
            ("distance", self.distance_km),
            ("densite_commune_hab_km2", self.commune_density_hab_km2),
            ("debit_normalise_Nm3_h", self.gas_standard_flow_Nm3_h)) if v is not None}
        contrat = input_Contrat(
            type_tarif_acheminement=self.gas_access_tariff, CAR_MWh=self.CAR_MWh,
            CJA_MWh_j=self.CJA_MWh_j, CJN_MWh_j=self.CJN_MWh_j,
            modulation_MWh_j=self.modulation_MWh_j, **options)
        tarif = input_Tarif(prix_kWh=self.gas_price_EUR_kWh,
                            abonnement_annuel_fournisseur=self.supplier_subscription_EUR_year,
                            distribution_cta_rate=self.gas_distribution_cta_rate,
                            ticgn_rate=self.gas_excise_EUR_kWh)
        calc = ATR_calculation(contrat, input_Facture(start=self.start, end=self.end,
                                                      kWh_total=self.gas_kWh), tarif,
                               grilles=self.gas_grid_split, capacite_T4=self.gas_T4_capacity)
        with warnings.catch_warnings(record=True) as avertis, \
                contextlib.redirect_stdout(io.StringIO()) as sortie:
            warnings.simplefilter("always")
            calc.calculate()
        self.diagnostics = "\n".join(
            ["modulation hivernale : %s (%s MWh/j)"
             % (calc.modulation_source, calc.modulation_hivernale)]
            + (["répartition au nombre de jours : " + " ; ".join(
                "%s au %s (%d j)" % s for s in calc.repartition)] if len(calc.repartition) > 1 else [])
            + [str(w.message) for w in avertis] + [sortie.getvalue().strip()]).strip()
        self.calculator = calc
        self.billing_period = "période saisie"
        self.fixed_charge = float(calc.euro_ATRD_fixe_hors_capacite + calc.euro_terme_distance
                                  + calc.euro_terme_debit + calc.euro_abonnement_fournisseur)
        self.capacity_charge = float(calc.euro_ATRD_souscript_capa_CJA
                                     + calc.euro_total_ATRT)
        self.peak_demand_charge = 0.0
        self.energy_charge = float(calc.euro_molecule_gaz + calc.euro_ATRD_variable)
        self.reactive_charge = 0.0
        self.taxes_excl_vat = float(calc.euro_CTA + calc.euro_TICGN)
        self.network_charge = float(calc.euro_acheminement_transport_distribution)
        self.total_excl_vat = float(calc.euro_total_HTVA)
        self.vat = float(calc.euro_TVA)
        self.total_bill = float(calc.euro_total_TTC)
        self.other_charges = self.total_bill - self.total_excl_vat - self.vat
        self.energy_kWh = float(self.gas_kWh)
        self.average_price_excl_vat = (self.total_excl_vat / (self.energy_kWh / 1000.0)
                                       if self.energy_kWh > 0 else None)
        self.billing_days = float(calc.nb_jour)
        # Coût marginal du kWh PCS : seuls la molécule, le terme proportionnel
        # ATRD et l'accise varient avec la quantité (CJA, CJN, ATRT, CTA et
        # abonnements n'en dépendent pas). Taux NON arrondis du délégué, au lieu
        # d'un rapport de montants arrondis au centime.
        self.marginal_supply_EUR_MWh = 1000.0 * float(self.gas_price_EUR_kWh)
        self.marginal_network_EUR_MWh = 1000.0 * float(calc.prix_proportionnel_euro_kWh)
        self.marginal_excise_EUR_MWh = 1000.0 * float(calc.ticgn_rate)
        self.marginal_price_excl_vat_EUR_MWh = (self.marginal_supply_EUR_MWh
                                                + self.marginal_network_EUR_MWh
                                                + self.marginal_excise_EUR_MWh)

    # ------------------------------------------------------------------
    def _sonalgaz_elec(self):
        from Facture.SONALGAZ_Elec import Sonalgaz_Elec, input_Contrat, input_Facture
        options = {}
        if self.energy_products_tax_cDA_kWh is not None:
            options["taxe_produits_energetiques_cDA_kWh"] = self.energy_products_tax_cDA_kWh
        if self.housing_tax_DA is not None:
            options["Taxe_Habitation"] = self.housing_tax_DA
        facture = input_Facture(
            start=self.start, end=self.end,
            kWh_pointe=self.kWh_pointe, kWh_pleine=self.kWh_pleine,
            kWh_jour=self.kWh_jour, kWh_nuit=self.kWh_nuit,
            kWh_hors_pointe=self.kWh_hors_pointe,
            kWh_poste_unique=self.kWh_poste_unique,
            kvarh_reactif=self.kvarh_reactif, PMA_kW=self.PMA_kW,
            Soutien_etat=self.state_support_DA, **options)
        calc = Sonalgaz_Elec(input_Contrat(code_tarif=str(self.tariff_code),
                                           PMD_kW=self.PMD_kW), facture)
        # Le module imprime un diagnostic de réactif en plein calcul : on le
        # conserve dans ``diagnostics`` au lieu de le laisser sur la console.
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            calc.calculate(include_simulation=False)
        self.diagnostics = "\n".join([m for m in (sortie.getvalue().strip(),) if m] + calc.avertissements)
        self.calculator = calc
        self.billing_period = calc.periode_facturee
        self.fixed_charge = float(calc.montant_fixe)
        self.capacity_charge = float(calc.montant_PMD)
        self.peak_demand_charge = float(calc.montant_PMA)
        self.energy_charge = float(calc.montant_energie)
        self.reactive_charge = float(calc.montant_reactif)
        self.taxes_excl_vat = 0.0
        self.total_excl_vat = float(calc.montant_total)
        self.vat = float(calc.montant_tva)
        self.total_bill = float(calc.montant_total_facture)
        self.other_charges = self.total_bill - self.total_excl_vat - self.vat
        self.energy_kWh = float(self.kWh_pointe + self.kWh_pleine + self.kWh_jour
                                + self.kWh_nuit + self.kWh_hors_pointe
                                + self.kWh_poste_unique)
        # Prix moyen HTVA par MWh, comme la ligne « Prix moyen énergie active »
        # du module délégué.
        self.average_price_excl_vat = (self.total_excl_vat / (self.energy_kWh / 1000.0)
                                       if self.energy_kWh > 0 else None)
        self.billing_days = float(calc.nb_jours)

    def _sonalgaz_gaz(self):
        from Facture.SONALGAZ_gaz import Sonalgaz_Gaz, input_Contrat, input_Facture
        options = {}
        if self.energy_products_tax_DA_thermie is not None:
            options["taxe_produits_energetiques_DA_Th"] = self.energy_products_tax_DA_thermie
        facture = input_Facture(
            start=self.start, end=self.end, thermies=self.thermies,
            DMA_thermie_h=self.DMA_thermie_h,
            redevance_entretien=self.maintenance_fee_DA,
            taxe_habitation=self.gas_housing_tax_DA, **options)
        calc = Sonalgaz_Gaz(input_Contrat(code_tarif=str(self.tariff_code),
                                          DMD_thermie_h=self.DMD_thermie_h), facture)
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            calc.calculate()
        self.diagnostics = "\n".join([m for m in (sortie.getvalue().strip(),) if m] + calc.avertissements)
        self.calculator = calc
        self.billing_period = calc.periode_facturee
        self.fixed_charge = float(calc.montant_fixe)
        self.capacity_charge = float(calc.montant_DMD)
        self.peak_demand_charge = float(calc.montant_DMA)
        self.energy_charge = float(calc.montant_energie)
        self.reactive_charge = 0.0
        self.taxes_excl_vat = 0.0
        self.total_excl_vat = float(calc.montant_total)
        self.vat = float(calc.montant_tva)
        self.total_bill = float(calc.montant_total_facture)
        self.other_charges = self.total_bill - self.total_excl_vat - self.vat
        self.energy_thermie = float(self.thermies)
        # Prix moyen HTVA par thermie (unité du barème).
        self.average_price_excl_vat = (self.total_excl_vat / self.energy_thermie
                                       if self.energy_thermie > 0 else None)
        self.billing_days = float(calc.nb_jours)
