# -*- coding: utf-8 -*-
"""Étude tarifaire Sonelgaz d'un site HTA sur 12 mois : option de tarif, PMD, réactif, heures de pointe.

Chaque montant est une facture mensuelle recalculée par ``SONALGAZ_Elec.Sonalgaz_Elec`` (aucun barème ici), toutes taxes
comprises et sommée sur l'année. Quatre actions :
    puissance : PMD ramenée au plus petit palier normalisé qui couvre la plus forte PMA de l'année ;
    réactif : kvarh ramenés à E·tan(arccos(cos_phi_vise)), sans jamais les augmenter ;
    pointe : une part des kWh de pointe passe en heures de nuit, à énergie et PMA constantes ;
    option : la moins chère des quatre (T41, T42, T43, T44).
``gain_*_DA`` chiffre chaque action SEULE, par rapport à la situation actuelle. ``gain_cumule_DA`` vient d'une facture
recalculée avec toutes les actions : il s'écarte de la somme des gains séparés dès que l'option change. ``cascade``
donne le détail, action après action ; ses gains s'additionnent.

SOURCES (``references()``) : CREG, « Tarifs de l'électricité et du gaz en Algérie, haute tension A et moyenne pression »
    (2016), p. 3 (choix libre de l'option), 6 (paliers de PMD), 7 et 8 (seuil réactif de 50 %, somme mensuelle).
    Paliers : la brochure cite la décision CREG D/11-13/CD du 26/09/2013. SOURCE INDIRECTE : la décision n'a pas été lue.

VALIDATION (test/Facture/Algerie/test_sonalgaz_tariff_study.py), corrigé de la formation « Auditeur énergétique DZ »,
    site anonyme de 12 mois, calculé / corrigé (DA/an) : T41 46 277 803,63 / 46 277 803,62 ; T42 51 101 188,81 /
    51 101 188,82 ; T43 55 129 227,80 / identique ; T44 60 741 240,01 / 60 738 624,06 (le classeur prend 375,60 cDA/kWh
    au lieu de 375,62) ; PMD 5 000 -> 4 000 kW 310 200 DA HT / identique ; malus réactif 879 336,37 DA HT / identique.
    La compensation, le déplacement de pointe et le cumul n'ont pas de corrigé : calcul seul.

LIMITES : tarifs HTA 41 à 44, 12 mois civils d'une même année, énergies FACTURÉES (un comptage côté BT se majore avant,
    voir ``SONALGAZ_Elec``). La PMA ne change pas quand la pointe est déplacée. ``kvar_moyen`` suppose une compensation
    en service 24 h sur 24 : c'est un minimum, pas un dimensionnement. Soutien de l'État non compté (constante).
    Barème de 2016 : dernière facture émise qui le confirme, mars 2025.
"""
import calendar
import contextlib
import io
import math
from datetime import date

from Facture.SONALGAZ_Elec import BAREME_CONFIRME_JUSQU_AU, Sonalgaz_Elec, input_Contrat, input_Facture
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: PMD normalisées en HTA (kW) : brochure CREG 2016, p. 6, d'après la décision D/11-13/CD (source indirecte).
PALIERS_PMD_KW = (50, 80, 120, 200, 320, 500, 650, 800, 1000, 1500, 2000, 2500, 3000, 4000, 4500, 5000, 7500, 10000,
                  12500, 15000)
TARIFS = Sonalgaz_Elec.SUPPORTED_HTA_CODES


def nombre(nom, v, mini=0.0, maxi=math.inf, strict=False):
    """Nombre fini de [mini, maxi] ; refus en nommant la donnée."""
    if v is None:
        raise ValueError("%s : donnée manquante" % nom)
    if isinstance(v, (bool, str)) or not math.isfinite(v) or v > maxi or v < mini or (strict and v == mini):
        raise ValueError("%s : valeur %r hors du domaine (%s %g%s)" % (
            nom, v, "plus de" if strict else "au moins", mini, "" if maxi == math.inf else ", au plus %g" % maxi))
    return v


