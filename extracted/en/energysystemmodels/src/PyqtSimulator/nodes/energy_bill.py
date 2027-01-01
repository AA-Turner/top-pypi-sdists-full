# -*- coding: utf-8 -*-
"""Nœud « Facture d'énergie » (op 982, autonome, sans port fluide).

Frontend de ``Facture.EnergyBill.Object`` : une facture d'électricité ou de
gaz calculée par le barème du fournisseur, publiée sous des noms de grandeurs
**uniformes** (``total_excl_vat``, ``vat``, ``total_bill``, ``energy_charge``,
``average_price_excl_vat``…) pour un afficheur multi-signaux.

Familles branchées : SONALGAZ électricité (codes 31 à 54NM), SONALGAZ gaz
(codes 11 à 23NM), **TURPE** (électricité France : combinaisons tension /
version lues dans les grilles) et **ATRD/ATRT** (gaz France : options T1 à TP
lues dans les grilles ATRD).

Les quantités (kWh, kvarh, thermies, puissances, prix) sont des données de
facture fournies par l'utilisateur : leur défaut est 0. Les champs « vide = … »
laissent le module délégué appliquer sa valeur (grille, défaut déclaré) ; la
TVA de l'électricité française n'est calculée que si son taux est saisi. Le
calcul échoue explicitement si une consommation est saisie sur un poste que le
tarif n'a pas, si aucune grille ne couvre la période, ou si une saisie n'est
pas numérique, et le nœud ne publie alors aucun modèle.
"""

import json
import os

from PyqtSimulator.calc_conf import register_node, OP_NODE_ENERGY_BILL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt

from Facture.EnergyBill import Object as EnergyBill


def _codes(fichier):
    """Codes tarifs du barème, dans l'ordre du fichier (source unique)."""
    import Facture
    chemin = os.path.join(os.path.dirname(Facture.__file__), fichier)
    with open(chemin, "r", encoding="utf-8") as f:
        data = json.load(f)
    vus = []
    for coef in data["coefficients"]:
        if coef["code_tarif"] not in vus:
            vus.append(coef["code_tarif"])
    return vus


def _charger(fichier):
    import Facture
    chemin = os.path.join(os.path.dirname(Facture.__file__), fichier)
    with open(chemin, "r", encoding="utf-8") as f:
        return json.load(f)["coefficients"]


def _combinaisons_turpe():
    """« Tension — version » des grilles TURPE, dans l'ordre du fichier."""
    vus = []
    for g in _charger("coefficients_elec.json"):
        cle = "%s — %s" % (g["domaine_tension"], g["version_utilisation"])
        if cle not in vus:
            vus.append(cle)
    return vus


def _options_atrd():
    vus = []
    for g in _charger("coefficients_gaz_ATRD.json"):
        if g["type_tarif_acheminement"] not in vus:
            vus.append(g["type_tarif_acheminement"])
    return sorted(vus)


FAMILLE_ELEC = "SONALGAZ électricité"
FAMILLE_GAZ = "SONALGAZ gaz"
FAMILLE_TURPE = "TURPE (électricité, France)"
FAMILLE_ATR = "ATRD/ATRT (gaz, France)"
_FAMILLES = {FAMILLE_ELEC: "SONALGAZ_elec", FAMILLE_GAZ: "SONALGAZ_gaz",
             FAMILLE_TURPE: "TURPE", FAMILLE_ATR: "ATR_gaz"}
CODES_ELEC = _codes("coefficients_sonalgaz_elec.json")
CODES_GAZ = _codes("coefficients_sonalgaz_gaz.json")
COMBINAISONS_TURPE = _combinaisons_turpe()
OPTIONS_ATRD = _options_atrd()
_FACTURATION_FIXE = {"Règle historique": None, "Au jour": "jour", "Au mois": "mois"}


