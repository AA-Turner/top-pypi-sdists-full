# -*- coding: utf-8 -*-
"""Cascade a contre-courant a UNE section : absorbeur et stripper.

C'est la « methode de groupe » de Kremser : elle relie les compositions des
courants ENTRANTS et SORTANTS au nombre d'etages d'equilibre, sans calculer le
detail etage par etage. C'est l'operation unitaire que les simulateurs de
procedes appellent « absorbeur simplifie » ou « separateur diphasique a N
etages » ; elle manquait au depot, dont le seul `Absorber` est celui d'une
machine a absorption (couple LiBr/H2O), pas un absorbeur de procede.

Source PRIMAIRE (invariant n.1) : J. D. Seader, E. J. Henley, D. K. Roper,
*Separation Process Principles*, 3e ed., Wiley 2011, ch.5 §5.4.1, p.186-188.
Toutes les equations portent leur numero du livre :

    (5-38)  A_i = L / (K_i V)                facteur d'absorption
    (5-51)  S_i = K_i V / L = 1 / A_i        facteur de stripping
    (5-47)  f_A = 1 / (A^N + A^(N-1) + ... + A + 1)
    (5-48)  f_A = (A - 1) / (A^(N+1) - 1)    fraction NON absorbee
    (5-50)  f_S = (S - 1) / (S^(N+1) - 1)    fraction NON strippee
    (5-54)  y_1 = y_(N+1) f_A + l_0 (1 - f_S)

`Kremser` est cite par Seader comme l'auteur d'origine (A. Kremser, *Natl.
Petroleum News*, 22(21), 43 (1930)) ; le traitement suivi ici est celui
d'Edmister (W. C. Edmister, *AIChE J.*, 3, 165-171 (1957)), que Seader retient.

CE QUE LA METHODE NE FAIT PAS -- a lire avant de s'en servir (invariant n.4)
---------------------------------------------------------------------------
C'est une methode de GROUPE : un facteur A_i EFFECTIF et CONSTANT remplace les
facteurs de chaque etage (Seader, texte sous l'eq. 5-47). Elle ne rend donc
ni profil de temperature, ni profil de debit, ni composition etage par etage,
et ne remplace pas un calcul rigoureux etage par etage. Elle suppose en outre :

  * des K-values constantes le long de la cascade -- d'ou l'usage, dans
    l'exemple 5.3, d'une temperature MOYENNE entre les deux entrees ;
  * des debits totaux L et V constants -- les facteurs sont estimes sur les
    valeurs ENTRANTES ;
  * des etages a l'equilibre, adiabatiques.

L'ecart que cela produit est reel et n'est pas masque : il se mesure dans
`test/Distillation/test_kremser_seader_exemple_5_3.py`.

Unites : le modele est en DEBITS MOLAIRES, dans une unite quelconque mais
UNIQUE (lbmol/h dans l'exemple 5.3, mol/s ailleurs) -- aucune conversion n'est
faite, aucune n'est necessaire : A et f_A sont sans dimension.
"""

from __future__ import annotations

from ThermodynamicCycles.References import registry as _refs

#: Renvoi unique de tout le module (invariant n.1 : aucune valeur sans source).
CITATION = _refs.cite(
    'seader_2011', chapter='5', section='5.4.1', page='186-188',
    note='methode de groupe de Kremser, eq. (5-38) a (5-54)',
)

#: En deca de cet ecart a 1, la forme (5-48) perd toute precision (0/0) : la
#: forme (5-47) est employee a sa place. Ce n'est PAS une approximation -- les
#: deux equations sont algebriquement identiques, Seader les donne l'une apres
#: l'autre ; seul le conditionnement numerique differe.
TOLERANCE_FACTEUR_UNITAIRE = 1e-9


class CascadeSpecificationError(ValueError):
    """Specification impossible : debit nul, etage negatif, K-value absente.

    Levee plutot que rabattue sur une valeur par defaut (invariant n.2)."""


def fraction_non_transferee(facteur, n_stages):
    """Fraction NON transferee d'une espece -- `f_A` (5-48) ou `f_S` (5-50).

    `facteur` est `A` pour une absorption, `S` pour un stripping ; les deux
    equations ont la MEME forme, Seader emploie d'ailleurs la meme figure 5.9
    pour les deux.

    Cas limites, tous exacts :
      * `facteur == 0` : rien ne passe en phase receveuse, f = 1 ;
      * `facteur == 1` : (5-47) donne 1/(N+1) -- c'est la limite de (5-48),
        pas un rabattement ;
      * `facteur` grand : f -> 0.
    """
    if n_stages < 1:
        raise CascadeSpecificationError(
            "nombre d'etages d'equilibre : %r. La methode de Kremser exige au "
            "moins un etage." % (n_stages,))
    if facteur < 0:
        raise CascadeSpecificationError(
            "facteur d'absorption/stripping negatif : %r. Un debit ou une "
            "K-value negatifs n'ont pas de sens physique." % (facteur,))
    if facteur == 0.0:
        return 1.0
    if abs(facteur - 1.0) <= TOLERANCE_FACTEUR_UNITAIRE:
        return 1.0 / (n_stages + 1.0)          # (5-47) avec A = 1
    return (facteur - 1.0) / (facteur ** (n_stages + 1) - 1.0)     # (5-48)


