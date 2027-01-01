# -*- coding: utf-8 -*-
"""Étude tarifaire du gaz Sonelgaz en moyenne pression : T21 contre T22 et seuil d'indifférence.

Le T21 a une redevance et un débit plus chers, une énergie moins chère. À débit mis à disposition (DMD) donné, les deux
factures se croisent à :
    seuil = [(R21 + c21·DMD) − (R22 + c22·DMD)] / (e22 − e21)      th/mois
Au-dessus, le T21 est le moins cher. Les coûts et les termes du seuil viennent de ``SONALGAZ_gaz.Sonalgaz_Gaz``
(aucun barème ici) ; les taxes sont les mêmes pour les deux options et ne déplacent pas le seuil.

SOURCES (``references()``) : CREG, « Tarifs de l'électricité et du gaz en Algérie, haute tension A et moyenne pression »
    (2016), p. 10 (prix, choix libre de l'option) et 12 (somme mensuelle).

VALIDATION (test/Facture/Algerie/test_sonalgaz_tariff_study.py) : seuil calculé / formule posée à la main avec les prix de
    la brochure : DMD 500 th/h 53 417 / 53 417 th/mois ; 1 000 : 74 703 / 74 703 ; 5 000 : 244 993 / 244 993.
    La formation ne publie pas de corrigé pour le gaz.

LIMITES : T21 et T22 seulement, 12 mois civils d'une même année. La DMD est saisie en th/h ; la brochure (p. 11) la fixe
    par paliers en Nm3/h, non vérifiés ici. Barème de 2016 : dernière facture émise qui le confirme, mars 2025 (T11).
"""
import calendar
from datetime import date

from Facture.SONALGAZ_gaz import BAREME_CONFIRME_JUSQU_AU, Sonalgaz_Gaz, input_Contrat, input_Facture
from Facture.SonalgazTariffStudy import annee_civile, douze_mois, nombre, reserve_bareme
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

TARIFS = ('21', '22')


class Object:
    INTERFACE = {
        'titre': "Gaz Sonelgaz (Algérie) en moyenne pression : T21 contre T22", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'annee', 'l': 'Année des factures', 'u': '', 'defaut': None},
            {'k': 'gaz_th', 'l': 'Gaz consommé, 12 mois', 'u': 'th', 'defaut': None},
            {'k': 'DMD_th_h', 'l': 'Débit mis à disposition', 'u': 'th/h', 'defaut': None}],
        'choix': [{'k': 'code_tarif', 'l': 'Tarif actuel', 'options': ['21', '22'], 'defaut': '21'}],
        'resultats': [
            {'k': 'cout_T21_DA', 'l': 'Coût annuel en T21, TTC', 'u': 'DA'},
            {'k': 'cout_T22_DA', 'l': 'Coût annuel en T22, TTC', 'u': 'DA'},
            {'k': 'tarif_optimal', 'l': 'Tarif le moins cher', 'u': ''},
            {'k': 'gain_DA', 'l': 'Gain du changement de tarif', 'u': 'DA/an'},
            {'k': 'seuil_th_mois', 'l': "Seuil d'indifférence T21 / T22", 'u': 'th/mois'},
            {'k': 'moyenne_th_mois', 'l': 'Consommation moyenne', 'u': 'th/mois'},
            {'k': 'avertissement', 'l': 'Réserve', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.annee = self.gaz_th = self.DMD_th_h = None
        self.code_tarif = '21'
        clear_results(self)

    def _facture(self, tarif, mois, thermies):
        f = input_Facture(start=date(self._an, mois, 1), thermies=thermies,
                          end=date(self._an, mois, calendar.monthrange(self._an, mois)[1]))
        calc = Sonalgaz_Gaz(input_Contrat(code_tarif=tarif, DMD_thermie_h=self.DMD_th_h), f)
        calc.calculate()
        return calc

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self._an = annee_civile(self.annee)
        gaz = douze_mois('Gaz consommé', self.gaz_th)
        nombre('Débit mis à disposition', self.DMD_th_h)
        tarif = str(self.code_tarif)
        if tarif not in TARIFS:
            raise ValueError("Tarif actuel %r : 21 ou 22 attendu" % (self.code_tarif,))
        couts = {t: sum(self._facture(t, m, th).montant_total_facture for m, th in enumerate(gaz, start=1))
                 for t in TARIFS}
        unite = {t: self._facture(t, 1, 1.0) for t in TARIFS}        # part fixe et prix d'une thermie
        fixe = {t: c.montant_fixe + c.montant_DMD for t, c in unite.items()}
        self.seuil_th_mois = (fixe['21'] - fixe['22']) / (unite['22'].montant_energie - unite['21'].montant_energie)
        self.cout_T21_DA, self.cout_T22_DA = couts['21'], couts['22']
        optimal = min(couts, key=couts.get)
        self.tarif_optimal = 'T' + optimal
        self.gain_DA = couts[tarif] - couts[optimal]
        self.moyenne_th_mois = sum(gaz) / 12
        self.avertissement = reserve_bareme(self._an, BAREME_CONFIRME_JUSQU_AU)
        self.df = build_df(self, {
            'Coût annuel T21, TTC (DA)': couts['21'], 'Coût annuel T22, TTC (DA)': couts['22'],
            'Tarif le moins cher': self.tarif_optimal, 'Gain du changement (DA/an)': self.gain_DA,
            "Seuil d'indifférence (th/mois)": self.seuil_th_mois, 'Consommation moyenne (th/mois)': self.moyenne_th_mois,
            'Réserve': self.avertissement or ''})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('creg_algerie_2016_hta_mp', page='10 et 12')]