@register_node(OP_NODE_ENERGY_BILL)
class CalcNode_EnergyBill(CalcNode):
    MODEL_DEPENDENCIES = ['Facture/EnergyBill.py', 'Facture/SONALGAZ_Elec.py',
                          'Facture/SONALGAZ_gaz.py', 'Facture/TURPE.py',
                          'Facture/ATR_Transport_Distribution.py']
    icon = "icons/energy_bill.svg"
    op_code = OP_NODE_ENERGY_BILL
    op_title = "Facture d'énergie"
    content_label_objname = "calc_node_energy_bill"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 560
    WIDTH = 270
    CHOICES = [
        ("family", "Fournisseur / énergie", list(_FAMILLES), FAMILLE_ELEC),
        ("code_elec", "Code tarif électricité", CODES_ELEC, "41"),
        ("code_gaz", "Code tarif gaz", CODES_GAZ, "11"),
        ("turpe", "Tension — version d'utilisation", COMBINAISONS_TURPE, "HTA — LU_pf"),
        ("fixe_fr", "Composantes fixes TURPE", list(_FACTURATION_FIXE), "Règle historique"),
        ("option_atr", "Option d'acheminement gaz", OPTIONS_ATRD, "T4"),
    ]
    CHOICE_VISIBILITY = {
        "code_elec": ("family", FAMILLE_ELEC),
        "code_gaz": ("family", FAMILLE_GAZ),
        "turpe": ("family", FAMILLE_TURPE),
        "fixe_fr": ("family", FAMILLE_TURPE),
        "option_atr": ("family", FAMILLE_ATR),
    }
    # (clé, libellé, défaut, attribut du modèle, famille)
    _FIELDS_MODEL = [
        ("pmd", "PMD - puissance mise à disposition (kW)", 0, "PMD_kW", FAMILLE_ELEC),
        ("pma", "PMA - puissance max. absorbée (kW)", 0, "PMA_kW", FAMILLE_ELEC),
        ("kwh_pointe", "Énergie heures de pointe (kWh)", 0, "kWh_pointe", FAMILLE_ELEC),
        ("kwh_pleine", "Énergie heures pleines (kWh)", 0, "kWh_pleine", FAMILLE_ELEC),
        ("kwh_jour", "Énergie poste jour (kWh)", 0, "kWh_jour", FAMILLE_ELEC),
        ("kwh_hp", "Énergie hors pointe (kWh)", 0, "kWh_hors_pointe", FAMILLE_ELEC),
        ("kwh_nuit", "Énergie heures de nuit (kWh)", 0, "kWh_nuit", FAMILLE_ELEC),
        ("kwh_unique", "Énergie poste unique (kWh)", 0, "kWh_poste_unique", FAMILLE_ELEC),
        ("kvarh", "Énergie réactive (kvarh)", 0, "kvarh_reactif", FAMILLE_ELEC),
        ("soutien", "Soutien de l'État (DA)", 0, "state_support_DA", FAMILLE_ELEC),
        ("dmd", "DMD - débit mis à disposition (thermie/h)", 0, "DMD_thermie_h", FAMILLE_GAZ),
        ("dma", "DMA - débit max. absorbé (thermie/h)", 0, "DMA_thermie_h", FAMILLE_GAZ),
        ("thermies", "Gaz consommé (thermies)", 0, "thermies", FAMILLE_GAZ),
        ("entretien", "Redevance d'entretien du poste (DA)", 0, "maintenance_fee_DA", FAMILLE_GAZ),
        ("taxe_hab_gaz", "Taxe d'habitation (DA)", 0, "gas_housing_tax_DA", FAMILLE_GAZ),
        ("ps_pointe", "PS pointe (kW)", 0, "PS_pointe_kW", FAMILLE_TURPE),
        ("ps_hph", "PS heures pleines hiver (kW)", 0, "PS_HPH_kW", FAMILLE_TURPE),
        ("ps_hch", "PS heures creuses hiver (kW)", 0, "PS_HCH_kW", FAMILLE_TURPE),
        ("ps_hpb", "PS heures pleines été (kW)", 0, "PS_HPB_kW", FAMILLE_TURPE),
        ("ps_hcb", "PS heures creuses été (kW)", 0, "PS_HCB_kW", FAMILLE_TURPE),
        ("dep_pointe", "Dépassement pointe Σ ΔP² (kW², HTA)", 0, "PS_overrun_sq_pointe_kW2", FAMILLE_TURPE),
        ("dep_hph", "Dépassement HPH Σ ΔP² (kW², HTA)", 0, "PS_overrun_sq_HPH_kW2", FAMILLE_TURPE),
        ("dep_hch", "Dépassement HCH Σ ΔP² (kW², HTA)", 0, "PS_overrun_sq_HCH_kW2", FAMILLE_TURPE),
        ("dep_hpb", "Dépassement HPB Σ ΔP² (kW², HTA)", 0, "PS_overrun_sq_HPB_kW2", FAMILLE_TURPE),
        ("dep_hcb", "Dépassement HCB Σ ΔP² (kW², HTA)", 0, "PS_overrun_sq_HCB_kW2", FAMILLE_TURPE),
        ("dep_heures", "Heures de dépassement (h, BT > 36 kVA)", 0, "PS_overrun_hours", FAMILLE_TURPE),
        ("kwh_pointe_fr", "Énergie pointe (kWh)", 0, "kWh_pointe", FAMILLE_TURPE),
        ("kwh_hph", "Énergie HPH (kWh)", 0, "kWh_HPH", FAMILLE_TURPE),
        ("kwh_hch", "Énergie HCH (kWh)", 0, "kWh_HCH", FAMILLE_TURPE),
        ("kwh_hpb", "Énergie HPB (kWh)", 0, "kWh_HPB", FAMILLE_TURPE),
        ("kwh_hcb", "Énergie HCB (kWh)", 0, "kWh_HCB", FAMILLE_TURPE),
        ("prix_pointe", "Prix fourniture pointe (EUR/kWh)", 0, "supply_price_pointe_EUR_kWh", FAMILLE_TURPE),
        ("prix_hph", "Prix fourniture HPH (EUR/kWh)", 0, "supply_price_HPH_EUR_kWh", FAMILLE_TURPE),
        ("prix_hch", "Prix fourniture HCH (EUR/kWh)", 0, "supply_price_HCH_EUR_kWh", FAMILLE_TURPE),
        ("prix_hpb", "Prix fourniture HPB (EUR/kWh)", 0, "supply_price_HPB_EUR_kWh", FAMILLE_TURPE),
        ("prix_hcb", "Prix fourniture HCB (EUR/kWh)", 0, "supply_price_HCB_EUR_kWh", FAMILLE_TURPE),
        ("abo_fr", "Abonnement fournisseur (EUR/an)", 0, "supplier_subscription_EUR_year", FAMILLE_TURPE),
        ("hausse_ps", "Changement de PS simulé (kW, négatif = baisse)", 0, "PS_increase_kW", FAMILLE_TURPE),
        ("kwh_gaz", "Gaz consommé (kWh PCS)", 0, "gas_kWh", FAMILLE_ATR),
        ("prix_gaz", "Prix de la molécule (EUR/kWh)", 0, "gas_price_EUR_kWh", FAMILLE_ATR),
        ("car", "CAR - consommation annuelle de référence (MWh)", 0, "CAR_MWh", FAMILLE_ATR),
        ("cja", "CJA - capacité journalière souscrite (MWh/j)", 0, "CJA_MWh_j", FAMILLE_ATR),
        ("abo_gaz", "Abonnement fournisseur (EUR/an)", 0, "supplier_subscription_EUR_year", FAMILLE_ATR),
    ]
    # Champs facultatifs : vide = valeur par défaut du barème délégué.
    _FIELDS_OPTIONAL = [
        ("taxe_pe", "Taxe produits énergétiques (cDA/kWh ; vide = barème)",
         "energy_products_tax_cDA_kWh", FAMILLE_ELEC),
        ("taxe_hab", "Taxe d'habitation (DA ; vide = barème)", "housing_tax_DA", FAMILLE_ELEC),
        ("taxe_pe_gaz", "Taxe produits énergétiques (DA/thermie ; vide = barème)",
         "energy_products_tax_DA_thermie", FAMILLE_GAZ),
        ("accise_fr", "Accise électricité (EUR/kWh ; vide = grille, non vérifiée)",
         "electricity_excise_EUR_kWh", FAMILLE_TURPE),
        ("kvarh_fr", "Énergie réactive pointe + HPH (kvarh, HTA ; vide = non saisie)",
         "kvarh_pointe_HPH", FAMILLE_TURPE),
        ("tva_fr", "Taux de TVA (ex. 0.20 ; vide = TVA non calculée)", "vat_rate", FAMILLE_TURPE),
        ("cjn", "CJN (MWh/j ; vide = déduite par le module)", "CJN_MWh_j", FAMILLE_ATR),
        ("modulation", "Modulation hivernale (MWh/j ; vide = estimée)", "modulation_MWh_j", FAMILLE_ATR),
        ("niveau", "Niveau tarifaire régional (vide = défaut du module)",
         "regional_tariff_level", FAMILLE_ATR),
        ("distance", "Distance (km, option TP ; vide = aucune)", "distance_km", FAMILLE_ATR),
        ("densite", "Densité de la commune (hab/km², option TP ; vide = coefficient 1)",
         "commune_density_hab_km2", FAMILLE_ATR),
        ("debit_norm", "Débit normalisé (Nm³/h, T1 à T3 dès 07/2026 ; vide = non compté)",
         "gas_standard_flow_Nm3_h", FAMILLE_ATR),
        ("accise_gaz", "Accise gaz (EUR/kWh ; vide = barème)", "gas_excise_EUR_kWh", FAMILLE_ATR),
        ("cta_gaz", "Taux CTA distribution (vide = grille)", "gas_distribution_cta_rate", FAMILLE_ATR),
    ]
    # Champs texte facultatifs : vide = défaut du module délégué.
    _FIELDS_TEXT = [
        ("profil", "Profil de consommation (vide = défaut du module)", "gas_profile", FAMILLE_ATR),
        ("station", "Station météo (vide = défaut du module)", "weather_station", FAMILLE_ATR),
        ("reseau", "Réseau de transport (vide = défaut du module)", "transport_network", FAMILLE_ATR),
    ]
    FIELDS = ([("start", "Début de période (AAAA-MM-JJ)", "2025-01-01"),
               ("end", "Fin de période (AAAA-MM-JJ)", "2025-01-31")]
              + [(k, label, d) for k, label, d, _a, _f in _FIELDS_MODEL]
              + [(k, label, "") for k, label, _a, _f in _FIELDS_OPTIONAL + _FIELDS_TEXT])
    FIELD_VISIBILITY = dict(
        [(k, ("family", fam)) for k, _l, _d, _a, fam in _FIELDS_MODEL]
        + [(k, ("family", fam)) for k, _l, _a, fam in _FIELDS_OPTIONAL + _FIELDS_TEXT])
    RESULTS = [
        ("period", "Période facturée"),
        ("htva", "Total hors TVA"),
        ("tva", "TVA"),
        ("total", "Total facture"),
        ("price", "Prix moyen HTVA"),
        ("marginal", "Coût marginal HTVA (gaz France)"),
        ("delta_ps", "Changement de PS : Δ TURPE + CTA annuel"),
    ]
    SIGNAL_LABELS = {
        "fixed_charge": "Redevance fixe",
        "capacity_charge": "Puissance / débit mis à disposition",
        "peak_demand_charge": "Puissance / débit max. absorbé",
        "energy_charge": "Énergie",
        "reactive_charge": "Énergie réactive (négatif = bonification)",
        "taxes_excl_vat": "Taxes soumises à TVA (CTA + accise)",
        "network_charge": "Acheminement (TURPE ; ATRD + ATRT)",
        "total_excl_vat": "Total hors TVA",
        "vat": "TVA",
        "other_charges": "Taxes et redevances annexes",
        "total_bill": "Total facture",
        "energy_kWh": "Énergie facturée (kWh ; gaz France en kWh PCS)",
        "energy_thermie": "Gaz facturé (thermies)",
        "average_price_excl_vat": "Prix moyen HTVA (par MWh ou par thermie)",
        "billing_days": "Jours facturés",
        "marginal_price_excl_vat_EUR_MWh": "Coût marginal HTVA du gaz (EUR/MWh PCS)",
        "marginal_supply_EUR_MWh": "Coût marginal : molécule (EUR/MWh PCS)",
        "marginal_network_EUR_MWh": "Coût marginal : terme proportionnel ATRD (EUR/MWh PCS)",
        "marginal_excise_EUR_MWh": "Coût marginal : accise gaz (EUR/MWh PCS)",
        "PS_change_fixed_annual_delta_EUR_year": "Changement de PS : Δ soutirage fixe annuel (EUR/an)",
        "PS_change_network_delta_EUR": "Changement de PS : Δ TURPE de la période (EUR)",
        "PS_change_network_cta_annual_delta_EUR_year": "Changement de PS : Δ TURPE + CTA annuel (EUR/an)",
    }

    def _text(self, key, default=""):
        if hasattr(self, "content") and key in self.content.edits:
            self._params[key] = self.content.edits[key].text()
        return str(self.get_param_text(key, default)).strip()

    def _strict_num(self, key, default):
        """Nombre saisi ; vide = ``default`` ; saisie illisible = erreur (pas de
        repli silencieux sur 0)."""
        texte = self._text(key, "" if default is None else default)
        if texte == "":
            return default
        try:
            return float(texte.replace(",", "."))
        except ValueError:
            raise ValueError("%s : valeur non numérique pour %r : %r"
                             % (self.op_title, key, texte))

    def verifier_saisies(self):
        """Rien ici : `_strict_num` refuse déjà toute saisie illisible, sur les
        seuls champs utilisés, après avoir effacé le modèle périmé."""

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        famille = self.choice("family", FAMILLE_ELEC)
        if famille not in _FAMILLES:
            raise ValueError("%s : fournisseur inconnu %r" % (self.op_title, famille))
        M = EnergyBill()
        M.family = _FAMILLES[famille]
        if famille == FAMILLE_ELEC:
            M.tariff_code = self.choice("code_elec", "41")
        elif famille == FAMILLE_GAZ:
            M.tariff_code = self.choice("code_gaz", "11")
        elif famille == FAMILLE_TURPE:
            combinaison = self.choice("turpe", "HTA — LU_pf")
            if " — " not in combinaison:
                raise ValueError("%s : combinaison TURPE illisible %r"
                                 % (self.op_title, combinaison))
            M.voltage_domain, M.usage_version = combinaison.split(" — ", 1)
            regle = self.choice("fixe_fr", "Règle historique")
            if regle not in _FACTURATION_FIXE:
                raise ValueError("%s : facturation des fixes inconnue %r" % (self.op_title, regle))
            M.fixed_billing = _FACTURATION_FIXE[regle]
        else:
            M.gas_access_tariff = self.choice("option_atr", "T4")
        M.start = self._text("start")
        M.end = self._text("end")
        for key, _label, default, attr, fam in self._FIELDS_MODEL:
            if fam == famille:
                setattr(M, attr, self._strict_num(key, default))
        for key, _label, attr, fam in self._FIELDS_OPTIONAL:
            if fam == famille and self._text(key):
                setattr(M, attr, self._strict_num(key, None))
        for key, _label, attr, fam in self._FIELDS_TEXT:
            if fam == famille and self._text(key):
                setattr(M, attr, self._text(key))
        if M.regional_tariff_level is not None:
            M.regional_tariff_level = int(M.regional_tariff_level)
        M.calculate()
        self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
        unite = "%s/MWh" % M.currency if M.energy_kWh is not None else "%s/thermie" % M.currency
        self.show_result("period", "%s (%d j)" % (M.billing_period, M.billing_days))
        self.show_result("htva", "%s %s" % (fmt(M.total_excl_vat, "%.2f"), M.currency))
        self.show_result("tva", "%s %s" % (fmt(M.vat, "%.2f"), M.currency))
        self.show_result("total", "%s %s" % (fmt(M.total_bill, "%.2f"), M.currency))
        self.show_result("price", "-" if M.average_price_excl_vat is None
                         else "%s %s" % (fmt(M.average_price_excl_vat, "%.4g"), unite))
        self.show_result("marginal", "-" if M.marginal_price_excl_vat_EUR_MWh is None
                         else "%s EUR/MWh PCS" % fmt(M.marginal_price_excl_vat_EUR_MWh, "%.2f"))
        self.show_result("delta_ps", "-" if M.PS_change_network_cta_annual_delta_EUR_year is None
                         else "%+g kW : %s EUR/an" % (M.PS_increase_kW or 0.0,
                                                      fmt(M.PS_change_network_cta_annual_delta_EUR_year, "%+.2f")))
        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        return None