def douze_mois(nom, valeurs):
    """Douze valeurs positives ou nulles, de janvier à décembre."""
    if valeurs is None:
        raise ValueError("%s : donnée manquante (12 valeurs, de janvier à décembre)" % nom)
    if not isinstance(valeurs, (list, tuple)) or len(valeurs) != 12:
        raise ValueError("%s : liste de 12 valeurs attendue, de janvier à décembre" % nom)
    return [nombre("%s, mois %d" % (nom, i + 1), v) for i, v in enumerate(valeurs)]


def annee_civile(annee):
    if nombre("Année", annee, 1) != int(annee):
        raise ValueError("Année : nombre entier attendu (reçu %r)" % (annee,))
    return int(annee)


def reserve_bareme(annee, confirme):
    return ("barème de 2016 non confirmé après le %s" % confirme.strftime("%d/%m/%Y")
            if date(annee, 12, 31) > confirme else None)


def palier_PMD(PMA_kW):
    """Plus petite PMD normalisée (kW) qui couvre ``PMA_kW``."""
    nombre("PMA", PMA_kW)
    for p in PALIERS_PMD_KW:
        if p >= PMA_kW:
            return p
    raise ValueError("PMA de %g kW : au-delà de la plus forte PMD HTA (%d kW)" % (PMA_kW, PALIERS_PMD_KW[-1]))