class KremserCascade:
    """Absorbeur ou stripper a `n_stages` etages d'equilibre.

    Les courants sont donnes par espece, en debit molaire :

        vapeur_entrante  {espece: y_(N+1)}   -- entre en BAS  (eq. 5-45)
        liquide_entrant  {espece: l_0}       -- entre en HAUT (eq. 5-52)
        k_values         {espece: K_i}       -- a la temperature MOYENNE des
                                                deux entrees (cf. exemple 5.3)

    Une espece presente dans un courant mais absente de `k_values` leve : une
    K-value inconnue n'est pas une K-value nulle.

    Exemple (exemple 5.3 de Seader, absorption d'hydrocarbures par une huile) ::

        cascade = KremserCascade(
            n_stages=6,
            vapeur_entrante={'C1': 160.0, 'C2': 370.0, 'C3': 240.0,
                             'nC4': 25.0, 'nC5': 5.0},
            liquide_entrant={'nC4': 0.05, 'nC5': 0.78, 'huile': 164.17},
            k_values={'C1': 6.65, 'C2': 1.64, 'C3': 0.584, 'nC4': 0.195,
                      'nC5': 0.0713, 'huile': 0.0001},
        )
        resultat = cascade.calculate()
        resultat.vapeur_sortante['C1']     # 155.0 lbmol/h
    """

    INTERFACE = {'titre': 'Absorbeur / stripper à étages (Kremser)', 'entrees': [], 'sorties': [], 'constructeur': {'n_stages': 6, 'vapeur_entrante': {'C1': 160.0, 'C2': 370.0, 'C3': 240.0, 'nC4': 25.0, 'nC5': 5.0}, 'liquide_entrant': {'nC4': 0.05, 'nC5': 0.78, 'huile': 164.17}, 'k_values': {'C1': 6.65, 'C2': 1.64, 'C3': 0.584, 'nC4': 0.195, 'nC5': 0.0713, 'huile': 0.0001}}, 'parametres': [{'k': 'n_stages', 'l': 'Nombre d’étages d’équilibre', 'u': '', 'defaut': None}, {'k': 'vapeur_entrante', 'l': 'Vapeur entrante par espèce (en bas)', 'u': 'débit molaire', 'defaut': None}, {'k': 'liquide_entrant', 'l': 'Liquide entrant par espèce (en haut)', 'u': 'débit molaire', 'defaut': None}, {'k': 'k_values', 'l': 'K-values par espèce (température moyenne)', 'u': '', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'V', 'l': 'Débit molaire total de vapeur entrante', 'u': 'débit molaire'}, {'k': 'L', 'l': 'Débit molaire total de liquide entrant', 'u': 'débit molaire'}]}

    def __init__(self, n_stages, vapeur_entrante, liquide_entrant, k_values):
        self.n_stages = int(n_stages)
        self.vapeur_entrante = dict(vapeur_entrante or {})
        self.liquide_entrant = dict(liquide_entrant or {})
        self.k_values = dict(k_values or {})
        self.citation = CITATION

    # ------------------------------------------------------------------ API
    @property
    def V(self):
        """Debit molaire total de vapeur entrante, `V_(N+1)`."""
        return sum(self.vapeur_entrante.values())

    @property
    def L(self):
        """Debit molaire total de liquide entrant, `L_0`."""
        return sum(self.liquide_entrant.values())

    def especes(self):
        """Especes presentes dans l'un ou l'autre courant, ordre stable."""
        vues = list(self.vapeur_entrante)
        for espece in self.liquide_entrant:
            if espece not in vues:
                vues.append(espece)
        return vues

    def facteur_absorption(self, espece):
        """`A_i = L / (K_i V)` -- equation (5-38)."""
        k = self._k(espece)
        if k == 0.0:
            return float('inf')            # espece non volatile : tout absorbe
        return self.L / (k * self.V)

    def facteur_stripping(self, espece):
        """`S_i = K_i V / L` -- equation (5-51)."""
        return self._k(espece) * self.V / self.L

    def calculate(self):
        """Resout la cascade. Rend un `ResultatCascade`."""
        self._verifier()
        vapeur_sortante = {}
        liquide_sortant = {}
        facteurs = {}
        for espece in self.especes():
            y_entrant = self.vapeur_entrante.get(espece, 0.0)
            l_entrant = self.liquide_entrant.get(espece, 0.0)
            A = self.facteur_absorption(espece)
            S = self.facteur_stripping(espece)
            f_A = 0.0 if A == float('inf') else fraction_non_transferee(
                A, self.n_stages)
            f_S = fraction_non_transferee(S, self.n_stages)
            # (5-54) : ce qui n'est pas absorbe de la vapeur entrante, plus ce
            # qui est strippe du liquide entrant.
            y_sortant = y_entrant * f_A + l_entrant * (1.0 - f_S)
            # Bilan matiere global par constituant (Seader, eq. (1) de
            # l'exemple 5.3) : l_N = l_0 + y_(N+1) - y_1.
            vapeur_sortante[espece] = y_sortant
            liquide_sortant[espece] = l_entrant + y_entrant - y_sortant
            facteurs[espece] = {'A': A, 'S': S, 'fA': f_A, 'fS': f_S}
        return ResultatCascade(
            n_stages=self.n_stages,
            vapeur_sortante=vapeur_sortante,
            liquide_sortant=liquide_sortant,
            facteurs=facteurs,
            citation=self.citation,
            entrants={e: self.vapeur_entrante.get(e, 0.0) + self.liquide_entrant.get(e, 0.0)
                      for e in vapeur_sortante},
        )

    # -------------------------------------------------------------- interne
    def _k(self, espece):
        try:
            k = self.k_values[espece]
        except KeyError:
            raise CascadeSpecificationError(
                "espece %r sans K-value. Une K-value inconnue n'est pas une "
                "K-value nulle : la fournir, ou retirer l'espece des courants."
                % (espece,)) from None
        if k < 0:
            raise CascadeSpecificationError(
                "K-value negative pour %r : %r." % (espece, k))
        return float(k)

    def _verifier(self):
        if self.V <= 0:
            raise CascadeSpecificationError(
                "debit de vapeur entrante nul ou negatif (%r) : les facteurs "
                "(5-38) et (5-51) ne sont pas definis." % (self.V,))
        if self.L <= 0:
            raise CascadeSpecificationError(
                "debit de liquide entrant nul ou negatif (%r) : les facteurs "
                "(5-38) et (5-51) ne sont pas definis." % (self.L,))
        for courant in (self.vapeur_entrante, self.liquide_entrant):
            for espece, debit in courant.items():
                if debit < 0:
                    raise CascadeSpecificationError(
                        "debit negatif pour %r : %r." % (espece, debit))