class Object:
    INTERFACE = {
        'titre': "Étude tarifaire Sonelgaz (Algérie) sur 12 mois, HTA", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'annee', 'l': 'Année des factures', 'u': '', 'defaut': None},
            {'k': 'nuit_kWh', 'l': 'Énergie de nuit, 12 mois', 'u': 'kWh', 'defaut': None},
            {'k': 'pointe_kWh', 'l': 'Énergie de pointe, 12 mois', 'u': 'kWh', 'defaut': None},
            {'k': 'pleines_kWh', 'l': 'Énergie en heures pleines, 12 mois', 'u': 'kWh', 'defaut': None},
            {'k': 'reactif_kvarh', 'l': 'Énergie réactive, 12 mois', 'u': 'kvarh', 'defaut': None},
            {'k': 'PMA_kW', 'l': 'Puissance maximale absorbée, 12 mois', 'u': 'kW', 'defaut': None},
            {'k': 'PMD_kW', 'l': 'Puissance mise à disposition actuelle', 'u': 'kW', 'defaut': None},
            {'k': 'cos_phi_vise', 'l': 'Cos phi visé (vide = sans compensation)', 'u': '', 'defaut': None},
            {'k': 'part_pointe_deplacee', 'l': 'Part de la pointe déplacée vers la nuit (0 à 1)', 'u': '',
             'defaut': 0.0},
            {'k': 'taxe_habitation_DA', 'l': "Taxe d'habitation (vide = valeur du module de facture)", 'u': 'DA/mois',
             'defaut': None}],
        'choix': [{'k': 'code_tarif', 'l': 'Tarif actuel', 'options': ['41', '42', '43', '44'], 'defaut': '41'}],
        'resultats': [
            {'k': 'cout_T41_DA', 'l': 'Coût annuel en T41, TTC', 'u': 'DA'},
            {'k': 'cout_T42_DA', 'l': 'Coût annuel en T42, TTC', 'u': 'DA'},
            {'k': 'cout_T43_DA', 'l': 'Coût annuel en T43, TTC', 'u': 'DA'},
            {'k': 'cout_T44_DA', 'l': 'Coût annuel en T44, TTC', 'u': 'DA'},
            {'k': 'tarif_optimal', 'l': 'Tarif le moins cher aujourd\'hui', 'u': ''},
            {'k': 'gain_tarif_DA', 'l': 'Gain du changement de tarif seul', 'u': 'DA/an'},
            {'k': 'PMA_max_kW', 'l': 'Plus forte PMA', 'u': 'kW'},
            {'k': 'PMD_palier_kW', 'l': 'PMD normalisée suffisante', 'u': 'kW'},
            {'k': 'gain_PMD_DA', 'l': 'Gain de la PMD seule', 'u': 'DA/an'},
            {'k': 'malus_reactif_HT_DA', 'l': 'Malus réactif actuel, hors taxes', 'u': 'DA/an'},
            {'k': 'gain_reactif_DA', 'l': 'Gain de la compensation seule', 'u': 'DA/an'},
            {'k': 'kvar_moyen', 'l': 'Compensation moyenne, mois le plus chargé', 'u': 'kvar'},
            {'k': 'gain_pointe_DA', 'l': 'Gain du déplacement de pointe seul', 'u': 'DA/an'},
            {'k': 'tarif_final', 'l': 'Tarif retenu avec toutes les actions', 'u': ''},
            {'k': 'cout_final_DA', 'l': 'Coût annuel avec toutes les actions, TTC', 'u': 'DA'},
            {'k': 'gain_cumule_DA', 'l': 'Gain cumulé, facture recalculée', 'u': 'DA/an'},
            {'k': 'gain_cumule_pct', 'l': 'Gain cumulé', 'u': '%'},
            {'k': 'avertissement', 'l': 'Réserve', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.annee = self.nuit_kWh = self.pointe_kWh = self.pleines_kWh = self.reactif_kvarh = self.PMA_kW = None
        self.PMD_kW = self.cos_phi_vise = self.taxe_habitation_DA = None
        self.part_pointe_deplacee = 0.0
        self.code_tarif = '41'
        self.cascade = []                    # [(action, coût annuel TTC, gain de l'étape)]
        clear_results(self)

    # ------------------------------------------------------------ facture annuelle
    def _annee(self, tarif, PMD, reactif=False, pointe=False):
        """(coût TTC, malus réactif HT) de l'année ; ``reactif`` et ``pointe`` appliquent l'action."""
        cle = (tarif, PMD, reactif, pointe)
        if cle in self._factures:
            return self._factures[cle]
        total = malus = 0.0
        options = {} if self.taxe_habitation_DA is None else {'Taxe_Habitation': self.taxe_habitation_DA}
        for m, (nuit, hp, pleines, kvarh, kvarh_vise, PMA) in enumerate(self._mois, start=1):
            deplace = hp * self.part_pointe_deplacee if pointe else 0.0
            facture = input_Facture(
                start=date(self._an, m, 1), end=date(self._an, m, calendar.monthrange(self._an, m)[1]),
                cadran_1_kWh=nuit + deplace, cadran_2_kWh=hp - deplace, cadran_3_kWh=pleines,
                kvarh_reactif=kvarh_vise if reactif else kvarh, PMA_kW=PMA, **options)
            calc = Sonalgaz_Elec(input_Contrat(code_tarif=tarif, PMD_kW=PMD), facture)
            with contextlib.redirect_stdout(io.StringIO()):          # le module imprime le dépassement réactif
                calc.calculate(include_simulation=False)
            total += calc.montant_total_facture
            malus += max(calc.montant_reactif, 0.0)
        self._factures[cle] = total, malus
        return total, malus

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.cascade = []
        self._factures = {}
        self._an = annee_civile(self.annee)
        nuit, hp, pleines, kvarh, PMA = (douze_mois(nom, v) for nom, v in (
            ('Énergie de nuit', self.nuit_kWh), ('Énergie de pointe', self.pointe_kWh),
            ('Énergie en heures pleines', self.pleines_kWh), ('Énergie réactive', self.reactif_kvarh),
            ('PMA', self.PMA_kW)))
        nombre('PMD actuelle', self.PMD_kW, strict=True)
        nombre('Part de la pointe déplacée', self.part_pointe_deplacee, 0.0, 1.0)
        if self.taxe_habitation_DA is not None:
            nombre("Taxe d'habitation", self.taxe_habitation_DA)
        tarif = str(self.code_tarif)
        if tarif not in TARIFS:
            raise ValueError("Tarif actuel %r : %s attendu" % (self.code_tarif, ', '.join(TARIFS)))
        active = [a + b + c for a, b, c in zip(nuit, hp, pleines)]
        if self.cos_phi_vise is None:
            vise = kvarh
        else:
            tan = math.tan(math.acos(nombre('Cos phi visé', self.cos_phi_vise, 0.0, 1.0, strict=True)))
            vise = [min(w, e * tan) for w, e in zip(kvarh, active)]
        self._mois = list(zip(nuit, hp, pleines, kvarh, vise, PMA))
        PMD, PMA_max = self.PMD_kW, max(PMA)
        palier = palier_PMD(PMA_max)

        couts = {t: self._annee(t, PMD)[0] for t in TARIFS}
        actuel, malus = self._annee(tarif, PMD)
        optimal = min(couts, key=couts.get)
        # toutes les actions, une à une dans la même facture : aucun double compte
        etapes = [("Situation actuelle, T%s, PMD %g kW" % (tarif, PMD), actuel),
                  ("PMD au palier de %d kW" % palier, self._annee(tarif, palier)[0]),
                  ("Compensation au cos phi visé", self._annee(tarif, palier, True)[0]),
                  ("Pointe déplacée vers la nuit", self._annee(tarif, palier, True, True)[0])]
        finals = {t: self._annee(t, palier, True, True)[0] for t in TARIFS}
        final = min(finals, key=finals.get)
        etapes.append(("Passage au T%s" % final if final != tarif else "Tarif T%s conservé" % tarif, finals[final]))

        self.cout_T41_DA, self.cout_T42_DA, self.cout_T43_DA, self.cout_T44_DA = (couts[t] for t in TARIFS)
        self.tarif_optimal, self.tarif_final = 'T' + optimal, 'T' + final
        self.gain_tarif_DA = actuel - couts[optimal]
        self.PMA_max_kW, self.PMD_palier_kW = PMA_max, palier
        self.gain_PMD_DA = actuel - self._annee(tarif, palier)[0]
        self.malus_reactif_HT_DA = malus
        self.gain_reactif_DA = actuel - self._annee(tarif, PMD, True)[0]
        self.kvar_moyen = max((w - v) / (24 * calendar.monthrange(self._an, m)[1])
                              for m, (w, v) in enumerate(zip(kvarh, vise), start=1))
        self.gain_pointe_DA = actuel - self._annee(tarif, PMD, False, True)[0]
        self.cout_final_DA = finals[final]
        self.gain_cumule_DA = actuel - self.cout_final_DA
        self.gain_cumule_pct = 100 * self.gain_cumule_DA / actuel
        self.cascade = [(nom, cout, avant - cout) for (nom, cout), avant in
                        zip(etapes, [actuel] + [c for _, c in etapes])]
        reserves = [reserve_bareme(self._an, BAREME_CONFIRME_JUSQU_AU),
                    "PMD actuelle inférieure à la plus forte PMA (%g kW) : le palier l'augmente" % PMA_max
                    if PMD < PMA_max else None]
        self.avertissement = ' ; '.join(r for r in reserves if r) or None
        lignes = {'Coût annuel T%s, TTC (DA)' % t: couts[t] for t in TARIFS}
        lignes.update({'Tarif le moins cher': self.tarif_optimal, 'Gain du changement de tarif seul (DA/an)': self.gain_tarif_DA,
                       'PMA maximale (kW)': PMA_max, 'PMD normalisée (kW)': palier,
                       'Gain de la PMD seule (DA/an)': self.gain_PMD_DA, 'Malus réactif HT (DA/an)': malus,
                       'Gain de la compensation seule (DA/an)': self.gain_reactif_DA,
                       'Compensation moyenne (kvar)': self.kvar_moyen,
                       'Gain du déplacement de pointe seul (DA/an)': self.gain_pointe_DA})
        lignes.update({'Cumul : %s (DA/an)' % nom: cout for nom, cout, _ in self.cascade})
        lignes.update({'Gain cumulé (DA/an)': self.gain_cumule_DA, 'Gain cumulé (%)': self.gain_cumule_pct,
                       'Réserve': self.avertissement or ''})
        self.df = build_df(self, lignes)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('creg_algerie_2016_hta_mp', page='3, 6, 7 et 8',
                 note='paliers de PMD : décision D/11-13/CD citée par la brochure, non lue')]