class ResultatCascade:
    """Sorties d'une cascade : les deux courants, et les facteurs qui y menent.

    `residu_bilan_matiere` est MESURE, pas suppose (invariant n.3) : c'est
    l'ecart maximal, espece par espece, entre ce qui entre et ce qui sort
    (debit molaire ; `None` si les debits entrants n'ont pas ete transmis).
    """

    def __init__(self, n_stages, vapeur_sortante, liquide_sortant, facteurs,
                 citation, entrants=None):
        self.entrants = entrants
        self.n_stages = n_stages
        self.vapeur_sortante = vapeur_sortante
        self.liquide_sortant = liquide_sortant
        self.facteurs = facteurs
        self.citation = citation

    @property
    def V1(self):
        """Debit molaire total de vapeur sortante (gaz epure)."""
        return sum(self.vapeur_sortante.values())

    @property
    def LN(self):
        """Debit molaire total de liquide sortant (solvant charge)."""
        return sum(self.liquide_sortant.values())

    @property
    def residu_bilan_matiere(self):
        """Ecart maximal entree - sortie, espece par espece (debit molaire)."""
        if self.entrants is None:
            return None
        return max(abs(self.entrants[e] - self.vapeur_sortante[e] - self.liquide_sortant[e])
                   for e in self.vapeur_sortante)

    def taux_absorption(self, espece, vapeur_entrante):
        """Fraction de l'espece, presente dans la vapeur entrante, absorbee."""
        entrant = vapeur_entrante.get(espece, 0.0)
        if entrant == 0:
            raise CascadeSpecificationError(
                "taux d'absorption de %r : l'espece n'entre pas avec la "
                "vapeur, le taux n'est pas defini." % (espece,))
        return 1.0 - self.vapeur_sortante[espece] / entrant

    def to_frame(self):
        """Tableau des resultats. `pandas` n'est importe qu'ici : le chemin de
        calcul ne le paie pas (cf. tache 2.1 du plan d'action)."""
        import pandas as pd

        especes = list(self.vapeur_sortante)
        return pd.DataFrame(
            {
                'A': [self.facteurs[e]['A'] for e in especes],
                'S': [self.facteurs[e]['S'] for e in especes],
                'fA': [self.facteurs[e]['fA'] for e in especes],
                'fS': [self.facteurs[e]['fS'] for e in especes],
                'y1': [self.vapeur_sortante[e] for e in especes],
                'lN': [self.liquide_sortant[e] for e in especes],
            },
            index=especes,
        )
